"""Coordinador de un vehículo: lecturas periódicas y valores optimistas.

Hay **un coordinador por coche**. Cada ``scan_minutes`` (5 por defecto):

1. Renueva la sesión si el token está a punto de caducar.
2. Lee por **MQTT** (si el coche es "MQTT", como el S05).
3. Lee el **REST** ``condition`` (siempre): aporta asientos/volante/desempañado
   fiables y rellena huecos. Si MQTT falla, el REST sirve de respaldo.
4. Fusiona todo (``telemetry/state.py``) y aplica los valores optimistas de
   comandos recientes.

Todas las entidades del coche se suscriben a este coordinador y se redibujan
cuando hay datos nuevos.

Errores:
- Sesión rechazada y sin forma de renovarla → se pide al usuario que vuelva a
  iniciar sesión (``ConfigEntryAuthFailed``).
- Cualquier otro fallo (sin red, coche sin responder...) → ``UpdateFailed``:
  las entidades quedan "no disponibles" hasta la siguiente lectura correcta.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
import ssl
import time
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any, Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api.account import DeepalAccount
from .api.client import DeepalClient
from .api.errors import DeepalAuthError, DeepalError, DeepalRateLimitError
from .api.models import VehicleInfo
from .api.mqtt.client import MqttReading
from .api.mqtt.live import LiveSession
from .debug.recorder import DebugRecorder
from .last_state import LastStateStore
from .telemetry import signals as s
from .telemetry.state import SOURCE_LOCAL, OptimisticHold, VehicleState, apply_holds, build_state

_LOGGER = logging.getLogger(__name__)

#: Segundos que se mantiene un valor optimista si el coche no lo confirma.
#: El coche aplica los comandos con retraso y a veces informa datos viejos
#: justo después; sin esto la entidad "rebotaría" al valor anterior.
OPTIMISTIC_HOLD_SECONDS: Final = 120.0

# --- Despertar el coche (ver api/mqtt/client.wake_vehicle) -------------------
#: Solo se despierta si el último informe tiene más de estos segundos.
WAKE_STALE_AFTER: Final = 120.0
#: Como mucho un despertar cada estos segundos por coche (batería de 12 V).
WAKE_COOLDOWN: Final = 300.0
#: Segundos esperando el informe nuevo tras despertar (botón de actualizar).
WAKE_REPORT_TIMEOUT: Final = 60.0
#: Segundos esperando el informe nuevo antes de una orden con PIN.
WAKE_BEFORE_COMMAND_TIMEOUT: Final = 30.0
#: Cada cuántos segundos se relee mientras se espera el informe nuevo.
WAKE_POLL_INTERVAL: Final = 5.0


class WakeResult(StrEnum):
    """Resultado de :meth:`VehicleCoordinator.async_wake_and_wait`."""

    NOT_NEEDED = "no_hace_falta"  # datos recientes, MQTT no usado o desactivado
    THROTTLED = "limitado"  # ya se despertó hace menos de WAKE_COOLDOWN
    FRESH = "informe_nuevo"  # se despertó y llegó un informe nuevo
    NO_REPORT = "sin_informe"  # la pasarela aceptó, pero el coche no informó a tiempo
    FAILED = "fallo"  # no se pudo enviar el despertar


#: Errores de la lectura MQTT que permiten seguir con el REST.
#: ``EOFError`` cubre el cierre de la conexión por el broker (por si alguno se
#: escapa de la traducción a ConnectionError de ``api/mqtt/client.py``).
#: Segundos que se esperan para juntar los informes de la conexión permanente.
LIVE_DEBOUNCE_SECONDS: Final = 2
_MQTT_RECOVERABLE: Final = (DeepalError, ConnectionError, TimeoutError, OSError, ValueError, EOFError)


class VehicleCoordinator(DataUpdateCoordinator[VehicleState]):
    """Lecturas periódicas de un coche."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        *,
        account: DeepalAccount,
        client: DeepalClient,
        recorder: DebugRecorder,
        vehicle: VehicleInfo,
        use_mqtt: bool,
        scan_minutes: int,
        wake_enabled: bool = True,
        max_charge_current: float | None = None,
        last_states: LastStateStore | None = None,
        live: bool = False,
        phev: bool = False,
    ) -> None:
        """Crea el coordinador.

        Args:
            account: sesión compartida de la cuenta.
            client: lecturas de la API.
            recorder: registro de depuración.
            vehicle: el coche.
            use_mqtt: leer por MQTT (según el modelo del catálogo y el
                ``protocolType`` que indica el servidor).
            scan_minutes: intervalo entre lecturas.
            wake_enabled: permitir despertar el coche (botón de actualizar y
                antes de órdenes con PIN). Opción "Despertar el coche".
            max_charge_current: corriente de carga máxima creíble (A); más es
                un dato falso y se descarta (250 A en el PHEV). ``None``: el
                tope general de los conversores (600 A).
            last_states: último estado guardado de los coches, para no
                empezar con "Desconocido" tras reiniciar con el coche dormido.
            live: usar la conexión MQTT permanente (experimental; ver
                ``api/mqtt/live.py``). Se abre con :meth:`async_start_live`.
            phev: el coche es un S05 PHEV (cambia qué plan de carga sigue).
        """
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"DEC Deepal {vehicle.display_name}",
            update_interval=timedelta(minutes=scan_minutes),
        )
        self.account = account
        self.client = client
        self.recorder = recorder
        self.vehicle = vehicle
        self.use_mqtt = use_mqtt
        # El contexto TLS lee certificados del disco (bloqueante): se crea una
        # vez en un hilo aparte y se reutiliza en cada lectura MQTT.
        self._ssl_context: ssl.SSLContext | None = None
        self._holds: dict[str, OptimisticHold] = {}
        #: Código de modelo que da el coche por MQTT (``b.mc``); el último visto.
        self.model_code: str | None = None
        self.wake_enabled = wake_enabled
        self._last_wake: float | None = None
        self._wake_lock = asyncio.Lock()
        self.max_charge_current = max_charge_current
        self.phev = phev
        self._last_states = last_states
        #: Lo guardado antes de reiniciar: hace de lectura anterior en la primera.
        self._restored = last_states.restored(vehicle.vehicle_id) if last_states else None
        self.live_enabled = live and use_mqtt
        self.live: LiveSession | None = None
        #: Último informe REST (lo reutilizan los mensajes de la conexión permanente).
        self._last_rest: dict[str, Any] | None = None
        self._live_pending: CALLBACK_TYPE | None = None

    # ------------------------------------------------------------------
    # Lectura
    # ------------------------------------------------------------------

    async def _async_update_data(self) -> VehicleState:
        """Lectura periódica (la llama Home Assistant)."""
        await self.account.ensure_fresh()
        try:
            state = await self._fetch()
        except DeepalAuthError as err:
            self.recorder.record("update", ok=False, error=str(err))
            raise ConfigEntryAuthFailed(
                f"La sesión de Deepal ya no es válida: {err}"
            ) from err
        except UpdateFailed as err:
            self.recorder.record("update", ok=False, error=str(err))
            raise
        except DeepalRateLimitError as err:
            # El servidor pide esperar (HTTP 429): la siguiente lectura se
            # retrasa lo que pida, pero nunca se adelanta a la normal. No se
            # avisa al usuario: es pasajero (queda en el registro y en los
            # diagnósticos).
            wait = max(err.retry_after or 0.0, self.update_interval.total_seconds())
            self.recorder.record("update", ok=False, error=str(err), retry_after_s=wait)
            raise UpdateFailed(
                f"Deepal pide esperar antes de la siguiente lectura: {err}", retry_after=wait
            ) from err
        except DeepalError as err:
            self.recorder.record("update", ok=False, error=str(err))
            raise UpdateFailed(f"No se pudo leer el vehículo: {err}") from err

        self.recorder.record(
            "update",
            ok=True,
            signals=len(state.values),
            mqtt=state.mqtt_raw is not None,
            rest=state.rest_raw is not None,
            warnings=state.warnings,
        )
        return state

    async def _fetch(self) -> VehicleState:
        """MQTT + REST + fusión. Ver el docstring del módulo."""
        warnings: list[str] = []

        reading: MqttReading | None = None
        live = self.live
        if live is not None and live.connected and live.reading.params:
            # Conexión permanente abierta: sus datos y, para la próxima, que mande todo.
            reading = MqttReading(params=dict(live.reading.params), model_code=live.reading.model_code)
            reading.unknown_services = dict(live.reading.unknown_services)
            try:
                await live.request_condition()
            except _MQTT_RECOVERABLE as err:  # la conexión se cae sola y se reabre
                _LOGGER.debug("%s: petición por la conexión permanente fallida: %s", self.vehicle.display_name, err)
        elif self.use_mqtt:
            try:
                reading = await self.client.read_mqtt(self.vehicle, await self._ssl())
            except DeepalAuthError:
                raise
            except _MQTT_RECOVERABLE as err:
                warnings.append(f"MQTT falló: {err}")
                _LOGGER.warning(
                    "%s: lectura MQTT fallida (%s); se usa solo el REST",
                    self.vehicle.display_name,
                    err,
                )
            else:
                if reading.model_code:
                    self.model_code = reading.model_code
                self.recorder.record(
                    "mqtt",
                    model_code=reading.model_code,
                    params=len(reading.params),
                    duration_ms=reading.duration_ms,
                    unknown_services=reading.unknown_services
                    if self.recorder.verbose
                    else sorted(reading.unknown_services),
                )

        rest: dict[str, Any] | None = None
        try:
            rest = await self.client.get_condition(self.vehicle.vehicle_id)
        except DeepalAuthError:
            raise
        except DeepalRateLimitError:
            if reading is None:
                raise  # sin datos de ninguna fuente: se espera lo que pida
            warnings.append("REST: el servidor pide esperar")
        except DeepalError as err:
            if reading is None:
                raise UpdateFailed(
                    f"No se pudo leer el vehículo ni por MQTT ni por REST: {err}"
                ) from err
            warnings.append(f"REST falló: {err}")
            _LOGGER.debug("%s: REST fallido: %s", self.vehicle.display_name, err)

        if reading is None and not rest:
            raise UpdateFailed("El vehículo no devolvió datos")
        if rest:
            self._last_rest = rest

        state = build_state(
            mqtt_params=reading.params if reading else None,
            rest_raw=rest,
            previous=self.data or self._restored,
            phev=self.phev,
        )
        self._restored = None
        self._drop_impossible_currents(state)
        if reading is not None:
            state.mqtt_unknown = dict(reading.unknown_services)
        state.warnings = warnings
        apply_holds(state, self._holds, time.monotonic())
        if self._last_states is not None:
            self._last_states.remember(self.vehicle.vehicle_id, state)
        return state

    def _drop_impossible_currents(self, state: VehicleState) -> None:
        """Descarta corrientes por encima de lo que admite el coche (dato falso)."""
        if self.max_charge_current is None:
            return
        for signal in (s.CHARGE_CURRENT, s.AC_CHARGE_CURRENT, s.DC_CHARGE_CURRENT):
            value = state.values.get(signal)
            if isinstance(value, int | float) and abs(value) > self.max_charge_current:
                state.values.pop(signal, None)
                state.sources.pop(signal, None)

    # ------------------------------------------------------------------
    # Conexión MQTT permanente (experimental)
    # ------------------------------------------------------------------

    async def async_start_live(self) -> None:
        """Abre la conexión permanente (si está activada) en segundo plano."""
        if not self.live_enabled or self.live is not None:
            return
        self.live = self.client.live_session(self.vehicle, await self._ssl(), self._on_live)
        self.live.start(
            lambda coro: self.config_entry.async_create_background_task(
                self.hass, coro, f"dec_deepal: MQTT permanente {self.vehicle.vehicle_id}"
            )
        )

    async def async_stop_live(self) -> None:
        """Cierra la conexión permanente (al descargar la cuenta)."""
        if self._live_pending is not None:
            self._live_pending()
            self._live_pending = None
        if self.live is not None:
            await self.live.stop()
            self.client.live.pop(self.vehicle.vehicle_id, None)
            self.live = None

    @callback
    def _on_live(self, _reading: MqttReading) -> None:
        """Llegó un informe por la conexión permanente: se junta todo en 2 s y se publica."""
        if self._live_pending is None:
            self._live_pending = async_call_later(self.hass, LIVE_DEBOUNCE_SECONDS, self._publish_live)

    @callback
    def _publish_live(self, _now: Any = None) -> None:
        self._live_pending = None
        if self.live is None or self.data is None:
            return
        reading = self.live.reading
        state = build_state(
            mqtt_params=dict(reading.params), rest_raw=self._last_rest, previous=self.data, phev=self.phev
        )
        state.mqtt_unknown = dict(reading.unknown_services)
        self._drop_impossible_currents(state)
        apply_holds(state, self._holds, time.monotonic())
        if self._last_states is not None:
            self._last_states.remember(self.vehicle.vehicle_id, state)
        self.async_set_updated_data(state)

    async def _ssl(self) -> ssl.SSLContext:
        """Contexto TLS para MQTT (creado una sola vez)."""
        if self._ssl_context is None:
            self._ssl_context = await self.hass.async_add_executor_job(
                ssl.create_default_context
            )
        return self._ssl_context

    # ------------------------------------------------------------------
    # Despertar el coche
    # ------------------------------------------------------------------

    def _report_age(self) -> float | None:
        """Segundos desde el último informe del coche (``None`` si no se sabe)."""
        report = self.data.get(s.REPORT_TIME) if self.data else None
        if report is None:
            return None
        return (datetime.now(UTC) - report).total_seconds()

    async def async_wake_and_wait(
        self, *, timeout: float = WAKE_REPORT_TIMEOUT  # noqa: ASYNC109 - cuánto esperar el informe, no el límite de la llamada
    ) -> WakeResult:
        """Despierta el coche si sus datos están viejos y espera un informe nuevo.

        Reglas (para cuidar la batería de 12 V):
        - Solo coches MQTT (el S05) y con la opción activada.
        - Solo si el último informe tiene más de ``WAKE_STALE_AFTER`` s.
        - Como mucho uno cada ``WAKE_COOLDOWN`` s por coche (el límite cuenta
          desde que la pasarela acepta el despertar, llegue o no el informe).
        - Nunca lo llama la lectura periódica: solo el botón "Actualizar",
          las órdenes con PIN y las del plan de carga.

        Tras despertar, relee cada ``WAKE_POLL_INTERVAL`` s hasta ``timeout``
        y publica el estado en cuanto el informe es más nuevo que el anterior.
        Nunca lanza excepciones: el resultado dice qué pasó.
        """
        async with self._wake_lock:
            if not (self.use_mqtt and self.wake_enabled):
                return WakeResult.NOT_NEEDED
            age = self._report_age()
            if age is not None and age <= WAKE_STALE_AFTER:
                return WakeResult.NOT_NEEDED
            if self._last_wake is not None and time.monotonic() - self._last_wake < WAKE_COOLDOWN:
                return WakeResult.THROTTLED

            previous = self.data.get(s.REPORT_TIME) if self.data else None
            try:
                code = await self.client.wake(self.vehicle, await self._ssl())
            except _MQTT_RECOVERABLE as err:
                _LOGGER.warning("%s: no se pudo despertar el coche: %s", self.vehicle.display_name, err)
                self.recorder.record("wake", ok=False, error=str(err))
                return WakeResult.FAILED
            self._last_wake = time.monotonic()
            self.recorder.record("wake", ok=True, code=code, report_age_s=age)

            loop = asyncio.get_running_loop()
            deadline = loop.time() + timeout
            while loop.time() < deadline:
                await asyncio.sleep(WAKE_POLL_INTERVAL)
                try:
                    state = await self._fetch()
                except (DeepalError, UpdateFailed) as err:
                    _LOGGER.debug("Relectura tras despertar fallida: %s", err)
                    continue
                report = state.get(s.REPORT_TIME)
                if report is not None and (previous is None or report > previous):
                    self.async_set_updated_data(state)
                    self.recorder.record("wake", stage="informe_nuevo")
                    return WakeResult.FRESH
            self.recorder.record("wake", stage="sin_informe", timeout_s=timeout)
            return WakeResult.NO_REPORT

    # ------------------------------------------------------------------
    # Valores optimistas (los usa command_runner.py)
    # ------------------------------------------------------------------

    def apply_optimistic(self, values: dict[str, Any]) -> dict[str, Any]:
        """Muestra ya el resultado esperado de un comando.

        Args:
            values: ``{señal: valor_esperado}``.

        Returns:
            Los valores que había antes, para poder deshacer si el coche
            rechaza el comando (:meth:`revert_optimistic`).
        """
        if self.data is None:
            return {}
        now = time.monotonic()
        previous = {signal: self.data.values.get(signal) for signal in values}
        for signal, value in values.items():
            self._holds[signal] = OptimisticHold(value, now + OPTIMISTIC_HOLD_SECONDS)
        state = dataclasses.replace(
            self.data, values=dict(self.data.values), sources=dict(self.data.sources)
        )
        apply_holds(state, self._holds, now)
        self.async_set_updated_data(state)
        return previous

    def set_local_values(self, values: dict[str, Any]) -> None:
        """Apunta valores elegidos en Home Assistant que el coche no tiene.

        Sin plazo (no son optimistas): se conservan entre lecturas si la señal
        está en ``KEEP_LAST`` y el coche no manda otra cosa. Se usa para las
        horas del plan de carga con el plan apagado.
        """
        if self.data is None or not values:
            return
        state = dataclasses.replace(
            self.data, values={**self.data.values, **values}, sources=dict(self.data.sources)
        )
        for signal in values:
            state.sources[signal] = SOURCE_LOCAL
        self.async_set_updated_data(state)
        if self._last_states is not None:
            self._last_states.remember(self.vehicle.vehicle_id, state)

    def revert_optimistic(self, previous: dict[str, Any]) -> None:
        """Deshace un valor optimista (el coche rechazó el comando)."""
        if self.data is None or not previous:
            return
        for signal in previous:
            self._holds.pop(signal, None)
        state = dataclasses.replace(
            self.data, values=dict(self.data.values), sources=dict(self.data.sources)
        )
        for signal, value in previous.items():
            if value is None:
                state.values.pop(signal, None)
                state.sources.pop(signal, None)
            else:
                state.values[signal] = value
        self.async_set_updated_data(state)

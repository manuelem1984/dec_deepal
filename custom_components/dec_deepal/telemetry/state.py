"""Estado del vehículo: fusión de MQTT + REST + último valor conocido.

Reglas de fusión (en este orden), pensadas a partir de lo observado con el
coche real:

1. **Base: MQTT.** Es la fuente principal del S05.
2. **REST rellena huecos:** si una señal no llegó por MQTT pero sí por REST,
   se usa la del REST (p. ej. temperatura exterior, si algún día llega).
3. **REST manda en confort** (asientos, volante, desempañado): el MQTT guarda
   el último nivel configurado aunque esté apagado, así que no es fiable
   (✅ comprobado con dos capturas reales). Excepción: si el informe REST es
   *más antiguo* que el MQTT, no se usa (no pisar un dato nuevo con uno viejo).
4. **Conservar el último valor** en confort, clima, testigos y combustible: si ninguna fuente lo
   informa esta vez (módulo dormido, ``6``...), se mantiene el anterior en vez
   de mostrar "Desconocido" o, peor, "apagado".
5. **Testigos solo con el coche encendido y ya listo:** con la alimentación a
   ``0`` (coche apagado o dormido), los testigos del cuadro no son de fiar (un
   S05 al que se despierta los manda encendidos sin motivo). Tampoco en el
   primer minuto tras encenderse (la comprobación de arranque, ``READY_WINDOW``).
   Se descartan y se conserva el último que llegó con el coche ya listo.
6. **Valores optimistas** (tras un comando) se aplican encima, en el
   coordinador (ver :func:`apply_holds`).
7. **El cuentakilómetros nunca baja:** una lectura menor que la anterior es
   un dato falso (un fallo de una fuente o un valor viejo del REST); se
   conserva la anterior.
8. **Sin cargar no hay tiempo de carga:** ``0`` minutos con el coche sin
   cargar es el valor de arranque, no "carga terminada" → desconocido.

Además se guarda de dónde salió cada valor (``sources``) para diagnóstico.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from . import signals as s
from .derived import DERIVED
from .location import find_location
from .mqtt_map import map_mqtt
from .rest_map import map_rest

#: Señales en las que el REST tiene prioridad sobre el MQTT (regla 3).
REST_PRIORITY: Final = frozenset(
    {
        s.SEAT_HEAT_DRIVER,
        s.SEAT_HEAT_PASSENGER,
        s.SEAT_VENT_DRIVER,
        s.SEAT_VENT_PASSENGER,
        s.STEERING_WHEEL_HEAT,
        s.FRONT_DEFROST,
        # Registros de sistema del REST (los bits del MQTT fallan en un coche sano).
        s.WARNING_AIRBAG,
        s.WARNING_ABS,
        s.WARNING_EPS,
    }
)

#: Testigos del cuadro (regla 5): solo son de fiar con el coche encendido.
WARNING_SIGNALS: Final = frozenset(
    {
        s.WARNING_12V_BATTERY,
        s.WARNING_TPMS,
        s.WARNING_ABS,
        s.WARNING_AIRBAG,
        s.WARNING_BRAKE_FLUID,
        s.WARNING_BRAKE,
        s.WARNING_EPS,
        s.WARNING_POWER_LIMIT,
        s.WARNING_POWER_SYSTEM,
        s.WARNING_TRACTION_BATTERY_LOW,
        s.WARNING_COOLANT_TEMPERATURE,
    }
)

#: Señales que conservan su último valor si esta vez no llegan (regla 4).
KEEP_LAST: Final = (
    REST_PRIORITY
    | WARNING_SIGNALS
    | {s.CLIMATE_ON, s.CLIMATE_TARGET_C, s.FUEL_LEVEL, s.FUEL_RANGE_KM, s.FUEL_VOLUME_L, s.CHARGE_LIMIT}
    | {s.TIRE_PRESSURE_FRONT_LEFT, s.TIRE_PRESSURE_FRONT_RIGHT, s.TIRE_PRESSURE_REAR_LEFT, s.TIRE_PRESSURE_REAR_RIGHT}
    # Plan de carga: solo llega por REST; con el plan apagado (borrado) se
    # guardan sus horas para volver a encenderlo igual.
    | {s.CHARGE_PLAN_ON, s.CHARGE_PLAN_START, s.CHARGE_PLAN_END, s.CHARGE_PLAN_UNTIL_FULL}
)
#: Tras encenderse el coche, cuánto se espera antes de fiarse de los testigos.
READY_WINDOW: Final = timedelta(seconds=60)

SOURCE_MQTT: Final = "mqtt"
SOURCE_REST: Final = "rest"
SOURCE_PREVIOUS: Final = "anterior"
SOURCE_OPTIMISTIC: Final = "optimista"
SOURCE_DERIVED: Final = "calculado"
#: Elegido en Home Assistant y aún no en el coche (p. ej. horas del plan de carga apagado).
SOURCE_LOCAL: Final = "local"


@dataclass(slots=True)
class VehicleState:
    """Foto del vehículo en un momento dado."""

    #: Señales con valor ``{señal: valor}`` (las calculadas no están aquí).
    values: dict[str, Any] = field(default_factory=dict)
    #: De dónde salió cada valor: "mqtt", "rest", "anterior" u "optimista".
    sources: dict[str, str] = field(default_factory=dict)
    #: Parámetros MQTT en bruto de esta lectura (para diagnóstico).
    mqtt_raw: dict[str, Any] | None = None
    #: Servicios MQTT con código desconocido (para investigar).
    mqtt_unknown: dict[str, Any] = field(default_factory=dict)
    #: JSON REST en bruto de esta lectura (para diagnóstico).
    rest_raw: dict[str, Any] | None = None
    #: Cuándo se hizo la lectura (hora de Home Assistant, UTC).
    fetched_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    #: Problemas no fatales de esta lectura (p. ej. "REST falló: ...").
    warnings: list[str] = field(default_factory=list)
    #: Desde cuándo está encendido el coche (regla 5); ``None`` si está apagado.
    power_on_since: datetime | None = None

    def get(self, signal: str) -> Any:
        """Valor de una señal (normal o calculada). ``None`` si no hay dato."""
        if signal in DERIVED:
            return DERIVED[signal](self.values)
        return self.values.get(signal)

    def source(self, signal: str) -> str | None:
        """Origen del valor de una señal."""
        if signal in DERIVED:
            return SOURCE_DERIVED
        return self.sources.get(signal)


def build_state(
    *,
    mqtt_params: Mapping[str, Any] | None,
    rest_raw: Mapping[str, Any] | None,
    previous: VehicleState | None,
    now: datetime | None = None,
    phev: bool = False,
) -> VehicleState:
    """Construye el estado aplicando las reglas del principio del módulo.

    Args:
        mqtt_params: parámetros MQTT en bruto, o ``None`` si no hubo lectura.
        rest_raw: JSON REST en bruto, o ``None`` si no hubo lectura.
        previous: estado anterior (para la regla 4), o ``None``.
        phev: el coche es un S05 PHEV (cambia qué plan de carga sigue).
    """
    mqtt_values = map_mqtt(dict(mqtt_params)) if mqtt_params else {}
    rest_values = map_rest(dict(rest_raw), phev=phev) if rest_raw else {}

    values: dict[str, Any] = {}
    sources: dict[str, str] = {}

    # Regla 1: base MQTT.
    for signal, value in mqtt_values.items():
        values[signal] = value
        sources[signal] = SOURCE_MQTT

    # ¿El REST es al menos tan reciente como el MQTT?
    mqtt_time = mqtt_values.get(s.REPORT_TIME)
    rest_time = rest_values.get(s.REPORT_TIME)
    rest_is_stale = (
        mqtt_time is not None and rest_time is not None and rest_time < mqtt_time
    )

    for signal, value in rest_values.items():
        if signal in REST_PRIORITY:
            # Regla 3 (con la excepción del REST antiguo).
            if not rest_is_stale or signal not in values:
                values[signal] = value
                sources[signal] = SOURCE_REST
        elif signal not in values:
            # Regla 2: rellenar huecos.
            values[signal] = value
            sources[signal] = SOURCE_REST

    # "Conectado a la nube": el coche respondió por MQTT en esta lectura. Si
    # solo hubo REST, se usa su indicador (si lo trae).
    if mqtt_params:
        values[s.CLOUD_CONNECTED] = True
        sources[s.CLOUD_CONNECTED] = SOURCE_MQTT
    elif rest_raw:
        connect = (rest_raw.get("vehicleStatus") or {}).get("connectStatus")
        if connect is not None:
            values[s.CLOUD_CONNECTED] = connect == 1
            sources[s.CLOUD_CONNECTED] = SOURCE_REST

    # Ubicación: búsqueda genérica (hoy el S05 no la envía; ver location.py).
    location = find_location(mqtt_params, rest_raw)
    if location is not None:
        values[s.LATITUDE], values[s.LONGITUDE] = location
        sources[s.LATITUDE] = sources[s.LONGITUDE] = SOURCE_MQTT if find_location(mqtt_params) else SOURCE_REST

    # Regla 5: con el coche apagado (alimentación 0), los testigos no son de
    # fiar: un S05 dormido al que se despierta los manda encendidos aunque no
    # pase nada (falsos ABS y frenos). Se descartan y la regla 4 deja los
    # últimos que llegaron con el coche encendido.
    now = now or datetime.now(UTC)
    power = values.get(s.POWER_STATUS)
    power_on_since: datetime | None = None
    if power not in (None, 0):
        was_on = previous is not None and previous.values.get(s.POWER_STATUS) not in (None, 0)
        power_on_since = previous.power_on_since if was_on and previous.power_on_since else now
    if power == 0 or (power_on_since is not None and now - power_on_since < READY_WINDOW):
        for signal in WARNING_SIGNALS:
            if values.pop(signal, None) is not None:
                sources.pop(signal, None)

    # Regla 8: 0 minutos de carga sin estar cargando es el valor de arranque.
    if values.get(s.REMAINING_CHARGE_MIN) == 0 and values.get(s.CHARGING) is not True:
        values.pop(s.REMAINING_CHARGE_MIN, None)
        sources.pop(s.REMAINING_CHARGE_MIN, None)

    # Regla 4: conservar el último valor conocido. Uno optimista (de un comando
    # que el coche aún no ha confirmado) no cuenta: si se conservara, seguiría
    # ahí aunque el comando no se aplicara nunca. Mientras dura, ya lo vuelve a
    # poner apply_holds.
    if previous is not None:
        for signal in KEEP_LAST:
            if previous.sources.get(signal) == SOURCE_OPTIMISTIC:
                continue
            if signal not in values and previous.values.get(signal) is not None:
                values[signal] = previous.values[signal]
                sources[signal] = SOURCE_PREVIOUS

    # Regla 7: el cuentakilómetros nunca baja.
    if previous is not None:
        before = previous.values.get(s.ODOMETER_KM)
        now = values.get(s.ODOMETER_KM)
        if isinstance(before, (int, float)) and isinstance(now, (int, float)) and now < before:
            values[s.ODOMETER_KM] = before
            sources[s.ODOMETER_KM] = SOURCE_PREVIOUS

    return VehicleState(
        values=values,
        sources=sources,
        mqtt_raw=dict(mqtt_params) if mqtt_params else None,
        rest_raw=dict(rest_raw) if rest_raw else None,
        power_on_since=power_on_since,
    )


@dataclass(slots=True)
class OptimisticHold:
    """Valor esperado tras un comando, mantenido hasta confirmarse o caducar."""

    value: Any
    expires_at: float  # time.monotonic()


def apply_holds(
    state: VehicleState, holds: dict[str, OptimisticHold], now: float
) -> None:
    """Aplica los valores optimistas pendientes sobre ``state`` (regla 5).

    Modifica ``state`` y ``holds`` en sitio:
    - Si el coche ya informa el valor esperado → se confirma y se borra.
    - Si caducó → se borra (manda lo que diga el coche).
    - Si no → se impone el valor esperado.

    Evita que, justo después de un comando, una lectura con datos anteriores
    al cambio "devuelva" la entidad a su estado viejo.
    """
    for signal in list(holds):
        hold = holds[signal]
        if now >= hold.expires_at or state.values.get(signal) == hold.value:
            del holds[signal]
            continue
        state.values[signal] = hold.value
        state.sources[signal] = SOURCE_OPTIMISTIC

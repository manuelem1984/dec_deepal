"""Conversores reutilizables: de valor en bruto a valor limpio.

Regla de oro: si el valor no se puede interpretar, se devuelve ``None``
(la entidad mostrará "Desconocido"). Nunca se inventa un valor.

Cada conversor recibe un único valor en bruto y devuelve el valor limpio.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime
from typing import Any, Final

#: Valor que manda el coche en ``chargDeltMins`` cuando no hay estimación.
CHARGE_TIME_SENTINEL: Final = 8191

#: Estados de carga del S05 (``ChrgSts``), comprobados moviendo la manguera
#: por todos los estados en un S05 real (15-10-2026). ⚠️ Pendiente de
#: comprobar con un S05 de España.
CHARGE_STATE_NONE: Final = 0  # sin cargar
CHARGE_STATE_AC_CONNECTED: Final = 1  # manguera AC puesta, sin cargar
CHARGE_STATE_DC_CONNECTED: Final = 2  # manguera DC puesta, sin cargar
CHARGE_STATE_AC_CHARGING: Final = 3  # cargando en alterna
CHARGE_STATE_DC_CHARGING: Final = 4  # cargando en continua
#: Carga detenida con la manguera puesta: se vio con el cargador AC desactivado
#: (o bloqueado) y el cable sin quitar (corriente 0 y sin tiempo restante).
#: No dice de qué tipo es la manguera. Visto por Deepal Alternative el
#: 25-10-2026; es lo que pasa cuando DEC Deepal bloquea el cargador.
CHARGE_STATE_STOPPED: Final = 5
#: Cable AC puesto, esperando la hora de la carga programada, sin cargar
#: (corriente 0 y sin tiempo restante). Visto por Deepal Alternative el
#: 18/19-11-2026 en un S05 EV con un plan activo. ⚠️ Sin ver en nuestros coches.
CHARGE_STATE_WAITING_SCHEDULE: Final = 8
CHARGE_STATES: Final = frozenset(
    {
        CHARGE_STATE_NONE,
        CHARGE_STATE_AC_CONNECTED,
        CHARGE_STATE_DC_CONNECTED,
        CHARGE_STATE_AC_CHARGING,
        CHARGE_STATE_DC_CHARGING,
        CHARGE_STATE_STOPPED,
        CHARGE_STATE_WAITING_SCHEDULE,
    }
)
CHARGING_STATES: Final = frozenset({CHARGE_STATE_AC_CHARGING, CHARGE_STATE_DC_CHARGING})

#: Ninguna corriente de carga real se acerca a esto (el pico en DC ronda los
#: 480 A). El coche ha llegado a mandar 2538 A (y -2538) aparcado tras una
#: carga DC.
MAX_CHARGE_CURRENT_A: Final = 600.0
#: En el PHEV (batería pequeña), más de 250 A es un dato falso (Deepal Alternative 1.8.0).
PHEV_MAX_CHARGE_CURRENT_A: Final = 250.0
#: Al despertar, los módulos del coche mandan valores de arranque que no son
#: lecturas (lo vio Deepal Alternative 1.8-1.9 en coches reales): -400 A en la
#: corriente de DC sin estar cargando en DC y 0,0 de presión en las ruedas.
WAKE_DC_CURRENT_SENTINEL_A: Final = -400.0
#: Asiento apagado en el MQTT (ver :func:`seat_level_mqtt`).
SEAT_OFF_MQTT: Final = 6
#: Temperatura de consigna creíble (la app deja de 18 a 32 °C).
MIN_TARGET_TEMP_C: Final = 16.0
MAX_TARGET_TEMP_C: Final = 32.0


def to_int(value: Any) -> int | None:
    """Número entero (acepta ``"12"``, ``12.7`` → 12)."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def to_float(value: Any) -> float | None:
    """Número decimal."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_bool(value: Any) -> bool | None:
    """``0`` → ``False``; cualquier otro número → ``True``."""
    number = to_int(value)
    return None if number is None else number != 0


def percent(value: Any) -> float | None:
    """Un porcentaje de 0 a 100; fuera de ese rango es un dato falso → ``None``."""
    number = to_float(value)
    return number if number is not None and 0 <= number <= 100 else None


def positive(value: Any) -> float | None:
    """Una cantidad (km, litros) mayor o igual que 0; si no → ``None``."""
    number = to_float(value)
    return number if number is not None and number >= 0 else None


def charge_state(value: Any) -> int | None:
    """Estado de carga ``ChrgSts`` (0-5 y 8). Cualquier otro valor → ``None``."""
    number = to_int(value)
    return number if number in CHARGE_STATES else None


def charging_from_state(value: Any) -> bool | None:
    """¿Está cargando? Solo los estados 3 y 4.

    Con la manguera puesta y sin cargar (1, 2, 5 y 8) el coche **no** carga: antes
    cualquier valor distinto de 0 contaba como "cargando", así que enchufar
    la manguera encendía "Cargando", abría una sesión y mandaba el aviso.
    Un estado desconocido → ``None`` (no se adivina).
    """
    state = charge_state(value)
    return None if state is None else state in CHARGING_STATES


def charge_current(value: Any) -> float | None:
    """Corriente de carga en A, siempre en positivo.

    El coche la manda con el signo de la batería: cargando en DC se ha visto
    ``-60.5``, que es una carga real de 60,5 A. Se usa el valor absoluto; por
    encima de 600 A (``2538``, ``-2538``) es un valor falso → ``None``.
    """
    number = to_float(value)
    if number is None or abs(number) > MAX_CHARGE_CURRENT_A:
        return None
    return abs(number)


def connector(value: Any) -> bool | None:
    """Estado de la manguera de carga. ✅ verificado con el coche.

    **No** es un booleano simple: ``0`` y ``1`` significan *no enchufada*;
    ``2`` o más, *enchufada* (se ha visto ``3`` cargando en AC). Con un
    booleano normal, el ``1`` que manda el coche desenchufado se leía mal.
    """
    number = to_int(value)
    return None if number is None else number >= 2


def seat_level(value: Any) -> int | None:
    """Nivel de asiento 0-3 (REST). ``6`` (módulo dormido) u otro valor → ``None``.

    Escala 1:1 con la app (verificado en un S05 real).
    La versión anterior dividía entre 2, basándose en un material de
    referencia que resultó no aplicar al S05.
    """
    number = to_int(value)
    if number is None or not 0 <= number <= 3:
        return None
    return number


def seat_level_mqtt(value: Any) -> int | None:
    """Nivel de asiento del MQTT: como :func:`seat_level`, pero ``6`` es apagado → ``0``.

    Al apagar la ventilación, el MQTT pasa de 1 a 6 y la app enseña 0 (visto
    por Deepal Alternative el 20-11-2026). Solo en el MQTT: en el REST el ``6``
    sigue siendo desconocido.
    """
    return 0 if to_int(value) == SEAT_OFF_MQTT else seat_level(value)


def wheel_heat_mqtt(value: Any) -> bool | None:
    """Volante calefactado del MQTT: ``2`` encendido; ``0`` y ``1``, apagado.

    No es un sí/no como el del REST (0/1). Lo comprobó Deepal Alternative con
    la app y el volante (20-11-2026) y cuadra con nuestra captura: MQTT 1 y
    REST 0 con el volante apagado. Otro valor → ``None``.
    """
    return {0: False, 1: False, 2: True}.get(to_int(value))


def charge_minutes(value: Any) -> int | None:
    """Minutos de carga restantes; ``8191`` = sin estimación → ``None``."""
    number = to_int(value)
    if number is None or number == CHARGE_TIME_SENTINEL or number < 0:
        return None
    return number


def tire_pressure(value: Any) -> float | None:
    """Presión de una rueda (kPa). ``0`` es el valor de arranque del módulo, no una lectura → ``None``."""
    number = to_float(value)
    return number if number is not None and number > 0 else None


def target_temp(value: Any) -> float | None:
    """Temperatura de consigna; fuera de 16-32 °C es un valor de arranque → ``None``."""
    number = to_float(value)
    return number if number is not None and MIN_TARGET_TEMP_C <= number <= MAX_TARGET_TEMP_C else None


def tenths(value: Any) -> float | None:
    """Valor en décimas → unidades (``225`` → ``22.5``)."""
    number = to_float(value)
    return None if number is None else number / 10


#: Humedad absoluta máxima creíble (g/m³): el aire saturado a 50 °C tiene ~83.
MAX_ABSOLUTE_HUMIDITY: Final = 100.0


def absolute_humidity(value: Any) -> float | None:
    """Humedad absoluta del habitáculo en g/m³ (``innerHumidity``, en décimas).

    No es un porcentaje: con nueve lecturas reales (30-09 a 11-10-2026, 26-28,5
    °C dentro) los valores de 34 a 157 solo cuadran como g/m³ x 10 (del 14 % al
    62 % de humedad relativa). Como % salían saltos imposibles (97 % y, un rato
    después, 11,8 %). Lo mismo vio Deepal Alternative 1.9 en el REST.
    ``0`` es "sin lectura" (módulo dormido) → ``None``.
    """
    number = tenths(value)
    return number if number is not None and 0 < number <= MAX_ABSOLUTE_HUMIDITY else None


def relative_humidity(absolute: float | None, temp_c: float | None) -> float | None:
    """Humedad relativa (%) a partir de la absoluta (g/m³) y la temperatura (°C).

    Fórmula de Magnus (coeficientes de Sonntag, válida de -45 a 60 °C):
    presión de saturación ``e_s = 6,112·exp(17,62·T/(243,12+T))`` hPa y
    presión del vapor ``e = AH·(T+273,15)/216,7`` hPa; ``HR = 100·e/e_s``.
    Se limita a 0-100 % y se redondea a un decimal.
    """
    if absolute is None or temp_c is None or not -45 <= temp_c <= 60:
        return None
    saturation = 6.112 * math.exp(17.62 * temp_c / (243.12 + temp_c))
    vapour = absolute * (temp_c + 273.15) / 216.7
    return round(min(100.0, max(0.0, 100 * vapour / saturation)), 1)


def locked_if_zero(value: Any) -> bool | None:
    """Cerradura: ``0`` = bloqueada → ``True``. ⚠️ Pendiente de confirmar en S05.

    Lo indica el material de referencia (``driverLock == 0``). Si se demuestra lo contrario, se
    cambia aquí y todas las entidades de cierre se corrigen a la vez.
    """
    number = to_int(value)
    return None if number is None else number == 0


def timestamp(value: Any) -> datetime | None:
    """Fecha del informe del coche → ``datetime`` en UTC.

    Acepta texto ISO 8601 (``"2026-09-30T10:00:00Z"``) y números epoch en
    segundos o milisegundos.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        seconds = value / 1000 if abs(value) >= 100_000_000_000 else value
        try:
            return datetime.fromtimestamp(seconds, UTC)
        except (OverflowError, OSError, ValueError):
            return None
    if isinstance(value, str) and value.strip():
        text = value.strip()
        if text.lstrip("-").isdigit():
            return timestamp(int(text))
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)
    return None

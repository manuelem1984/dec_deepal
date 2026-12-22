"""Pruebas de rc5: dos coches en la misma cuenta y cierre de conexión del broker.

Caso real (01-10-2026): con dos S05 en la misma cuenta, las dos lecturas MQTT
se hacían a la vez con el mismo identificador de cliente; el broker cerraba
una de las dos conexiones (``IncompleteReadError``) y la integración no
arrancaba porque ese error no se trataba como recuperable.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from custom_components.dec_deepal.api import client as client_module
from custom_components.dec_deepal.api.client import DeepalClient
from custom_components.dec_deepal.api.models import VehicleInfo
from custom_components.dec_deepal.api.mqtt import client as mqtt_client


async def test_broker_disconnect_becomes_connection_error(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _dropped(*_args: object):  # noqa: ANN202
        raise asyncio.IncompleteReadError(b"", 1)

    monkeypatch.setattr(mqtt_client, "_read_telemetry", _dropped)
    monkeypatch.setattr(mqtt_client, "_wake_vehicle", _dropped)
    with pytest.raises(ConnectionError):
        await mqtt_client.read_telemetry(None, "token", None)
    with pytest.raises(ConnectionError):
        await mqtt_client.wake_vehicle(None, "token", None)


async def test_mqtt_sessions_of_one_account_run_one_at_a_time(monkeypatch: pytest.MonkeyPatch) -> None:
    active = 0
    max_active = 0

    async def _fake_session(self, vehicle):  # noqa: ANN001, ANN202
        return SimpleNamespace(), "token"

    async def _fake_read(connection, token, ssl_context):  # noqa: ANN001, ANN202
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        await asyncio.sleep(0.05)
        active -= 1
        return "lectura"

    monkeypatch.setattr(DeepalClient, "_mqtt_session", _fake_session)
    monkeypatch.setattr(client_module, "read_telemetry", _fake_read)
    monkeypatch.setattr(client_module, "wake_vehicle", _fake_read)

    client = DeepalClient(SimpleNamespace(session=SimpleNamespace(refresh_token=None)))
    car1 = VehicleInfo(vehicle_id="1")
    car2 = VehicleInfo(vehicle_id="2")
    results = await asyncio.gather(
        client.read_mqtt(car1, None), client.read_mqtt(car2, None), client.wake(car1, None)
    )
    assert results == ["lectura", "lectura", "lectura"]
    assert max_active == 1  # nunca dos conexiones MQTT a la vez


async def test_refresh_does_not_repeat_when_token_unchanged() -> None:
    """Cerca de la caducidad el servidor devuelve el mismo token: no insistir.

    Caso real (05-10-2026): 7 renovaciones en 2 minutos, una por lectura.
    """
    from custom_components.dec_deepal.api.account import DeepalAccount

    session = SimpleNamespace(access_token="A", refresh_token="R", expires_soon=lambda: True)
    account = DeepalAccount(SimpleNamespace(session=session))
    calls = []

    async def _refresh() -> None:
        calls.append(1)  # el servidor no rota el token

    account.auth = SimpleNamespace(refresh=_refresh)
    await account.ensure_fresh()
    await account.ensure_fresh()
    await account.ensure_fresh()
    assert len(calls) == 1
    # Si el servidor rechaza el token, la renovación forzada no se frena.
    assert await account.refresh(force=True) is False
    assert len(calls) == 2


async def test_busy_server_does_not_ask_to_log_in_again() -> None:
    """Un 429 o un 5xx al renovar es pasajero: no es una sesión caducada (2.6.0b20)."""
    from custom_components.dec_deepal.api.account import DeepalAccount
    from custom_components.dec_deepal.api.errors import (
        DeepalApiError,
        DeepalAuthError,
        DeepalRateLimitError,
    )

    session = SimpleNamespace(access_token="A", refresh_token="R", expires_soon=lambda: True)
    account = DeepalAccount(SimpleNamespace(session=session))

    async def rejected() -> None:
        raise DeepalAuthError("token caducado")

    async def outcome(error: Exception) -> Exception:
        async def _refresh() -> None:
            raise error

        account.auth = SimpleNamespace(refresh=_refresh)
        with pytest.raises(DeepalApiError) as caught:
            await account.call(rejected)
        return caught.value

    busy = DeepalRateLimitError("espera", status=429, retry_after=90)
    assert await outcome(busy) is busy  # conserva cuánto hay que esperar
    down = DeepalApiError("no JSON", status=503)
    assert await outcome(down) is down
    # Un rechazo con código sí es de la sesión.
    assert isinstance(await outcome(DeepalApiError("no", code="X_1", status=200)), DeepalAuthError)


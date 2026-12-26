import httpx
import pytest

import src.dashboard.client as dash_client


class DummyResponse:
    def __init__(self, status_code: int, payload: object):
        self.status_code = status_code
        self._payload = payload

    def json(self) -> object:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            request = httpx.Request("POST", "http://127.0.0.1:8000/test")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError(
                f"HTTP {self.status_code}",
                request=request,
                response=response,
            )


def test_check_api_health_online_e_offline(monkeypatch):
    monkeypatch.setattr(
        dash_client.httpx,
        "get",
        lambda *_args, **_kwargs: DummyResponse(200, {"status": "ok"}),
    )
    assert dash_client.check_api_health() is True

    def raise_connect_error(*_args, **_kwargs):
        raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(dash_client.httpx, "get", raise_connect_error)
    assert dash_client.check_api_health() is False


def test_send_reading_monta_payload_e_retorna_resposta(monkeypatch):
    captured: dict[str, object] = {}

    def fake_post(url: str, json: dict, timeout: float):
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        return DummyResponse(
            200,
            {
                "id": 10,
                "room_id": json["room_id"],
                "predicted_occupancy": 0,
                "hvac_action": "ECO / DESLIGAR AC (Sala ociosa - economia de energia)",
                "actuator": {
                    "relay_on": False,
                    "hvac_mode": "ECO_OFF",
                    "reason": "ECO / DESLIGAR AC (Sala ociosa - economia de energia)",
                },
            },
        )

    monkeypatch.setattr(dash_client.httpx, "post", fake_post)

    result = dash_client.send_reading(
        room_id="BlocoA-Sala204",
        device_id="emulator-sala-vazia",
        temperature=25.5,
        humidity=50.0,
        light=410.0,
        co2=430.0,
        pir_motion=0,
        scheduled_class=0,
    )

    assert str(captured["url"]).endswith("/api/leituras")
    payload = captured["json"]
    assert isinstance(payload, dict)
    assert payload["room_id"] == "BlocoA-Sala204"
    assert payload["device_id"] == "emulator-sala-vazia"
    assert payload["temperature"] == 25.5
    assert payload["pir_motion"] == 0
    assert payload["scheduled_class"] == 0
    assert "timestamp" in payload
    assert result["id"] == 10
    assert result["actuator"]["hvac_mode"] == "ECO_OFF"


def test_fetch_history_com_e_sem_room_id(monkeypatch):
    calls: list[tuple[str, dict | None]] = []

    def fake_get(url: str, params: dict | None = None, timeout: float = 5.0):
        calls.append((url, params))
        return DummyResponse(
            200,
            [
                {"id": 1, "room_id": "BlocoA-Sala204", "temperature": 24.0},
                {"id": 2, "room_id": "BlocoB-Lab102", "temperature": 22.0},
            ],
        )

    monkeypatch.setattr(dash_client.httpx, "get", fake_get)

    all_rows = dash_client.fetch_history(limit=50, room_id=None)
    assert len(all_rows) == 2
    assert calls[-1][1] == {"limit": 50}

    filtered_rows = dash_client.fetch_history(limit=20, room_id="BlocoA-Sala204")
    assert len(filtered_rows) == 2
    assert calls[-1][1] == {"limit": 20, "room_id": "BlocoA-Sala204"}


def test_derive_actuator_prioriza_objeto_actuator():
    row = {
        "predicted_occupancy": 1,
        "scheduled_class": 1,
        "temperature": 30.0,
        "actuator": {"relay_on": False, "hvac_mode": "ECO_OFF"},
    }
    relay_on, hvac_mode = dash_client.derive_actuator(row)
    assert relay_on is False
    assert hvac_mode == "ECO_OFF"


def test_derive_actuator_aplica_regra_fallback_quando_sem_actuator():
    eco_row = {
        "predicted_occupancy": 0,
        "scheduled_class": 0,
        "temperature": 24.5,
    }
    assert dash_client.derive_actuator(eco_row) == (False, "ECO_OFF")

    active_row = {
        "predicted_occupancy": 0,
        "scheduled_class": 0,
        "temperature": 23.0,
    }
    assert dash_client.derive_actuator(active_row) == (False, "ECO_OFF")


def test_fallback_actuator_decision_offline():
    occ, relay, mode, action = dash_client.fallback_actuator_decision(
        pir_motion=False,
        scheduled_class=False,
        temperature=26.0,
    )
    assert occ == 0
    assert relay is False
    assert mode == "ECO_OFF"
    assert "contingência" in action.lower()

    occ2, relay2, mode2, _ = dash_client.fallback_actuator_decision(
        pir_motion=True,
        scheduled_class=False,
        temperature=25.0,
    )
    assert occ2 == 1
    assert relay2 is True
    assert mode2 == "ACTIVE_ON"

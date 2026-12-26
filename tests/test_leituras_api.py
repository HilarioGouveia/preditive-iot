from fastapi.testclient import TestClient
import pytest

import src.api.main as api_main
import src.config as app_config
import src.database as app_db


@pytest.fixture()
def client(tmp_path, monkeypatch):
    temp_db = tmp_path / "test_telemetry.db"
    temp_model = tmp_path / "test_model.joblib"

    monkeypatch.setattr(app_config, "DB_PATH", temp_db)
    monkeypatch.setattr(app_db, "DB_PATH", temp_db)
    monkeypatch.setattr(app_config, "MODEL_PATH", temp_model)

    with TestClient(api_main.app) as test_client:
        yield test_client


def test_cenario_economia_desliga_atuador_quando_vazio_sem_aula_e_calor(client, monkeypatch):
    def fake_predict(**kwargs):
        return 0, 0.08, "ECO / DESLIGAR AC (Sala ociosa - economia de energia)"

    monkeypatch.setattr(api_main, "predict_occupancy", fake_predict)

    payload = {
        "timestamp": "2026-12-01T14:00:00",
        "device_id": "esp32-bancada-01",
        "room_id": "BlocoA-Sala204",
        "temperature": 26.0,
        "humidity": 52.0,
        "light": 380.0,
        "co2": 430.0,
        "pir_motion": 0,
        "scheduled_class": 0,
    }

    response = client.post("/api/leituras", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["predicted_occupancy"] == 0
    assert data["occupancy_probability"] == pytest.approx(0.08)
    assert data["actuator"]["relay_on"] is False
    assert data["actuator"]["hvac_mode"] == "ECO_OFF"

    historico = client.get("/api/historico", params={"room_id": "BlocoA-Sala204"})
    assert historico.status_code == 200
    assert len(historico.json()) == 1
    assert historico.json()[0]["predicted_occupancy"] == 0


def test_cenario_ocupacao_mantem_atuador_ligado_em_pico_de_calor(client, monkeypatch):
    def fake_predict(**kwargs):
        return 1, 0.94, "MANTER / RESFRIAR (Sala ativa ou aula agendada)"

    monkeypatch.setattr(api_main, "predict_occupancy", fake_predict)

    payload = {
        "timestamp": "2026-12-01T14:15:00",
        "device_id": "esp32-bancada-01",
        "room_id": "BlocoA-Sala204",
        "temperature": 29.5,
        "humidity": 65.0,
        "light": 460.0,
        "co2": 920.0,
        "pir_motion": 1,
        "scheduled_class": 1,
    }

    response = client.post("/api/leituras", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["predicted_occupancy"] == 1
    assert data["occupancy_probability"] == pytest.approx(0.94)
    assert data["actuator"]["relay_on"] is True
    assert data["actuator"]["hvac_mode"] == "ACTIVE_ON"


def test_cenario_sem_aula_e_temperatura_amena_desliga_relay(client, monkeypatch):
    def fake_predict(**kwargs):
        return 0, 0.12, "STANDBY (Sala ociosa e clima ameno)"

    monkeypatch.setattr(api_main, "predict_occupancy", fake_predict)

    payload = {
        "timestamp": "2026-12-01T10:00:00",
        "device_id": "esp32-bancada-01",
        "room_id": "BlocoA-Sala204",
        "temperature": 22.0,
        "humidity": 50.0,
        "light": 30.0,
        "co2": 415.0,
        "pir_motion": 0,
        "scheduled_class": 0,
    }

    response = client.post("/api/leituras", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["predicted_occupancy"] == 0
    assert data["actuator"]["relay_on"] is False
    assert data["actuator"]["hvac_mode"] == "ECO_OFF"


def test_payload_invalido_retorna_422(client):
    invalid_payload = {
        "timestamp": "2026-12-01T14:00:00",
        "temperature": 24.0,
        "humidity": 50.0,
        "light": 200.0,
        "pir_motion": 5,  # Fora do intervalo permitido (0 ou 1)
        "scheduled_class": 1,
    }

    response = client.post("/api/leituras", json=invalid_payload)
    assert response.status_code == 422

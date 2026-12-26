import pandas as pd
import pytest

import src.config as app_config
import src.ml_pipeline as ml_pipe


@pytest.fixture()
def isolated_ml_env(tmp_path, monkeypatch):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    model_path = tmp_path / "occupancy_model.joblib"

    monkeypatch.setattr(app_config, "DATA_RAW_DIR", raw_dir)
    monkeypatch.setattr(ml_pipe, "DATA_RAW_DIR", raw_dir)
    monkeypatch.setattr(app_config, "MODEL_PATH", model_path)
    monkeypatch.setattr(ml_pipe, "MODEL_PATH", model_path)

    rows = []
    base_times = pd.date_range("2026-12-01 08:00:00", periods=40, freq="15min")
    for idx, dt in enumerate(base_times):
        occupied = 1 if idx % 2 == 0 else 0
        rows.append(
            {
                "date": dt.isoformat(),
                "Temperature": 24.5 if occupied == 1 else 20.5,
                "Humidity": 56.0 if occupied == 1 else 46.0,
                "Light": 450.0 if occupied == 1 else 20.0,
                "CO2": 900.0 if occupied == 1 else 420.0,
                "Occupancy": occupied,
            }
        )

    csv_file = raw_dir / "datatraining_sample.csv"
    pd.DataFrame(rows).to_csv(csv_file, index=False)

    return {
        "raw_dir": raw_dir,
        "model_path": model_path,
        "csv_file": csv_file,
    }


def test_treinamento_e_persistencia_do_modelo(isolated_ml_env):
    metrics = ml_pipe.train_and_save_model()

    assert isolated_ml_env["model_path"].exists()
    assert "UCI local" in str(metrics["source"])
    assert 0.0 <= float(metrics["accuracy"]) <= 1.0
    assert 0.0 <= float(metrics["f1_score"]) <= 1.0


def test_predicao_ocupacao_com_presenca_e_luz_alta(isolated_ml_env):
    ml_pipe.train_and_save_model()

    predicted, prob, action = ml_pipe.predict_occupancy(
        timestamp_iso="2026-12-01T14:00:00",
        temperature=25.0,
        humidity=58.0,
        light=480.0,
        co2=950.0,
        pir_motion=1,
        scheduled_class=1,
    )

    assert predicted == 1
    assert 0.5 <= prob <= 1.0
    assert "MANTER / RESFRIAR" in action


def test_regra_economia_quando_vazio_sem_aula_e_temperatura_alta(isolated_ml_env, monkeypatch):
    class DummyLowProbModel:
        def predict_proba(self, _X):
            return [[0.92, 0.08]]

    monkeypatch.setattr(ml_pipe, "load_model", lambda: DummyLowProbModel())

    predicted, prob, action = ml_pipe.predict_occupancy(
        timestamp_iso="2026-12-01T15:00:00",
        temperature=26.0,
        humidity=50.0,
        light=390.0,
        co2=425.0,
        pir_motion=0,
        scheduled_class=0,
    )

    assert predicted == 0
    assert prob == pytest.approx(0.08)
    assert "ECO / DESLIGAR AC" in action


def test_regra_standby_quando_vazio_sem_aula_e_clima_ameno(isolated_ml_env, monkeypatch):
    class DummyLowProbModel:
        def predict_proba(self, _X):
            return [[0.90, 0.10]]

    monkeypatch.setattr(ml_pipe, "load_model", lambda: DummyLowProbModel())

    predicted, prob, action = ml_pipe.predict_occupancy(
        timestamp_iso="2026-12-01T10:00:00",
        temperature=22.0,
        humidity=48.0,
        light=25.0,
        co2=415.0,
        pir_motion=0,
        scheduled_class=0,
    )

    assert predicted == 0
    assert prob == pytest.approx(0.10)
    assert "STANDBY" in action
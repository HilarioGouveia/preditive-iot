from datetime import datetime
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, accuracy_score
from sklearn.model_selection import train_test_split
from src.config import DATA_RAW_DIR, MODEL_PATH

FEATURE_COLS = ["Temperature", "Humidity", "Light", "CO2", "HumidityRatio", "hour", "is_weekend"]


def _build_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    dt = pd.to_datetime(out["date"])
    out["hour"] = dt.dt.hour
    out["is_weekend"] = (dt.dt.day_of_week >= 5).astype(int)
    if "HumidityRatio" not in out.columns:
        # Aproximação física simples quando não vier pré-calculada pelo sensor/UCI
        out["HumidityRatio"] = (out["Humidity"] / 100.0) * 0.015
    return out


def _generate_fallback_uci_data(n_rows: int = 2000) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    dates = pd.date_range("2026-09-01 07:00:00", periods=n_rows, freq="5min")
    hours = dates.hour
    occupied = ((hours >= 8) & (hours <= 21) & (dates.dayofweek < 5) & (rng.random(n_rows) < 0.72)).astype(int)

    temp = np.where(occupied == 1, rng.normal(23.5, 1.0, n_rows), rng.normal(21.0, 1.2, n_rows))
    humidity = rng.normal(55.0, 6.0, n_rows)
    light = np.where(occupied == 1, rng.normal(420.0, 90.0, n_rows), rng.normal(35.0, 25.0, n_rows))
    co2 = np.where(occupied == 1, rng.normal(850.0, 180.0, n_rows), rng.normal(440.0, 40.0, n_rows))

    return pd.DataFrame(
        {
            "date": dates.astype(str),
            "Temperature": np.round(temp, 2),
            "Humidity": np.round(humidity, 2),
            "Light": np.clip(np.round(light, 1), 0, None),
            "CO2": np.clip(np.round(co2, 1), 380, None),
            "Occupancy": occupied,
        }
    )


def load_uci_dataset() -> tuple[pd.DataFrame, str]:
    csv_files = list(DATA_RAW_DIR.glob("*.csv")) + list(DATA_RAW_DIR.glob("*.txt"))
    if csv_files:
        frames = [pd.read_csv(f) for f in sorted(csv_files)]
        combined = pd.concat(frames, ignore_index=True)
        return combined, f"UCI local ({len(csv_files)} arquivo(s))"
    return _generate_fallback_uci_data(), "Fallback sintético (adicione o CSV do UCI em data/raw/)"


def train_and_save_model() -> dict[str, float | str]:
    raw_df, source = load_uci_dataset()
    df = _build_features(raw_df)

    X = df[FEATURE_COLS]
    y = df["Occupancy"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(n_estimators=150, max_depth=12, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    metrics = {
        "source": source,
        "accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "f1_score": round(float(f1_score(y_test, preds)), 4),
    }
    joblib.dump(model, MODEL_PATH)
    return metrics


def load_model():
    if not MODEL_PATH.exists():
        train_and_save_model()
    return joblib.load(MODEL_PATH)


def predict_occupancy(
    timestamp_iso: str,
    temperature: float,
    humidity: float,
    light: float,
    co2: float,
    pir_motion: int,
    scheduled_class: int,
) -> tuple[int, float, str]:
    model = load_model()
    dt = datetime.fromisoformat(timestamp_iso)
    humidity_ratio = (humidity / 100.0) * 0.015

    row = pd.DataFrame(
        [
            {
                "Temperature": temperature,
                "Humidity": humidity,
                "Light": light,
                "CO2": co2,
                "HumidityRatio": humidity_ratio,
                "hour": dt.hour,
                "is_weekend": int(dt.weekday() >= 5),
            }
        ]
    )[FEATURE_COLS]

    prob = float(model.predict_proba(row)[0][1])

    # Ajuste contextual acadêmico: presença física imediata (PIR) ou aula agendada + luz alta
    if pir_motion == 1 and prob < 0.65:
        prob = min(0.95, prob + 0.30)

    predicted = int(prob >= 0.5)

    if predicted == 1 or scheduled_class == 1:
        action = "MANTER / RESFRIAR (Sala ativa ou aula agendada)"
    elif predicted == 0 and temperature >= 24.0:
        action = "ECO / DESLIGAR AC (Sala ociosa - economia de energia)"
    else:
        action = "STANDBY (Sala ociosa e clima ameno)"

    return predicted, round(prob, 4), action

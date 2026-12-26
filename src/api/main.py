from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from src.actuator_policy import decide_actuator_command
from src.database import fetch_recent_readings, init_db, insert_reading
from src.ml_pipeline import predict_occupancy


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="IoT Ocupação Acadêmica API",
    version="0.2.0",
    lifespan=lifespan,
)


class SensorPayload(BaseModel):
    timestamp: str
    device_id: str = Field(default="esp32-lab-01")
    room_id: str = Field(default="BlocoA-Sala204")
    temperature: float
    humidity: float
    light: float
    co2: float = Field(default=450.0)
    pir_motion: int = Field(ge=0, le=1)
    scheduled_class: int = Field(default=1, ge=0, le=1)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/leituras")
def receive_reading(payload: SensorPayload) -> dict:
    try:
        predicted, prob, action = predict_occupancy(
            timestamp_iso=payload.timestamp,
            temperature=payload.temperature,
            humidity=payload.humidity,
            light=payload.light,
            co2=payload.co2,
            pir_motion=payload.pir_motion,
            scheduled_class=payload.scheduled_class,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erro na inferência: {exc}") from exc

    record = {
        **payload.model_dump(),
        "predicted_occupancy": predicted,
        "occupancy_probability": prob,
        "hvac_action": action,
    }
    row_id = insert_reading(record)
    actuator = decide_actuator_command(
        predicted_occupancy=predicted,
        scheduled_class=payload.scheduled_class,
        action=action,
    )
    return {"id": row_id, **record, "actuator": actuator.model_dump()}


@app.get("/api/historico")
def get_history(limit: int = Query(default=100, ge=1, le=1000), room_id: str | None = None) -> list[dict]:
    return fetch_recent_readings(limit=limit, room_id=room_id)

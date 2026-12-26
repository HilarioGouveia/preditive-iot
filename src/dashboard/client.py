from datetime import datetime
from typing import Any
import httpx
from src.config import API_URL


def check_api_health(timeout: float = 2.0) -> bool:
    try:
        resp = httpx.get(f"{API_URL}/health", timeout=timeout)
        return resp.status_code == 200
    except httpx.HTTPError:
        return False


def send_reading(
    *,
    room_id: str,
    device_id: str,
    temperature: float,
    humidity: float,
    light: float,
    co2: float,
    pir_motion: int,
    scheduled_class: int,
    timeout: float = 5.0,
) -> dict[str, Any]:
    payload = {
        "timestamp": datetime.now().isoformat(),
        "device_id": device_id,
        "room_id": room_id,
        "temperature": float(temperature),
        "humidity": float(humidity),
        "light": float(light),
        "co2": float(co2),
        "pir_motion": int(pir_motion),
        "scheduled_class": int(scheduled_class),
    }
    resp = httpx.post(f"{API_URL}/api/leituras", json=payload, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def fetch_history(
    limit: int = 80,
    room_id: str | None = None,
    timeout: float = 5.0,
) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"limit": limit}
    if room_id:
        params["room_id"] = room_id
    resp = httpx.get(f"{API_URL}/api/historico", params=params, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def derive_actuator(row: dict[str, Any]) -> tuple[bool, str]:
    actuator = row.get("actuator")
    if isinstance(actuator, dict) and "relay_on" in actuator and "hvac_mode" in actuator:
        return bool(actuator["relay_on"]), str(actuator["hvac_mode"])

    is_eco_off = (
        int(row.get("predicted_occupancy", 0)) == 0
        and int(row.get("scheduled_class", 0)) == 0
    )
    return (False, "ECO_OFF") if is_eco_off else (True, "ACTIVE_ON")


def fallback_actuator_decision(
    *,
    pir_motion: bool,
    scheduled_class: bool,
    temperature: float,
) -> tuple[int, bool, str, str]:
    predicted_occupancy = 1 if (pir_motion or scheduled_class) else 0
    if predicted_occupancy == 0 and not scheduled_class:
        action = (
            "ECO / DESLIGAR AC (Modo contingência offline)"
            if temperature >= 24.0
            else "STANDBY / ATUADOR DESLIGADO (Modo contingência offline)"
        )
        return 0, False, "ECO_OFF", action
    return predicted_occupancy, True, "ACTIVE_ON", "MANTER / RESFRIAR (Modo contingência offline)"

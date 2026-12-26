import argparse
from datetime import datetime
import random
import time
import httpx
from src.config import API_URL


def generate_telemetry(scenario: str, device_id: str, room_id: str) -> dict:
    if scenario == "aula_cheia":
        pir = 1 if random.random() < 0.9 else 0
        light = round(random.uniform(350, 550), 1)
        co2 = round(random.uniform(750, 1150), 1)
        temp = round(random.uniform(23.5, 26.0), 2)
        humidity = round(random.uniform(50, 62), 2)
        scheduled_class = 1
    elif scenario == "desperdicio_energia":
        # Sala vazia (PIR=0, CO2 baixo), mas luz acesa e temperatura alta
        pir = 0
        light = round(random.uniform(320, 480), 1)
        co2 = round(random.uniform(410, 490), 1)
        temp = round(random.uniform(24.5, 27.0), 2)
        humidity = round(random.uniform(48, 58), 2)
        scheduled_class = 0
    else:  # "ociosa_normal"
        pir = 0
        light = round(random.uniform(5, 45), 1)
        co2 = round(random.uniform(400, 460), 1)
        temp = round(random.uniform(20.5, 22.8), 2)
        humidity = round(random.uniform(45, 55), 2)
        scheduled_class = 0

    return {
        "timestamp": datetime.now().isoformat(),
        "device_id": device_id,
        "room_id": room_id,
        "temperature": temp,
        "humidity": humidity,
        "light": light,
        "co2": co2,
        "pir_motion": pir,
        "scheduled_class": scheduled_class,
    }


def run_simulator(interval: float = 3.0, scenario: str = "misto") -> None:
    scenarios_cycle = ["aula_cheia", "desperdicio_energia", "ociosa_normal"]
    idx = 0

    print(f"Simulador ESP32 iniciado -> {API_URL}/api/leituras (cenário={scenario})")
    with httpx.Client(timeout=5.0) as client:
        while True:
            current_scenario = (
                scenarios_cycle[idx % len(scenarios_cycle)] if scenario == "misto" else scenario
            )
            idx += 1
            payload = generate_telemetry(
                scenario=current_scenario,
                device_id="esp32-sim-01",
                room_id="BlocoA-Sala204",
            )
            try:
                resp = client.post(f"{API_URL}/api/leituras", json=payload)
                resp.raise_for_status()
                data = resp.json()
                print(
                    f"[{current_scenario}] Ocupação={data['predicted_occupancy']} "
                    f"({data['occupancy_probability']*100:.1f}%) | Ação={data['hvac_action']}"
                )
            except httpx.HTTPError as exc:
                print(f"Falha ao enviar leitura para FastAPI: {exc}")
            time.sleep(interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulador de nó ESP32 para ambiente acadêmico")
    parser.add_argument("--interval", type=float, default=3.0, help="Intervalo em segundos")
    parser.add_argument(
        "--scenario",
        type=str,
        default="misto",
        choices=["misto", "aula_cheia", "desperdicio_energia", "ociosa_normal"],
    )
    args = parser.parse_args()
    run_simulator(interval=args.interval, scenario=args.scenario)
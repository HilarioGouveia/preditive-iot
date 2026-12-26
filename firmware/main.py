import time
import ujson
import network
import ntptime
import urequests
from machine import Pin, ADC
import dht

# --- Configurações de Rede e API ---
WIFI_SSID = "SEU_WIFI"
WIFI_PASSWORD = "SUA_SENHA"
API_URL = "http://192.168.1.50:8000/api/leituras"  # Substitua pelo IP do seu notebook

DEVICE_ID = "esp32-bancada-01"
ROOM_ID = "BlocoA-Sala204"
SCHEDULED_CLASS = 1
INTERVAL_SECONDS = 5

# --- Inicialização dos Sensores e Atuador ---
pir = Pin(27, Pin.IN)
dht_sensor = dht.DHT22(Pin(4))
actuator_pin = Pin(26, Pin.OUT)
actuator_pin.value(0)

ldr_adc = ADC(Pin(34))
ldr_adc.atten(ADC.ATTN_11DB)
ldr_adc.width(ADC.WIDTH_12BIT)


def connect_wifi() -> None:
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Conectando ao Wi-Fi:", WIFI_SSID)
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        timeout = 20
        while not wlan.isconnected() and timeout > 0:
            time.sleep(1)
            timeout -= 1
    if not wlan.isconnected():
        raise RuntimeError("Falha ao conectar no Wi-Fi")
    print("Wi-Fi conectado! IP do ESP32:", wlan.ifconfig()[0])


def sync_time() -> None:
    try:
        ntptime.settime()
        print("Relógio sincronizado via NTP.")
    except OSError as exc:
        print("Aviso: falha no NTP, usando relógio local:", exc)


def iso_timestamp_brt() -> str:
    t = time.localtime(time.time() - 3 * 3600)
    return "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:02d}".format(
        t[0], t[1], t[2], t[3], t[4], t[5]
    )


def read_ldr_lux_approx() -> float:
    raw = ldr_adc.read()
    return round((raw / 4095.0) * 600.0, 1)


def apply_actuator(relay_on: bool, hvac_mode: str) -> None:
    actuator_pin.value(1 if relay_on else 0)
    print("Atuador -> relay_on:", relay_on, "| modo:", hvac_mode)


def main() -> None:
    connect_wifi()
    sync_time()

    while True:
        try:
            dht_sensor.measure()
            temp = round(float(dht_sensor.temperature()), 2)
            humidity = round(float(dht_sensor.humidity()), 2)
            pir_motion = int(pir.value())
            light = read_ldr_lux_approx()
            co2_est = 780.0 if pir_motion == 1 else 430.0

            payload = {
                "timestamp": iso_timestamp_brt(),
                "device_id": DEVICE_ID,
                "room_id": ROOM_ID,
                "temperature": temp,
                "humidity": humidity,
                "light": light,
                "co2": co2_est,
                "pir_motion": pir_motion,
                "scheduled_class": SCHEDULED_CLASS,
            }

            resp = urequests.post(API_URL, json=payload, headers={"Content-Type": "application/json"})
            if resp.status_code == 200:
                data = ujson.loads(resp.text)
                actuator = data.get("actuator")
                if actuator:
                    apply_actuator(bool(actuator.get("relay_on")), str(actuator.get("hvac_mode")))
            else:
                print("Status HTTP inesperado:", resp.status_code)
            resp.close()

        except Exception as exc:
            print("Erro no ciclo de leitura/envio:", exc)

        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
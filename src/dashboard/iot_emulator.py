from datetime import datetime
import httpx
import streamlit as st
from src.config import API_URL

st.set_page_config(
    page_title="Emulador IoT Acadêmico",
    page_icon="🏫",
    layout="wide",
)

st.title("🏫 Emulador Visual IoT - Ocupação Acadêmica")
st.divider()

SCENARIOS = {
    "pico_calor": {
        "temp": 32,
        "hum": 70,
        "light": 800,
        "co2": 950,
        "pir": True,
        "class": True,
    },
    "aula_normal": {
        "temp": 24,
        "hum": 55,
        "light": 600,
        "co2": 780,
        "pir": True,
        "class": True,
    },
    "sala_vazia": {
        "temp": 25,
        "hum": 50,
        "light": 400,
        "co2": 425,
        "pir": False,
        "class": False,
    },
}

defaults = {
    "emu_temp": 25,
    "emu_hum": 60,
    "emu_light": 500,
    "emu_co2": 700,
    "emu_pir": True,
    "emu_class": True,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def apply_scenario(name: str) -> None:
    s = SCENARIOS[name]
    st.session_state["emu_temp"] = s["temp"]
    st.session_state["emu_hum"] = s["hum"]
    st.session_state["emu_light"] = s["light"]
    st.session_state["emu_co2"] = s["co2"]
    st.session_state["emu_pir"] = s["pir"]
    st.session_state["emu_class"] = s["class"]


def fallback_decision(pir: bool, scheduled: bool, temp: float) -> tuple[int, bool, str, str]:
    occ = 1 if (pir or scheduled) else 0
    if occ == 0 and not scheduled:
        action = (
            "ECO / DESLIGAR AC (Fallback offline)"
            if temp >= 24.0
            else "STANDBY / ATUADOR DESLIGADO (Fallback offline)"
        )
        return 0, False, "ECO_OFF", action
    return occ, True, "ACTIVE_ON", "MANTER / RESFRIAR (Fallback offline)"


# Sidebar - Sensores Virtuais
st.sidebar.header("🎛️ Sensores Virtuais")
room_id = st.sidebar.text_input("Sala / Ambiente", value="BlocoA-Sala204")
temperatura = st.sidebar.slider("🌡️ Temperatura (°C)", min_value=15, max_value=40, key="emu_temp")
umidade = st.sidebar.slider("💧 Umidade (%)", min_value=10, max_value=100, key="emu_hum")
luminosidade = st.sidebar.slider("☀️ Luminosidade (lux)", min_value=0, max_value=1000, key="emu_light")
co2 = st.sidebar.slider("🌬️ CO2 estimado (ppm)", min_value=380, max_value=2000, step=10, key="emu_co2")
movimento = st.sidebar.toggle("🚶 Movimento Detectado (PIR)", key="emu_pir")
scheduled_class = st.sidebar.toggle("📚 Aula Agendada", key="emu_class")

payload = {
    "timestamp": datetime.now().isoformat(),
    "device_id": "esp32-emulator-ui",
    "room_id": room_id,
    "temperature": float(temperatura),
    "humidity": float(umidade),
    "light": float(luminosidade),
    "co2": float(co2),
    "pir_motion": int(movimento),
    "scheduled_class": int(scheduled_class),
}

# Cenários rápidos (atualizam os controles via callback)
st.subheader("🎬 Cenários de Demonstração")
c1, c2, c3 = st.columns(3)
c1.button("🔥 Pico de Calor", on_click=apply_scenario, args=("pico_calor",), width="stretch")
c2.button("📚 Aula Normal", on_click=apply_scenario, args=("aula_normal",), width="stretch")
c3.button("🚫 Sala Vazia (25°C)", on_click=apply_scenario, args=("sala_vazia",), width="stretch")

st.divider()

# Envio para FastAPI
api_result = st.session_state.get("last_api_result")
offline_mode = False

if st.button("📡 Enviar Leitura para FastAPI", type="primary", width="stretch"):
    try:
        resp = httpx.post(f"{API_URL}/api/leituras", json=payload, timeout=5.0)
        resp.raise_for_status()
        api_result = resp.json()
        st.session_state["last_api_result"] = api_result
        st.success(f"Leitura #{api_result['id']} registrada no FastAPI.")
    except httpx.HTTPError:
        offline_mode = True
        st.warning("API FastAPI indisponível. Exibindo decisão local de contingência.")

if api_result and not offline_mode:
    predicted_occupancy = int(api_result["predicted_occupancy"])
    actuator = api_result.get("actuator", {})
    relay_on = bool(actuator.get("relay_on", True))
    hvac_mode = str(actuator.get("hvac_mode", "ACTIVE_ON"))
    hvac_action = str(api_result.get("hvac_action", ""))
else:
    predicted_occupancy, relay_on, hvac_mode, hvac_action = fallback_decision(
        pir=bool(movimento),
        scheduled=bool(scheduled_class),
        temp=float(temperatura),
    )

# Digital Twin + Telemetria
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("🏫 Sala Digital")
    if predicted_occupancy == 1:
        luz = "💡 LIGADA" if luminosidade < 400 else "☀️ ILUMINAÇÃO NATURAL"
        ar = "❄️ HVAC ATIVO" if relay_on else "🌱 HVAC ECO_OFF"
        st.success("✅ Sala Ocupada (Modelo)")
        st.markdown(f"### 👩‍🎓 👨‍🎓 👩‍🎓 👨‍🎓\n\n🖥️ Aula / atividade em andamento\n\n{luz}\n\n{ar}")
    else:
        st.warning("🚫 Sala Livre (Modelo)")
        st.markdown(
            f"### 🪑 🪑 🪑 🪑\n\nSem ocupação prevista\n\n"
            f"{'🌱 Relé desligado (ECO_OFF)' if not relay_on else '🔌 Relé mantido ligado'}"
        )
    if hvac_action:
        st.caption(f"Ação recomendada: {hvac_action}")

with col2:
    st.subheader("📊 Telemetria Atual")
    st.metric("Temperatura", f"{temperatura} °C")
    st.metric("Umidade", f"{umidade}%")
    st.metric("Luminosidade", f"{luminosidade} lux")
    st.metric("CO2", f"{co2} ppm")

st.divider()

colA, colB, colC = st.columns(3)
colA.metric("👥 Ocupação Prevista", predicted_occupancy)
colB.metric("🔌 Relé", "ON" if relay_on else "OFF")
colC.metric("❄️ HVAC", hvac_mode)

st.divider()
st.subheader("📈 Payload / Estado Atual")
st.json(api_result if (api_result and not offline_mode) else payload)

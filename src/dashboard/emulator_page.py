import httpx
import streamlit as st

from src.dashboard.client import derive_actuator, fallback_actuator_decision, send_reading
from src.dashboard.svg_floorplan import render as render_floorplan


SCENARIOS = {
    "pico_calor": {
        "temp": 32.0,
        "hum": 70.0,
        "light": 800.0,
        "co2": 950.0,
        "pir": True,
        "class": True,
        "label": "Pico de Calor",
    },
    "aula_normal": {
        "temp": 24.0,
        "hum": 55.0,
        "light": 600.0,
        "co2": 780.0,
        "pir": True,
        "class": True,
        "label": "Aula Normal",
    },
    "aula_sem_movimento": {
        "temp": 26.0,
        "hum": 55.0,
        "light": 500.0,
        "co2": 600.0,
        "pir": False,
        "class": True,
        "label": "Aula Agendada Sem Movimento",
    },
    "sala_vazia": {
        "temp": 25.5,
        "hum": 50.0,
        "light": 410.0,
        "co2": 430.0,
        "pir": False,
        "class": False,
        "label": "Sala Vazia (25.5°C)",
    },
}

DEFAULTS = {
    "emu_temp": 25.0,
    "emu_hum": 60.0,
    "emu_light": 500.0,
    "emu_co2": 700.0,
    "emu_pir": True,
    "emu_class": True,
}


def _saved_key(widget_key: str) -> str:
    return f"saved_{widget_key}"


def _save_widget_value(widget_key: str) -> None:
    st.session_state[_saved_key(widget_key)] = st.session_state[widget_key]


def _initialize_sensor_state() -> None:
    for key, default in DEFAULTS.items():
        if _saved_key(key) not in st.session_state:
            st.session_state[_saved_key(key)] = default
        if key not in st.session_state:
            st.session_state[key] = st.session_state[_saved_key(key)]

    st.session_state.setdefault("emu_scenario_label", "Personalizado")


def apply_scenario(name: str) -> None:
    scenario = SCENARIOS[name]
    values = {
        "emu_temp": float(scenario["temp"]),
        "emu_hum": float(scenario["hum"]),
        "emu_light": float(scenario["light"]),
        "emu_co2": float(scenario["co2"]),
        "emu_pir": bool(scenario["pir"]),
        "emu_class": bool(scenario["class"]),
    }
    for key, value in values.items():
        st.session_state[key] = value
        st.session_state[_saved_key(key)] = value
    st.session_state["emu_scenario_label"] = str(scenario["label"])


def reset_sensors() -> None:
    for key, value in DEFAULTS.items():
        st.session_state[key] = value
        st.session_state[_saved_key(key)] = value
    st.session_state["emu_scenario_label"] = "Personalizado"


def render() -> None:
    _initialize_sensor_state()

    st.sidebar.toggle(
        "📚 Aula Agendada",
        key="emu_class",
        on_change=_save_widget_value,
        args=("emu_class",),
    )

    with st.sidebar.expander("🎛️ Sensores do Emulador", expanded=True):
        temperatura = st.slider(
            "🌡️ Temperatura (°C)",
            min_value=15.0,
            max_value=40.0,
            step=0.5,
            key="emu_temp",
            on_change=_save_widget_value,
            args=("emu_temp",),
        )
        umidade = st.slider(
            "💧 Umidade (%)",
            min_value=10.0,
            max_value=100.0,
            step=1.0,
            key="emu_hum",
            on_change=_save_widget_value,
            args=("emu_hum",),
        )
        luminosidade = st.slider(
            "☀️ Luminosidade (lux)",
            min_value=0.0,
            max_value=1000.0,
            step=10.0,
            key="emu_light",
            on_change=_save_widget_value,
            args=("emu_light",),
        )
        co2 = st.slider(
            "🌬️ CO2 estimado (ppm)",
            min_value=380.0,
            max_value=2000.0,
            step=10.0,
            key="emu_co2",
            on_change=_save_widget_value,
            args=("emu_co2",),
        )
        movimento = st.toggle(
            "🚶 Movimento Detectado (PIR)",
            key="emu_pir",
            on_change=_save_widget_value,
            args=("emu_pir",),
        )
        send_clicked = st.button(
            "📡 Enviar Leitura para FastAPI",
            type="primary",
            width="stretch",
        )
        st.button(
            "🔄 Resetar Sensores",
            on_click=reset_sensors,
            width="stretch",
        )

    target_room = st.session_state["target_room"]
    scheduled_class = bool(st.session_state["emu_class"])

    if send_clicked:
        slug = (
            st.session_state["emu_scenario_label"]
            .lower()
            .replace(" ", "-")
            .replace(".", "")
        )
        try:
            response = send_reading(
                room_id=target_room,
                device_id=f"emulator-{slug}",
                temperature=float(temperatura),
                humidity=float(umidade),
                light=float(luminosidade),
                co2=float(co2),
                pir_motion=int(movimento),
                scheduled_class=int(scheduled_class),
            )
            st.session_state["last_emulator_response"] = response
            st.session_state["last_emulator_offline"] = False
            st.sidebar.success(f"Leitura #{response['id']} enviada!")
        except httpx.HTTPError as exc:
            st.session_state["last_emulator_offline"] = True
            st.sidebar.warning(f"API indisponível ({exc}). Usando contingência.")

    st.subheader("🎛️ Emulador IoT — Gêmeo Digital")
    st.divider()

    last_response = st.session_state.get("last_emulator_response")
    is_offline = bool(st.session_state.get("last_emulator_offline", False))
    api_online = bool(st.session_state.get("api_online", False))
    api_recovered = is_offline and api_online

    if api_recovered:
        st.info(
            "A API voltou a responder. O estado abaixo é uma prévia local da última "
            "tentativa que falhou e ainda não foi registrada. Envie uma nova leitura "
            "pelos controles do emulador para sincronizar o histórico."
        )

    if last_response and not is_offline:
        predicted_occupancy = int(last_response["predicted_occupancy"])
        relay_on, hvac_mode = derive_actuator(last_response)
        hvac_action = str(last_response.get("hvac_action", ""))
    else:
        predicted_occupancy, relay_on, hvac_mode, hvac_action = fallback_actuator_decision(
            pir_motion=bool(movimento),
            scheduled_class=scheduled_class,
            temperature=float(temperatura),
        )
        if api_recovered:
            hvac_action = hvac_action.replace(
                "(Modo contingência offline)",
                "(Prévia local; leitura não enviada)",
            )

    col_twin, col_scenarios = st.columns([3, 1], gap="large")
    with col_twin:
        render_floorplan(
            {
                "occupied": predicted_occupancy == 1,
                "relay_on": relay_on,
                "temperature": temperatura,
                "humidity": umidade,
                "light": luminosidade,
                "co2": co2,
                "pir_motion": movimento,
                "scheduled_class": scheduled_class,
                "api_online": api_online and not is_offline,
            }
        )
        if hvac_action:
            st.caption(f"Ação recomendada: {hvac_action}")

    with col_scenarios:
        st.markdown("#### 🎬 Cenários Rápidos")
        selected_scenario = st.session_state["emu_scenario_label"]
        for scenario_key, label, help_text in [
            ("pico_calor", "🔥 Pico de Calor", None),
            ("aula_normal", "📚 Aula Normal", None),
            (
                "aula_sem_movimento",
                "🕒 Aula sem Movimento",
                "Aula agendada, mas sem movimento detectado pelo sensor PIR.",
            ),
            ("sala_vazia", "🚫 Sala Vazia (25.5°C)", None),
        ]:
            button_args = {
                "on_click": apply_scenario,
                "args": (scenario_key,),
                "type": "primary"
                if selected_scenario == SCENARIOS[scenario_key]["label"]
                else "secondary",
                "width": "stretch",
            }
            if help_text:
                button_args["help"] = help_text
            st.button(
                f"{'✅ ' if selected_scenario == SCENARIOS[scenario_key]['label'] else ''}{label}",
                **button_args,
            )

    with st.expander("📦 Dados da última leitura"):
        st.json(
            last_response
            if last_response and not is_offline
            else {
                "room_id": target_room,
                "temperature": temperatura,
                "humidity": umidade,
                "light": luminosidade,
                "co2": co2,
                "pir_motion": int(movimento),
                "scheduled_class": int(scheduled_class),
                "predicted_occupancy": predicted_occupancy,
                "relay_on": relay_on,
                "hvac_mode": hvac_mode,
            }
        )

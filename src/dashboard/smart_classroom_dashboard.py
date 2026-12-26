import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime

# =====================================================
# CONFIGURAÇÃO
# =====================================================

st.set_page_config(
    page_title="Smart Classroom IoT",
    page_icon="🏫",
    layout="wide"
)

# =====================================================
# ESTADO INICIAL
# =====================================================

DEFAULTS = {
    "temp": 25,
    "hum": 60,
    "light": 500,
    "pir": True,
    "scheduled": True
}

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

if "eventos" not in st.session_state:
    st.session_state.eventos = []

# =====================================================
# FUNÇÕES
# =====================================================

def registrar_evento(texto):
    st.session_state.eventos.insert(
        0,
        {
            "Horário": datetime.now().strftime("%H:%M:%S"),
            "Evento": texto
        }
    )

def aplicar_cenario(nome):

    if nome == "pico_calor":
        st.session_state.temp = 34
        st.session_state.hum = 72
        st.session_state.light = 850
        st.session_state.pir = True
        st.session_state.scheduled = True

        registrar_evento(
            "🔥 Cenário Pico de Calor aplicado"
        )

    elif nome == "aula_cancelada":

        st.session_state.temp = 24
        st.session_state.hum = 50
        st.session_state.light = 550
        st.session_state.pir = False
        st.session_state.scheduled = False

        registrar_evento(
            "📕 Cenário Aula Cancelada aplicado"
        )

    elif nome == "sala_vazia":

        st.session_state.temp = 31
        st.session_state.hum = 55
        st.session_state.light = 920
        st.session_state.pir = False
        st.session_state.scheduled = False

        registrar_evento(
            "🌱 Cenário Sala Vazia com Desperdício aplicado"
        )

def resetar():

    for k, v in DEFAULTS.items():
        st.session_state[k] = v

    registrar_evento(
        "🔄 Sensores resetados"
    )

# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    st.title("🎛️ Laboratório IoT")

    st.slider(
        "🌡️ Temperatura (°C)",
        15,
        40,
        key="temp"
    )

    st.slider(
        "💧 Umidade (%)",
        0,
        100,
        key="hum"
    )

    st.slider(
        "☀️ Luminosidade",
        0,
        1000,
        key="light"
    )

    st.toggle(
        "🚶 Movimento PIR",
        key="pir"
    )

    st.toggle(
        "📚 Aula Agendada",
        key="scheduled"
    )

    st.divider()

    st.subheader("🎬 Cenários")

    if st.button(
        "🔥 Pico de Calor",
        use_container_width=True
    ):
        aplicar_cenario("pico_calor")
        st.rerun()

    if st.button(
        "📕 Aula Cancelada",
        use_container_width=True
    ):
        aplicar_cenario("aula_cancelada")
        st.rerun()

    if st.button(
        "🌱 Sala Vazia",
        use_container_width=True
    ):
        aplicar_cenario("sala_vazia")
        st.rerun()

    st.divider()

    if st.button(
        "🔄 Resetar Sensores",
        use_container_width=True
    ):
        resetar()
        st.rerun()

# =====================================================
# LÓGICA DE NEGÓCIO
# =====================================================

occupied = (
    st.session_state.pir
    or st.session_state.scheduled
)

predicted_occupancy = 1 if occupied else 0

relay_on = (
    predicted_occupancy == 1
    or st.session_state.temp > 28
)

hvac_mode = (
    "ACTIVE_ON"
    if relay_on
    else "ECO_OFF"
)

energy_saving = (
    38
    if not relay_on
    else 12
)

alerts = 0

if st.session_state.temp > 32:
    alerts += 1

if st.session_state.light > 900:
    alerts += 1

# =====================================================
# CABEÇALHO
# =====================================================

st.title("🏫 Smart Classroom Digital Twin")

st.caption(
    "Sistema de ocupação acadêmica e otimização energética"
)

# =====================================================
# KPI EXECUTIVO
# =====================================================

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "👥 Ocupação",
    f"{predicted_occupancy*100}%"
)

c2.metric(
    "⚡ Economia",
    f"{energy_saving}%"
)

c3.metric(
    "❄️ HVAC",
    hvac_mode
)

c4.metric(
    "🚨 Alertas",
    alerts
)

st.divider()

# =====================================================
# DIGITAL TWIN + SENSORES
# =====================================================

col1, col2 = st.columns([3, 1.2])

with col1:

    st.subheader("🏫 Sala Inteligente")

    bg = "#E8F5E9" if occupied else "#ECEFF1"

    status = (
        "SALA OCUPADA"
        if occupied
        else
        "SALA VAZIA"
    )

    pessoas = (
        "👨‍🎓 👩‍🎓 👨‍🎓 👩‍🎓"
        if occupied
        else
        "🪑 🪑 🪑 🪑"
    )

    iluminacao = (
        "💡 Ligada"
        if relay_on
        else
        "🌑 Desligada"
    )

    hvac_text = (
        "❄️ HVAC ATIVO"
        if relay_on
        else
        "🌱 HVAC ECO_OFF"
    )

    st.markdown(
        f"""
        <div style="
            background:{bg};
            border-radius:15px;
            padding:30px;
            text-align:center;
            border:1px solid #DDD;
        ">

            <h2>{status}</h2>

            <h1>{pessoas}</h1>

            <h3>{iluminacao}</h3>

            <h3>{hvac_text}</h3>

            <br>

            <h4>📚 Aula Agendada:
            {'SIM' if st.session_state.scheduled else 'NÃO'}
            </h4>

        </div>
        """,
        unsafe_allow_html=True
    )

with col2:
    st.subheader("📡 Sensores")
    st.metric( "🌡️ Temperatura", f"{st.session_state.temp} °C" )
    st.metric( "💧 Umidade", f"{st.session_state.hum}%" )
    st.metric( "☀️ Luminosidade", f"{st.session_state.light} lux" )
    st.metric( "🚶 Movimento", "SIM" if st.session_state.pir else "NÃO" )   

# =====================================================
# ANALYTICS
# =====================================================

st.divider()

col3, col4 = st.columns(2)

with col3:

    st.subheader("📈 Histórico de Ocupação")

    horas = np.arange(24)

    ocupacao = np.random.randint(
        20,
        95,
        24
    )

    chart = pd.DataFrame(
        {
            "Hora": horas,
            "Ocupação": ocupacao
        }
    )

    st.line_chart(
        chart,
        x="Hora",
        y="Ocupação"
    )

with col4:

    st.subheader("⚡ Consumo Energético")

    consumo = pd.DataFrame(
        {
            "Equipamento": [
                "HVAC",
                "Iluminação",
                "Tomadas"
            ],
            "kWh": [
                45,
                18,
                10
            ]
        }
    )

    st.bar_chart(
        consumo,
        x="Equipamento",
        y="kWh"
    )

# =====================================================
# EVENTOS
# =====================================================

st.divider()

st.subheader("🚨 Centro de Eventos")

if not st.session_state.eventos:

    st.info(
        "Nenhum evento registrado."
    )

else:

    st.dataframe(
        pd.DataFrame(
            st.session_state.eventos
        ),
        use_container_width=True,
        hide_index=True
    )

# =====================================================
# STATUS DA API
# =====================================================

with st.expander("📄 Estado Atual"):

    st.json(
        {
            "temperature":
                st.session_state.temp,

            "humidity":
                st.session_state.hum,

            "light":
                st.session_state.light,

            "pir_motion":
                st.session_state.pir,

            "scheduled_class":
                st.session_state.scheduled,

            "predicted_occupancy":
                predicted_occupancy,

            "relay_on":
                relay_on,

            "hvac_mode":
                hvac_mode
        }
    )
import sys
from pathlib import Path

import streamlit as st

# Streamlit may execute this file with ``src/dashboard`` as the import root,
# especially when launched by absolute path from another working directory.
project_root = str(Path(__file__).resolve().parents[2])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.dashboard.client import check_api_health
from src.dashboard.emulator_page import render as render_emulator
from src.dashboard.monitor_page import render as render_monitor


st.set_page_config(
    page_title="Ocupação & Energia Acadêmica",
    page_icon="🏫",
    layout="wide",
)

st.title("🏫 Monitoramento Preditivo de Ocupação e Energia")


def render_api_status() -> None:
    api_online = check_api_health()
    st.session_state["api_online"] = api_online
    st.sidebar.markdown(
        f"**Status FastAPI:** {'🟢 Online' if api_online else '🔴 Offline'}"
    )
    st.sidebar.caption("Sem atualização periódica; verifica ao atualizar o painel")


monitor_page = st.Page(
    render_monitor,
    title="Monitoramento & Histórico",
    icon="📊",
    url_path="monitoramento",
)
emulator_page = st.Page(
    render_emulator,
    title="Emulador IoT",
    icon="🎛️",
    url_path="emulador",
)
page = st.navigation([monitor_page, emulator_page], position="hidden")

st.sidebar.header("⚙️ Controles do Painel")
render_api_status()
room_options = ["BlocoA-Sala204", "BlocoB-Lab102"]
room_filter = st.sidebar.selectbox(
    "Sala / Ambiente",
    ["Todas", *room_options],
    key="room_filter",
)
st.session_state["target_room"] = (
    room_options[0] if room_filter == "Todas" else room_filter
)

st.sidebar.divider()
st.sidebar.page_link(monitor_page, label="Monitoramento & Histórico", icon="📊")
st.sidebar.page_link(emulator_page, label="Emulador IoT", icon="🎛️")
st.sidebar.divider()

page.run()

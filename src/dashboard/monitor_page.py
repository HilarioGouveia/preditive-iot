import time

import httpx
import pandas as pd
import streamlit as st

from src.dashboard.client import derive_actuator, fetch_history


def render() -> None:
    st.subheader("📊 Monitoramento & Histórico")

    limit = st.sidebar.slider(
        "Quantidade de leituras",
        min_value=20,
        max_value=300,
        value=80,
        step=10,
        key="history_limit",
    )
    auto_refresh = st.sidebar.checkbox(
        "Atualização automática (3s)",
        value=False,
        key="history_auto_refresh",
    )

    room_filter = st.session_state["room_filter"]
    query_room = None if room_filter == "Todas" else room_filter
    history_error = False
    try:
        rows = fetch_history(limit=limit, room_id=query_room)
    except httpx.HTTPError:
        history_error = True
        rows = []

    if history_error:
        st.error(
            "Não foi possível carregar o histórico da API. "
            "O painel não consegue confirmar se há leituras enquanto essa consulta falha. "
            "Confira se a FastAPI está rodando e tente novamente."
        )
        if st.button("🔄 Tentar carregar novamente", key="retry_history"):
            st.rerun()
    elif not rows:
        st.info(
            "A API respondeu, mas ainda não há leituras registradas para este filtro. "
            "Envie uma leitura pelo emulador ou conecte o ESP32 para começar."
        )
    else:
        df = pd.DataFrame(rows)
        derived = [derive_actuator(item) for item in rows]
        df["relay_on"] = [item[0] for item in derived]
        df["hvac_mode"] = [item[1] for item in derived]

        latest = df.iloc[-1]
        eco_count = int((df["hvac_mode"] == "ECO_OFF").sum())

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric(
            "Ocupação Prevista",
            "Ocupada" if int(latest["predicted_occupancy"]) == 1 else "Livre",
        )
        c2.metric(
            "Probabilidade",
            f"{float(latest['occupancy_probability']) * 100:.1f}%",
        )
        c3.metric(
            "Estado do Relé",
            "LIGADO (True)" if bool(latest["relay_on"]) else "DESLIGADO (False)",
        )
        c4.metric("Modo Atual", str(latest["hvac_mode"]))
        c5.metric("Eventos ECO_OFF", f"{eco_count} / {len(df)}")

        if str(latest["hvac_mode"]) == "ECO_OFF":
            st.warning(f"**Modo Economia Ativo (`ECO_OFF`):** {latest.get('hvac_action', '')}")
        else:
            st.info(f"**Operação Normal (`ACTIVE_ON`):** {latest.get('hvac_action', '')}")

        st.subheader("Histórico de Comandos de Energia e Atuação")
        cmd_cols = [
            "timestamp",
            "room_id",
            "temperature",
            "predicted_occupancy",
            "scheduled_class",
            "relay_on",
            "hvac_mode",
            "hvac_action",
        ]
        available_cmd_cols = [col for col in cmd_cols if col in df.columns]
        st.dataframe(df[available_cmd_cols].tail(20).iloc[::-1], width="stretch")

        st.subheader("Histórico de Luminosidade e CO2")
        chart_cols = [col for col in ["light", "co2"] if col in df.columns]
        if chart_cols and "timestamp" in df.columns:
            st.line_chart(df.set_index("timestamp")[chart_cols])

        st.subheader("Últimas Leituras Completas")
        st.dataframe(df.tail(15).iloc[::-1], width="stretch")

    if auto_refresh:
        time.sleep(3)
        st.rerun()

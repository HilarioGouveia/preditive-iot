import streamlit as st


def render(metrics):

    occupied = metrics["occupied"]
    relay_on = metrics["relay_on"]
    temperature = float(metrics["temperature"])
    humidity = float(metrics["humidity"])
    light = float(metrics["light"])
    co2 = float(metrics["co2"])
    pir_motion = bool(metrics["pir_motion"])
    scheduled_class = bool(metrics["scheduled_class"])
    api_online = bool(metrics.get("api_online", False))

    lamp_color = "#FFD54F" if relay_on else "#BDBDBD"
    hvac_color = "#42A5F5" if relay_on else "#CFD8DC"
    pir_color = "#4CAF50" if pir_motion else "#FF7043"
    if temperature <= 22:
        dht_color = "#42A5F5"
    elif temperature <= 28:
        dht_color = "#66BB6A"
    else:
        dht_color = "#EF5350"
    if light < 300:
        ldr_color = "#90A4AE"
    elif light < 700:
        ldr_color = "#FFD54F"
    else:
        ldr_color = "#FFB300"
    if co2 < 800:
        co2_color = "#66BB6A"
    elif co2 < 1200:
        co2_color = "#FFCA28"
    else:
        co2_color = "#EF5350"
    api_color = "#4CAF50" if api_online else "#EF5350"
    api_status = "Online" if api_online else "Offline / contingência"
    pir_status = "Movimento detectado" if pir_motion else "Sem movimento"
    class_status = "Aula agendada" if scheduled_class else "Sem aula agendada"

    people_visibility = (
        "visible"
        if occupied
        else
        "hidden"
    )

    occupancy_color = (
        "#4CAF50"
        if occupied
        else
        "#EF5350"
    )

    svg = f"""
    <svg
        width="100%"
        height="500"
        viewBox="0 0 1000 600"
        xmlns="http://www.w3.org/2000/svg">

        <!-- Sala -->

        <rect
            x="50"
            y="50"
            width="900"
            height="500"
            fill="#FAFAFA"
            stroke="#616161"
            stroke-width="4"
            rx="20"/>

        <!-- Título -->

        <text
            x="500"
            y="90"
            text-anchor="middle"
            font-size="28"
            font-weight="bold">

            Sala Inteligente
        </text>

        <!-- HVAC -->

        <rect
            x="760"
            y="80"
            width="120"
            height="50"
            rx="10"
            fill="{hvac_color}" />

        <text
            x="820"
            y="112"
            text-anchor="middle"
            fill="black">

            HVAC
        </text>

        <!-- Fluxo AR -->

        <line
            x1="760"
            y1="150"
            x2="650"
            y2="150"
            stroke="{hvac_color}"
            stroke-width="6"
            stroke-dasharray="8"/>

        <!-- Sensores -->

        <circle
            cx="120"
            cy="120"
            r="25"
            fill="{pir_color}">
            <title>PIR HC-SR501 | Movimento: {"Detectado" if pir_motion else "Ausente"}</title>
        </circle>

        <text
            x="120"
            y="128"
            font-size="12"
            fill="white"
            text-anchor="middle">

            PIR
        </text>

        <circle
            cx="220"
            cy="120"
            r="25"
            fill="{dht_color}">
            <title>DHT22 | Temperatura: {temperature:.1f} °C | Umidade: {humidity:.0f}%</title>
        </circle>

        <text
            x="220"
            y="128"
            font-size="10"
            fill="white"
            text-anchor="middle">

            DHT
        </text>

        <circle
            cx="320"
            cy="120"
            r="25"
            fill="{ldr_color}">
            <title>LDR | Luminosidade: {light:.0f} lux</title>
        </circle>

        <!-- Leituras dos sensores -->
        <rect x="175" y="155" width="90" height="24" rx="5" fill="#E3F2FD"/>
        <text x="220" y="172" text-anchor="middle" font-size="13" font-weight="bold" fill="#1565C0">{temperature:.1f} °C</text>
        <rect x="175" y="182" width="90" height="22" rx="5" fill="#E1F5FE"/>
        <text x="220" y="197" text-anchor="middle" font-size="12" fill="#0277BD">{humidity:.0f}% UR</text>
        <rect x="275" y="155" width="90" height="24" rx="5" fill="#FFF8E1"/>
        <text x="320" y="172" text-anchor="middle" font-size="12" font-weight="bold" fill="#F57F17">{light:.0f} lux</text>

        <text
            x="320"
            y="128"
            font-size="10"
            fill="black"
            text-anchor="middle">

            LDR
        </text>

        <circle cx="820" cy="190" r="25" fill="{co2_color}">
            <title>CO2 estimado: {co2:.0f} ppm</title>
        </circle>
        <text x="820" y="194" font-size="9" fill="#263238" text-anchor="middle">CO2</text>
        <rect x="775" y="222" width="90" height="24" rx="5" fill="#ECEFF1"/>
        <text x="820" y="239" text-anchor="middle" font-size="12" font-weight="bold" fill="#37474F">{co2:.0f} ppm</text>
        <text x="820" y="260" text-anchor="middle" font-size="9" fill="#546E7A">estimado</text>

        <!-- Lâmpadas -->

        <circle
            cx="420"
            cy="180"
            r="25"
            fill="{lamp_color}"/>
        <text x="420" y="184" text-anchor="middle" font-size="8" font-weight="bold" fill="#5D4037">LUZ</text>

        <circle
            cx="700"
            cy="180"
            r="25"
            fill="{lamp_color}"/>
        <text x="700" y="184" text-anchor="middle" font-size="8" font-weight="bold" fill="#5D4037">LUZ</text>

        <!-- Professor -->

        <rect
            x="400"
            y="110"
            width="200"
            height="50"
            rx="10"
            fill="#E3F2FD"/>

        <text
            x="500"
            y="142"
            text-anchor="middle">

            Quadro Digital
        </text>

        <!-- Carteiras -->

        <rect x="180" y="250" width="80" height="50" fill="#A1887F"/>
        <rect x="330" y="250" width="80" height="50" fill="#A1887F"/>
        <rect x="480" y="250" width="80" height="50" fill="#A1887F"/>
        <rect x="630" y="250" width="80" height="50" fill="#A1887F"/>

        <rect x="180" y="350" width="80" height="50" fill="#A1887F"/>
        <rect x="330" y="350" width="80" height="50" fill="#A1887F"/>
        <rect x="480" y="350" width="80" height="50" fill="#A1887F"/>
        <rect x="630" y="350" width="80" height="50" fill="#A1887F"/>

        <!-- Alunos -->

        <g visibility="{people_visibility}">

            <circle cx="220" cy="225" r="15" fill="#4CAF50"/>
            <circle cx="370" cy="225" r="15" fill="#4CAF50"/>
            <circle cx="520" cy="225" r="15" fill="#4CAF50"/>
            <circle cx="670" cy="225" r="15" fill="#4CAF50"/>

            <circle cx="220" cy="325" r="15" fill="#4CAF50"/>
            <circle cx="370" cy="325" r="15" fill="#4CAF50"/>
            <circle cx="520" cy="325" r="15" fill="#4CAF50"/>
            <circle cx="670" cy="325" r="15" fill="#4CAF50"/>

        </g>

        <!-- ESP32 -->

        <rect
            x="760"
            y="420"
            width="120"
            height="60"
            rx="8"
            fill="#263238"/>

        <circle cx="865" cy="435" r="7" fill="{api_color}"/>

        <text
            x="820"
            y="455"
            text-anchor="middle"
            fill="white">

            ESP32
        </text>
        <text x="820" y="472" text-anchor="middle" fill="white" font-size="11">API: {api_status}</text>

        <!-- Status -->

        <rect
            x="80"
            y="440"
            width="250"
            height="80"
            rx="10"
            fill="{occupancy_color}"/>

        <text
            x="205"
            y="472"
            text-anchor="middle"
            fill="white"
            font-size="18"
            font-weight="bold">

            {"PREVISTA OCUPADA" if occupied else "PREVISTA VAZIA"}
        </text>
        <text x="205" y="496" text-anchor="middle" fill="white" font-size="10">PIR: {pir_status}</text>
        <text x="205" y="512" text-anchor="middle" fill="white" font-size="10">{class_status}</text>

    </svg>
    """

    st.iframe(svg, height=520)

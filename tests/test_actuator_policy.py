from src.actuator_policy import decide_actuator_command


def test_decide_actuator_eco_off_quando_livre_sem_aula_em_qualquer_temperatura():
    cmd = decide_actuator_command(
        predicted_occupancy=0,
        scheduled_class=0,
        action="ECO / DESLIGAR AC (Sala ociosa - economia de energia)",
    )
    assert cmd.relay_on is False
    assert cmd.hvac_mode == "ECO_OFF"
    assert "ECO" in cmd.reason

    mild_cmd = decide_actuator_command(
        predicted_occupancy=0,
        scheduled_class=0,
        action="STANDBY (Sala ociosa e clima ameno)",
    )
    assert mild_cmd.relay_on is False
    assert mild_cmd.hvac_mode == "ECO_OFF"


def test_decide_actuator_active_on_quando_ocupada():
    cmd = decide_actuator_command(
        predicted_occupancy=1,
        scheduled_class=1,
        action="MANTER / RESFRIAR (Sala ativa ou aula agendada)",
    )
    assert cmd.relay_on is True
    assert cmd.hvac_mode == "ACTIVE_ON"



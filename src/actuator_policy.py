from pydantic import BaseModel


class ActuatorCommand(BaseModel):
    relay_on: bool
    hvac_mode: str
    reason: str


def decide_actuator_command(
    predicted_occupancy: int,
    scheduled_class: int,
    action: str,
) -> ActuatorCommand:
    if predicted_occupancy == 0 and scheduled_class == 0:
        return ActuatorCommand(
            relay_on=False,
            hvac_mode="ECO_OFF",
            reason=action,
        )
    return ActuatorCommand(
        relay_on=True,
        hvac_mode="ACTIVE_ON",
        reason=action,
    )

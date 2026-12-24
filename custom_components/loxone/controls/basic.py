"""Simple leaf controls: one entity class per control, no subcontrols.

Factories import the entity classes lazily. The platform modules import this
package at their top, so a top-level import of them would be circular.
"""

from __future__ import annotations

from homeassistant.const import Platform

from ..helpers import get_all, get_or_create_room_controller_device
from .base import ControlDef, SetupContext

FAN_SPEED_SUFFIX = " Fan Speed"
PRESENCE_CATEGORY = "presence detection"


# Dave: fan-coil rooms expose the real fan output as an InfoOnlyAnalog named
# "<room controller name> Fan Speed" (wired up in Loxone Config).
def _fancoil_controller(control: dict, ctx: SetupContext) -> dict | None:
    """The room controller whose fan speed ``control`` reports, if any."""
    name = control.get("name", "")
    if not name.endswith(FAN_SPEED_SUFFIX):
        return None
    controllers = ctx.cached(
        "fancoil_controllers",
        lambda: {
            irc["name"]: irc
            for irc in get_all(ctx.loxconfig, "IRoomControllerV2")
            if ((irc.get("details") or {}).get("linkedFancoils") or {}).get("useFancoil")
        },
    )
    return controllers.get(name.removesuffix(FAN_SPEED_SUFFIX))


# Dave: switches in the "Presence Detection" category live on the same device as
# the room's climate entity. Rooms with more than one controller are ambiguous
# and left out.
def _presence_controller(control: dict, ctx: SetupContext) -> dict | None:
    """The room controller a presence switch belongs to, if there is exactly one."""
    if control.get("cat", "").lower() != PRESENCE_CATEGORY:
        return None

    def by_switch() -> dict[str, list[dict]]:
        # ``control`` has the room name, not its UUID, so go by the raw controls.
        by_room: dict[str | None, list[dict]] = {}
        for irc in get_all(ctx.loxconfig, "IRoomControllerV2"):
            by_room.setdefault(irc.get("room"), []).append(irc)
        return {
            switch["uuidAction"]: by_room.get(switch.get("room"), [])
            for switch in get_all(ctx.loxconfig, "Switch")
        }

    controllers = ctx.cached("room_controllers_by_switch", by_switch).get(control["uuidAction"], [])
    return controllers[0] if len(controllers) == 1 else None


def _info_only_analog(control: dict, ctx: SetupContext) -> list:
    from ..sensor import LoxoneFanSpeedSensor, LoxoneSensor

    if irc := _fancoil_controller(control, ctx):
        # Register the room controller's device first so it keeps the
        # controller's name rather than the fan sensor's.
        get_or_create_room_controller_device(ctx.loxconfig, irc)
        return [LoxoneFanSpeedSensor(**{
            **control,
            "type": "analog",
            "parent_id": irc["uuidAction"],
            "details": {**(control.get("details") or {}), "format": "%.0f%"},
        })]
    return [LoxoneSensor(**{**control, "type": "analog"})]


def _info_only_digital(control: dict, ctx: SetupContext) -> list:
    from ..binary_sensor import LoxoneDigitalSensor

    return [LoxoneDigitalSensor({**control, "type": "digital"})]


def _presence(control: dict, ctx: SetupContext) -> list:
    from ..binary_sensor import LoxoneDigitalSensor

    return [LoxoneDigitalSensor({**control, "type": "presence"})]


def _smoke(control: dict, ctx: SetupContext) -> list:
    from ..binary_sensor import LoxoneDigitalSensor

    return [LoxoneDigitalSensor({**control, "type": "smoke"})]


def _text_sensor(control: dict, ctx: SetupContext) -> list:
    from ..sensor import LoxoneTextSensor

    return [LoxoneTextSensor(**control)]


def _info_only_text(control: dict, ctx: SetupContext) -> list:
    from ..sensor import LoxoneTextSensor

    return [LoxoneTextSensor(**control)]


def _text_state(control: dict, ctx: SetupContext) -> list:
    from ..sensor import LoxoneTextStateSensor

    return [LoxoneTextStateSensor(**control)]


def _text(control: dict, ctx: SetupContext) -> list:
    from ..text import LoxoneText

    return [LoxoneText(control)]


def _switch(control: dict, ctx: SetupContext) -> list:
    from ..switch import LoxoneSwitch

    switch = LoxoneSwitch(control)
    if irc := _presence_controller(control, ctx):
        switch._attr_device_info = get_or_create_room_controller_device(ctx.loxconfig, irc)
    return [switch]


def _timed_switch(control: dict, ctx: SetupContext) -> list:
    from ..switch import LoxoneTimedSwitch

    return [LoxoneTimedSwitch(control)]


def _button(control: dict, ctx: SetupContext) -> list:
    from ..button import LoxoneButton

    return [LoxoneButton(control)]


def _number(control: dict, ctx: SetupContext) -> list:
    from ..number import LoxoneNumber

    return [LoxoneNumber(control)]


CONTROLS = (
    ControlDef(types=("InfoOnlyAnalog",), platform=Platform.SENSOR, factory=_info_only_analog),
    ControlDef(types=("InfoOnlyDigital",), platform=Platform.BINARY_SENSOR, factory=_info_only_digital),
    ControlDef(types=("PresenceDetector",), platform=Platform.BINARY_SENSOR, factory=_presence),
    ControlDef(types=("SmokeAlarm",), platform=Platform.BINARY_SENSOR, factory=_smoke),
    ControlDef(types=("TextInput",), platform=Platform.SENSOR, factory=_text_sensor),
    ControlDef(types=("InfoOnlyText",), platform=Platform.SENSOR, factory=_info_only_text),
    ControlDef(types=("TextState",), platform=Platform.SENSOR, factory=_text_state),
    ControlDef(types=("TextInput",), platform=Platform.TEXT, factory=_text),
    ControlDef(types=("Switch",), platform=Platform.SWITCH, factory=_switch),
    ControlDef(types=("TimedSwitch",), platform=Platform.SWITCH, factory=_timed_switch),
    ControlDef(types=("Pushbutton",), platform=Platform.BUTTON, factory=_button),
    ControlDef(types=("Slider", "ValueSelector"), platform=Platform.NUMBER, factory=_number),
)

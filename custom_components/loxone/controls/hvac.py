"""Room and air-conditioning controllers: IRoomController (V1), IRoomControllerV2
(with its sensor and override switch), AcControl and the climate controllers
(demand sensors).

The entity classes stay in their platform modules; the factories import them
lazily.
"""

from __future__ import annotations

from homeassistant.const import Platform

from ..const import (
    CONF_HVAC_AUTO_MODE,
    CONF_IRC_OVERRIDE_HOURS,
    CONF_IRC_SETPOINT_MODE,
    DEFAULT_IRC_OVERRIDE_HOURS,
    DEFAULT_IRC_SETPOINT_MODE,
)
from ..helpers import get_or_create_device
from .base import ControlDef, SetupContext


def _irc_v2(control: dict, ctx: SetupContext) -> list:
    from ..climate import LoxoneRoomControllerV2

    options = ctx.config_entry.options
    return [
        LoxoneRoomControllerV2(
            **{
                **control,
                "hass": ctx.hass,
                "ms_temp_unit": ctx.miniserver.temp_unit,
                CONF_HVAC_AUTO_MODE: 0,
                CONF_IRC_SETPOINT_MODE: options.get(CONF_IRC_SETPOINT_MODE, DEFAULT_IRC_SETPOINT_MODE),
                CONF_IRC_OVERRIDE_HOURS: options.get(CONF_IRC_OVERRIDE_HOURS, DEFAULT_IRC_OVERRIDE_HOURS),
            }
        )
    ]


def _irc_v2_sensors(control: dict, ctx: SetupContext) -> list:
    from ..sensor import (
        LoxoneRoomControllerOverrideSensor,
        LoxoneRoomControllerTemperatureSensor,
        LoxoneSensor,
    )

    irc = control
    states = irc.get("states", {})
    device_info = get_or_create_device(
        irc["uuidAction"], irc["name"], "RoomControllerV2", irc.get("room", "")
    )
    entities = []

    if "overrideReason" in states:
        entities.append(LoxoneRoomControllerOverrideSensor(
            name=f"{irc['name']} Override Reason",
            uuid=states["overrideReason"],
            device_info=device_info,
            parent_uuid=irc["uuidAction"],
        ))

    if "comfortTemperature" in states:
        entities.append(LoxoneRoomControllerTemperatureSensor(
            name=f"{irc['name']} Comfort Temperature",
            uuid=states["comfortTemperature"],
            device_info=device_info,
            parent_uuid=irc["uuidAction"],
            format_str=irc.get("details", {}).get("format"),
            ms_temp_unit=ctx.miniserver.temp_unit,
        ))

    if "comfortTemperatureCool" in states:
        entities.append(LoxoneRoomControllerTemperatureSensor(
            name=f"{irc['name']} Comfort Temperature Cool",
            uuid=states["comfortTemperatureCool"],
            device_info=device_info,
            parent_uuid=irc["uuidAction"],
            format_str=irc.get("details", {}).get("format"),
            ms_temp_unit=ctx.miniserver.temp_unit,
        ))

    # Dave: register humidity sensors for IRoomControllerV2
    if "humidityActual" in states:
        entities.append(LoxoneSensor(**{
            "parent_id": irc["uuidAction"],
            "uuidAction": states["humidityActual"],
            "type": "analog",
            "room": irc.get("room", ""),
            "cat": irc.get("cat", ""),
            "name": f"{irc['name']} - Humidity",
            "details": {"format": "%.1f%"},
            "async_add_devices": ctx.async_add_entities,
            "config_entry": ctx.config_entry,
        }))
    return entities


# Dave: "On" means the room's HVAC/fan coil is struggling to keep up with cooling
# demand and is requesting the shades be lowered to help - not that the shades
# are physically down, so no BinarySensorDeviceClass fits cleanly.
def _irc_v2_shading(control: dict, ctx: SetupContext) -> list:
    from ..binary_sensor import LoxoneDigitalSensor

    states = control.get("states", {})
    if "shadingOut" not in states:
        return []
    # Register the room controller's device first so it keeps the
    # controller's name rather than this sensor's.
    get_or_create_device(
        control["uuidAction"], control["name"], "RoomControllerV2", control.get("room", "")
    )
    return [LoxoneDigitalSensor({
        "parent_id": control["uuidAction"],
        "uuidAction": states["shadingOut"],
        "type": "shading",
        "room": control.get("room", ""),
        "cat": control.get("cat", ""),
        "name": f"{control['name']} - Shade Assist Requested",
    })]


def _irc_v2_override(control: dict, ctx: SetupContext) -> list:
    from ..switch import LoxoneRoomControllerOverride

    if "overrideEntries" not in control.get("states", {}):
        return []
    return [LoxoneRoomControllerOverride(**{**control, "type": "RoomControllerOverride"})]


def _irc_v1(control: dict, ctx: SetupContext) -> list:
    from ..climate import LoxoneRoomController

    return [LoxoneRoomController(**{**control, "hass": ctx.hass, "ms_temp_unit": ctx.miniserver.temp_unit, CONF_HVAC_AUTO_MODE: 0})]


def _ac_control(control: dict, ctx: SetupContext) -> list:
    from ..climate import LoxoneAcControl

    return [LoxoneAcControl(**{**control, "hass": ctx.hass, "ms_temp_unit": ctx.miniserver.temp_unit})]


def _climate_controller(control: dict, ctx: SetupContext) -> list:
    from ..sensor import LoxoneClimateController

    return [LoxoneClimateController(**{**control, "type": "climate_controller", "hass": ctx.hass})]


CONTROLS = (
    ControlDef(types=("IRoomControllerV2",), platform=Platform.CLIMATE, factory=_irc_v2),
    ControlDef(types=("IRoomControllerV2",), platform=Platform.SENSOR, factory=_irc_v2_sensors),
    ControlDef(types=("IRoomControllerV2",), platform=Platform.BINARY_SENSOR, factory=_irc_v2_shading),
    ControlDef(types=("IRoomControllerV2",), platform=Platform.SWITCH, factory=_irc_v2_override),
    ControlDef(types=("IRoomController",), platform=Platform.CLIMATE, factory=_irc_v1),
    ControlDef(types=("AcControl",), platform=Platform.CLIMATE, factory=_ac_control),
    ControlDef(
        types=("ClimateController", "ClimateControllerUS"),
        platform=Platform.SENSOR,
        factory=_climate_controller,
    ),
)

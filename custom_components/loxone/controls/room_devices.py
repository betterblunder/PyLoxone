"""Show the entities of a room on one device.

Every entity whose device is a control of the structure file is shown on the
device of its room instead of its own: the room controller's device if the room
has an IRoomControllerV2, otherwise a plain device for the room.

Left alone are rooms with more than one room controller (ambiguous), Loxone's
default room ("Not Assigned", which holds everything without a room), entities
named after their device ("Open" of a window monitor says nothing without it), and
devices that are not controls of the structure file (Miniserver, Intercom
Gen 2 hardware, window contacts without a control of their own).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from homeassistant.helpers.entity import DeviceInfo

from ..const import DOMAIN
from ..helpers import get_all, get_or_create_device, get_or_create_room_controller_device
from .base import SetupContext

ROOM_MODEL = "Room"


def _room_device(ctx: SetupContext, room_uuid: str, controllers: list[dict]) -> DeviceInfo | None:
    """The device that stands for a room, or None if the room has none."""
    if controllers:
        if len(controllers) > 1:
            return None
        return get_or_create_room_controller_device(ctx.loxconfig, controllers[0])
    room = (ctx.loxconfig.get("rooms") or {}).get(room_uuid)
    if not room or room.get("default") or not room.get("name"):
        return None
    return get_or_create_device(room_uuid, room["name"], ROOM_MODEL, room["name"])


def _devices_by_control(ctx: SetupContext) -> dict[str, DeviceInfo]:
    """Map the UUID of each control to the device of its room."""
    controllers: dict[str, list[dict]] = {}
    for irc in get_all(ctx.loxconfig, "IRoomControllerV2"):
        if room := irc.get("room"):
            controllers.setdefault(room, []).append(irc)

    devices: dict[str, DeviceInfo] = {}
    for control in (ctx.loxconfig.get("controls") or {}).values():
        if not isinstance(control, dict) or control.get("type") == "IRoomControllerV2":
            continue
        room, uuid = control.get("room"), control.get("uuidAction")
        if room and uuid and (device := _room_device(ctx, room, controllers.get(room, []))):
            devices[uuid] = device
    return devices


def group_by_room(entities: Iterable[Any], ctx: SetupContext) -> None:
    """Move ``entities`` to the device of their room."""
    devices = ctx.cached("room_device_by_control", lambda: _devices_by_control(ctx))
    for entity in entities:
        if getattr(entity, "has_entity_name", False):
            continue
        info = getattr(entity, "_attr_device_info", None) or {}
        for domain, uuid in info.get("identifiers", ()):
            if domain == DOMAIN and uuid in devices:
                entity._attr_device_info = devices[uuid]
                break

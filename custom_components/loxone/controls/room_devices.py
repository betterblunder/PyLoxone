"""Group the entities of a room under its room controller's device.

Every entity whose device is a control in the same room as an
IRoomControllerV2 is shown on the room controller's device instead of its own.
Rooms with more than one room controller are ambiguous and left alone, and so
are devices that are not controls of the structure file (Miniserver, Intercom
Gen 2 hardware, window contacts without a control of their own).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from ..const import DOMAIN
from ..helpers import get_all, get_or_create_room_controller_device
from .base import SetupContext


def _controllers_by_control(ctx: SetupContext) -> dict[str, dict]:
    """Map the UUID of each control to the only room controller in its room."""
    by_room: dict[str, list[dict]] = {}
    for irc in get_all(ctx.loxconfig, "IRoomControllerV2"):
        if room := irc.get("room"):
            by_room.setdefault(room, []).append(irc)
    return {
        control["uuidAction"]: by_room[control["room"]][0]
        for control in (ctx.loxconfig.get("controls") or {}).values()
        if isinstance(control, dict)
        and "uuidAction" in control
        and control.get("type") != "IRoomControllerV2"
        and len(by_room.get(control.get("room"), ())) == 1
    }


def group_by_room_controller(entities: Iterable[Any], ctx: SetupContext) -> None:
    """Move ``entities`` to the device of the room controller in their room."""
    controllers = ctx.cached("room_controller_by_control", lambda: _controllers_by_control(ctx))
    for entity in entities:
        info = getattr(entity, "_attr_device_info", None) or {}
        for domain, uuid in info.get("identifiers", ()):
            if domain == DOMAIN and uuid in controllers:
                entity._attr_device_info = get_or_create_room_controller_device(
                    ctx.loxconfig, controllers[uuid]
                )
                break

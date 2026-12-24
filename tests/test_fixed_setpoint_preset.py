"""The informational "Fixed Setpoint" preset of the room controller V2."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from custom_components.loxone.climate import (PRESET_FIXED_SETPOINT,
                                              ActiveMode, ActiveState,
                                              LoxoneRoomControllerV2,
                                              OperatingMode)


def _controller(raw_mode, sent=None, modes=()):
    rc = LoxoneRoomControllerV2.__new__(LoxoneRoomControllerV2)
    rc.hass = SimpleNamespace(
        bus=SimpleNamespace(fire=lambda domain, data: sent.append(data["value"]))
    )
    rc.uuidAction = "rc-uuid"
    rc.operating_mode = OperatingMode.AUTO_HEAT_COOL
    rc.active_state = ActiveState.from_raw(raw_mode)
    rc._modeList = [{"id": 1, "name": "Comfort"}, *modes]
    rc._states = {}
    rc._state_attr_values = {}
    rc.schedule_update_ha_state = lambda: None
    return rc


# 56432 = 22.0 °C, code sent by set_fixed_setpoint with an end time.
@pytest.mark.parametrize("raw_mode", [3, 14, 112, 56432])
def test_fixed_modes_are_named_and_listed(raw_mode):
    rc = _controller(raw_mode)
    assert rc.preset_mode == PRESET_FIXED_SETPOINT
    assert rc.preset_modes == ["Comfort", PRESET_FIXED_SETPOINT]


def test_not_listed_in_other_modes():
    rc = _controller(ActiveMode.COMFORT.value)
    assert rc.preset_mode == "Comfort"
    assert rc.preset_modes == ["Comfort"]


def test_selecting_it_sends_nothing():
    sent: list = []
    _controller(3, sent).set_preset_mode(PRESET_FIXED_SETPOINT)
    assert sent == []


def test_miniserver_name_for_mode_3_wins():
    rc = _controller(3, modes=[{"id": 3, "name": "Manual"}])
    assert rc.preset_mode == "Manual"
    assert rc.preset_modes == ["Comfort", "Manual"]

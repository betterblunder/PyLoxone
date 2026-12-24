"""Entities attached to a room controller V2: shade assist, fan speed, same room."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from homeassistant.const import Platform

from custom_components.loxone import helpers
from custom_components.loxone.binary_sensor import LoxoneDigitalSensor
from custom_components.loxone.const import DOMAIN
from custom_components.loxone.controls import SetupContext, build_control_entities
from custom_components.loxone.sensor import LoxoneFanSpeedSensor, LoxoneSensor


@pytest.fixture(autouse=True)
def _empty_device_registry(monkeypatch):
    monkeypatch.setattr(helpers, "device_registry", {})


def _irc(uuid, name, room, fancoil=True, **states):
    return {
        "uuidAction": uuid, "name": name, "type": "IRoomControllerV2",
        "room": room, "cat": "c-hvac", "states": states,
        "details": {"timerModes": [], "linkedFancoils": {"useFancoil": fancoil}},
    }


def _control(uuid, name, type_, room="r1", cat="c-hvac", **extra):
    return {"uuidAction": uuid, "name": name, "type": type_, "room": room, "cat": cat, **{"states": {}, **extra}}


def _build(platform, *controls):
    config = {
        "rooms": {"r1": {"name": "Den"}, "r2": {"name": "Attic"}},
        "cats": {"c-hvac": {"name": "HVAC"}},
        "controls": {c["uuidAction"]: c for c in controls},
    }
    miniserver = SimpleNamespace(temp_unit=1)
    return build_control_entities(platform, SetupContext(None, None, miniserver, config, None))


def _is_room_controller_device(entity, uuid, name):
    info = entity.device_info
    return (info["identifiers"], info["name"], info["model"]) == ({(DOMAIN, uuid)}, name, "RoomControllerV2")


async def test_shade_assist_sensor():
    (sensor,) = _build(Platform.BINARY_SENSOR, _irc("irc", "Den Climate", "r1", shadingOut="shade"))
    sensor.async_schedule_update_ha_state = lambda *args: None
    assert type(sensor) is LoxoneDigitalSensor
    assert sensor.unique_id == "shade"
    assert sensor.name == "Den Climate - Shade Assist Requested"
    # Set up before the climate entity, it must not name the shared device.
    assert _is_room_controller_device(sensor, "irc", "Den Climate")

    await sensor.event_handler(SimpleNamespace(data={"shade": 1.0}))
    assert sensor.is_on
    await sensor.event_handler(SimpleNamespace(data={"shade": 0.0}))
    assert not sensor.is_on


def test_no_shade_assist_sensor_without_the_state():
    assert _build(Platform.BINARY_SENSOR, _irc("irc", "Den Climate", "r1")) == []


async def test_fan_speed_is_a_percentage_on_the_room_controller():
    fan = _control("fan", "Den Climate Fan Speed", "InfoOnlyAnalog", details={"format": "%.1f"})
    (sensor,) = _build(Platform.SENSOR, _irc("irc", "Den Climate", "r1"), fan)
    sensor.async_schedule_update_ha_state = lambda *args: None
    assert type(sensor) is LoxoneFanSpeedSensor
    assert sensor.unique_id == "fan"
    assert sensor.native_unit_of_measurement == "%"
    assert _is_room_controller_device(sensor, "irc", "Den Climate")

    await sensor.event_handler(SimpleNamespace(data={"fan": 4.6}))
    assert sensor.native_value == 46


@pytest.mark.parametrize(
    ("name", "fancoil"), [("Den Climate Fan Speed", False), ("Other Fan Speed", True), ("Den Climate", True)]
)
def test_other_analog_sensors_are_unchanged(name, fancoil):
    fan = _control("fan", name, "InfoOnlyAnalog", details={"format": "%.1f"})
    (sensor,) = _build(Platform.SENSOR, _irc("irc", "Den Climate", "r1", fancoil=fancoil), fan)
    assert type(sensor) is LoxoneSensor


@pytest.mark.parametrize(
    ("platform", "type_"),
    [
        (Platform.SWITCH, "Switch"),
        (Platform.SENSOR, "InfoOnlyAnalog"),
        (Platform.BINARY_SENSOR, "InfoOnlyDigital"),
        (Platform.BUTTON, "Pushbutton"),
        (Platform.NUMBER, "Slider"),
    ],
)
def test_controls_in_the_room_are_on_the_room_controller(platform, type_):
    control = _control(
        "ctl", "Den Thing", type_, states={"active": "ctl-active"},
        details={"format": "%.1f", "min": 0, "max": 10, "step": 1},
    )
    (entity,) = _build(platform, _irc("irc", "Den Climate", "r1"), control)
    assert entity.unique_id == "ctl"
    assert _is_room_controller_device(entity, "irc", "Den Climate")


@pytest.mark.parametrize(
    ("room", "controller_rooms"),
    [("r1", ["r1", "r1"]), ("r1", ["r2"]), ("", ["", "r2"])],
    ids=["two controllers", "other room", "no room"],
)
def test_other_controls_keep_their_own_device(room, controller_rooms):
    ircs = [_irc(f"irc{i}", f"Climate {i}", r) for i, r in enumerate(controller_rooms)]
    (entity,) = _build(Platform.SWITCH, *ircs, _control("ctl", "Den Thing", "Switch", room=room))
    assert entity.device_info["identifiers"] == {(DOMAIN, "ctl")}

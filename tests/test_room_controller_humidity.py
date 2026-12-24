"""The humidity sensor of the room controller V2 (state humidityActual)."""

from __future__ import annotations

from types import SimpleNamespace

from homeassistant.components.sensor import SensorDeviceClass

from custom_components.loxone.controls.hvac import _irc_v2_sensors


def _sensors(states):
    control = {
        "uuidAction": "irc-uuid",
        "name": "Bedroom",
        "type": "IRoomControllerV2",
        "room": "Bedroom",
        "cat": "Climate",
        "details": {"format": "%.1f°"},
        "states": states,
    }
    ctx = SimpleNamespace(
        hass=None,
        miniserver=SimpleNamespace(temp_unit=1),
        async_add_entities=None,
        config_entry=None,
    )
    return _irc_v2_sensors(control, ctx)


async def test_humidity_sensor_keeps_its_id_and_name():
    (sensor,) = _sensors({"humidityActual": "humidity-uuid"})
    sensor.async_schedule_update_ha_state = lambda: None

    # The state UUID is the unique ID: changing it orphans existing entities.
    assert sensor.unique_id == "humidity-uuid"
    assert sensor.name == "Bedroom - Humidity"
    assert sensor.device_class == SensorDeviceClass.HUMIDITY
    assert sensor.native_unit_of_measurement == "%"

    await sensor.event_handler(SimpleNamespace(data={"humidity-uuid": 47.5}))
    assert sensor.native_value == 47.5


def test_no_humidity_sensor_without_the_state():
    assert _sensors({}) == []

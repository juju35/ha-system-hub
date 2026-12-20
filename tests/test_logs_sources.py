"""Debug sessions on an ESPHome device's logs and an MQTT topic; retained messages previewed, then cleared."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.system_hub.logs import debug, sources


def test_valid_topic():
    assert sources.valid_topic("zigbee2mqtt/#")
    assert sources.valid_topic("home/+/state")
    for bad in ("", "a/#/b", "a/b#", "a/+b", "a\x00"):
        assert not sources.valid_topic(bad), bad


async def test_esphome_session(hass: HomeAssistant):
    entry = MockConfigEntry(
        domain="esphome", title="garage-sensor", data={"host": "garage.local", "password": "s3cr3tpw"}
    )
    entry.add_to_hass(hass)
    subscribed = {"levels": []}

    def subscribe_logs(callback, log_level):
        subscribed["callback"], subscribed["level"] = callback, log_level
        subscribed["levels"].append(log_level)
        if len(subscribed["levels"]) == 1:
            # The first connection's subscription: gone with it, it refuses to cancel
            def stale():
                raise ConnectionError

            return stale
        return lambda: subscribed.setdefault("cancelled", True)

    data = SimpleNamespace(client=SimpleNamespace(subscribe_logs=subscribe_logs), available=True)
    entry.runtime_data = data
    fake = SimpleNamespace(LogLevel=SimpleNamespace(LOG_LEVEL_DEBUG="debug", LOG_LEVEL_NONE="none"))
    patcher = patch.dict(sys.modules, {"aioesphomeapi": fake})
    patcher.start()
    state = await sources.async_start(hass, "esphome", entry.entry_id, 5)
    assert state["running"][0]["kind"] == "esphome"
    assert state["running"][0]["label"] == "garage-sensor"
    assert subscribed["level"] == "debug"
    subscribed["callback"](
        SimpleNamespace(message=b"[D][sensor:094]: 'temp': 21.5\n[W][wifi]: weak signal from garage.local")
    )
    report = debug.async_report(hass, f"esphome:{entry.entry_id}")
    assert "'temp': 21.5" in report["text"]
    assert "garage.local" not in report["text"]
    assert report["filename"].startswith("system-hub-debug-garage-sensor-")
    # A reboot drops the subscription: asked for again once the device is back, and said
    session = debug.sessions(hass).running[f"esphome:{entry.entry_id}"]
    data.available = False
    async_fire_time_changed(hass, dt_util.utcnow() + sources.ESPHOME_CHECK)
    data.available = True
    async_fire_time_changed(hass, dt_util.utcnow() + 2 * sources.ESPHOME_CHECK)
    await hass.async_block_till_done()
    assert any("device reconnected" in line for line in session.lines)
    assert subscribed["levels"] == ["debug", "debug"]
    debug.async_stop(hass, f"esphome:{entry.entry_id}")
    patcher.stop()
    assert subscribed["cancelled"]
    # The connection's level put back: none, as the integration does not subscribe to the logs
    assert subscribed["levels"][-1] == "none"
    with pytest.raises(debug.DebugError, match="not_found"):
        await sources.async_start(hass, "esphome", "nope", 5)


async def test_esphome_not_connected(hass: HomeAssistant):
    entry = MockConfigEntry(domain="esphome", title="off")
    entry.add_to_hass(hass)
    fake = SimpleNamespace(LogLevel=SimpleNamespace(LOG_LEVEL_DEBUG=1))
    with (
        patch.dict(sys.modules, {"aioesphomeapi": fake}),
        pytest.raises(debug.DebugError, match="not_connected"),
    ):
        await sources.async_start(hass, "esphome", entry.entry_id, 5)
    assert not debug.sessions(hass).running


# MQTT's own periodic timer outlives the test with the mocked broker
@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_mqtt_session_and_retained(hass: HomeAssistant, mqtt_mock):
    from pytest_homeassistant_custom_component.common import async_fire_mqtt_message

    state = await sources.async_start(hass, "mqtt", "zigbee2mqtt/#", 5)
    assert state["running"][0]["label"] == "zigbee2mqtt/#"
    async_fire_mqtt_message(hass, "zigbee2mqtt/plug", '{"state":"ON"}')
    await hass.async_block_till_done()
    report = debug.async_report(hass, "mqtt:zigbee2mqtt/#")
    assert 'zigbee2mqtt/plug {"state":"ON"}' in report["text"]
    debug.async_stop(hass, "mqtt:zigbee2mqtt/#")
    with pytest.raises(debug.DebugError, match="bad_topic"):
        await sources.async_start(hass, "mqtt", "a/#/b", 5)

    async def fire():
        async_fire_mqtt_message(hass, "zigbee2mqtt/old_plug", "{}", retain=True)
        async_fire_mqtt_message(hass, "zigbee2mqtt/live", "1", retain=False)

    with patch.object(sources, "RETAINED_SECONDS", 0.05):
        task = hass.async_create_task(sources.async_retained(hass, "zigbee2mqtt/#"))
        await fire()
        preview = await task
    assert [m["topic"] for m in preview["messages"]] == ["zigbee2mqtt/old_plug"]
    mqtt_mock.async_publish.reset_mock()
    cleared = await sources.async_clear_retained(hass, "zigbee2mqtt/#", ["zigbee2mqtt/old_plug", "zigbee2mqtt/other"])
    assert cleared == {"cleared": ["zigbee2mqtt/old_plug"], "failed": []}
    mqtt_mock.async_publish.assert_called_once()
    # Topic, empty payload, QoS 0, retained (later versions add keywords)
    assert mqtt_mock.async_publish.call_args.args[:4] == ("zigbee2mqtt/old_plug", "", 0, True)
    with pytest.raises(debug.DebugError, match="preview_first"):
        await sources.async_clear_retained(hass, "other/#", ["x"])
    # A topic the broker refuses is said, without stopping the others
    hass.data[sources.DATA_RETAINED]["topics"] = {"a/1", "a/2"}
    hass.data[sources.DATA_RETAINED]["filter"] = "a/#"

    async def refuse_first(topic, *_args, **_kwargs):
        if topic == "a/1":
            raise HomeAssistantError("refused")

    mqtt_mock.async_publish.side_effect = refuse_first
    assert await sources.async_clear_retained(hass, "a/#", ["a/1", "a/2"]) == {"cleared": ["a/2"], "failed": ["a/1"]}
    mqtt_mock.async_publish.side_effect = None
    hass.data[sources.DATA_RETAINED]["filter"] = "zigbee2mqtt/#"
    # A preview too old: asked for again
    hass.data[sources.DATA_RETAINED]["at"] -= sources.RETAINED_VALID * 2
    with pytest.raises(debug.DebugError, match="preview_first"):
        await sources.async_clear_retained(hass, "zigbee2mqtt/#", ["zigbee2mqtt/old_plug"])

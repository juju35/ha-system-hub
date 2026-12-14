"""One state_changed listener shared by the modules, filtered by domain."""

from __future__ import annotations

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import HomeAssistant, callback

from custom_components.system_hub import state_listener


async def test_shared_listener(hass: HomeAssistant) -> None:
    def listeners() -> int:
        return hass.bus.async_listeners().get(EVENT_STATE_CHANGED, 0)

    before = listeners()
    seen: list[tuple[str, str]] = []

    @callback
    def batteries(event) -> None:
        seen.append(("batteries", event.data["entity_id"]))

    @callback
    def updates(event) -> None:
        seen.append(("updates", event.data["entity_id"]))

    unsub_b = state_listener.async_subscribe(hass, ("sensor", "binary_sensor"), batteries)
    unsub_u = state_listener.async_subscribe(hass, ("update", "sensor"), updates)
    # One listener on the bus, whatever the number of subscribers
    assert listeners() == before + 1
    for entity_id in ("sensor.battery", "binary_sensor.low", "update.core", "light.hall"):
        hass.states.async_set(entity_id, "on")
    await hass.async_block_till_done()
    assert seen == [
        ("batteries", "sensor.battery"),
        ("updates", "sensor.battery"),
        ("batteries", "binary_sensor.low"),
        ("updates", "update.core"),
    ]
    unsub_b()
    seen.clear()
    hass.states.async_set("binary_sensor.low", "off")
    hass.states.async_set("sensor.battery", "off")
    await hass.async_block_till_done()
    assert seen == [("updates", "sensor.battery")]
    unsub_u()
    # The last one gone, the listener goes too
    assert listeners() == before
    assert hass.data[state_listener.DATA_KEY]._unsub is None

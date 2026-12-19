"""Devices on a plug switched off on purpose: not reloaded, not silent, not unavailable linked entities (#262)."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.system_hub.const import DOMAIN
from custom_components.system_hub.powered import plug_status, powered_off, powered_settings
from custom_components.system_hub.silent import silent_state

from .conftest import add_integration

TV_PLUG = {"switch": "switch.tv_plug", "devices": ["tv"], "when_unavailable": True, "grace": 5}


def _device(hass: HomeAssistant, entry: MockConfigEntry, name: str) -> str:
    """A device of the entry holding all of its entities."""
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(entry.domain, name)}, name=name
    )
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        registry.async_update_entity(entity.entity_id, device_id=device.id)
    return device.id


def _radio(hass: HomeAssistant, name: str, value: str) -> tuple[str, str]:
    """A ZHA device (its entry not loaded) with one entity: its device id and entity id."""
    owner = MockConfigEntry(domain="zha")
    owner.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("zha", name)}, name=name
    )
    entity = er.async_get(hass).async_get_or_create("light", "zha", name, device_id=device.id, suggested_object_id=name)
    hass.states.async_set(entity.entity_id, value)
    return device.id, entity.entity_id


def test_settings_from_power_cycles_and_checked() -> None:
    # No list saved yet: the Sentinel's power cycles, one plug per switch
    options = {
        "watchdog": {
            "power_cycles": [
                {"device_id": "pc", "switch": "switch.office"},
                {"device_id": "agent", "switch": "switch.office"},
                {"device_id": "tv", "switch": "switch.tv"},
            ]
        }
    }
    assert powered_settings(options) == [
        {"switch": "switch.office", "devices": ["pc", "agent"], "when_unavailable": True, "grace": 5},
        {"switch": "switch.tv", "devices": ["tv"], "when_unavailable": True, "grace": 5},
    ]
    # A list saved, even empty, replaces them
    assert powered_settings({**options, "powered": []}) == []
    # Not a plug, no device, a device on a second plug, a grace out of range: dropped or bounded
    assert powered_settings(
        {
            "powered": [
                {"switch": "sensor.power", "devices": ["x"]},
                {"switch": "switch.empty", "devices": []},
                {"switch": "switch.a", "devices": ["d1", "d1"], "grace": 999, "when_unavailable": False},
                {"switch": "switch.b", "devices": ["d1"]},
                "garbage",
            ]
        }
    ) == [{"switch": "switch.a", "devices": ["d1"], "when_unavailable": False, "grace": 120}]


async def test_plug_status(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    plug = powered_settings({"powered": [TV_PLUG]})[0]
    assert plug_status(hass, plug)[0] == "unavailable"
    hass.states.async_set("switch.tv_plug", "off")
    assert plug_status(hass, plug)[0] == "off"
    assert powered_off(hass, [plug])["tv"]["status"] == "off"
    hass.states.async_set("switch.tv_plug", "on")
    # Just switched on: its devices get the grace period to come back
    assert plug_status(hass, plug)[0] == "starting"
    assert "tv" in powered_off(hass, [plug])
    freezer.tick(timedelta(minutes=6))
    assert plug_status(hass, plug)[0] == "on"
    assert powered_off(hass, [plug]) == {}
    # Unavailable counts as off only with when_unavailable
    hass.states.async_set("switch.tv_plug", STATE_UNAVAILABLE)
    assert "tv" in powered_off(hass, [plug])
    assert powered_off(hass, [{**plug, "when_unavailable": False}]) == {}


async def test_sentinel_leaves_powered_off_devices_alone(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    tv = add_integration(hass, "bravia", [STATE_UNAVAILABLE, STATE_UNAVAILABLE])
    tv_device = _device(hass, tv, "Living room TV")
    add_integration(hass, "dead", [STATE_UNAVAILABLE])
    hass.states.async_set("switch.tv_plug", "off")
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DOMAIN,
        options={
            "modules": ["watchdog"],
            "watchdog": {"scan_interval": 5, "grace_period": 15, "max_reloads": 3, "ignored": [], "notify": []},
            "powered": [{**TV_PLUG, "devices": [tv_device]}],
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    watchdog = entry.runtime_data.watchdog
    freezer.tick(timedelta(minutes=20))
    with patch.object(hass.config_entries, "async_reload", AsyncMock(return_value=True)) as reload:
        await hass.services.async_call(DOMAIN, "watchdog_check", {}, blocking=True)
        await hass.async_block_till_done()
        # The TV's integration: powered off on purpose, listed apart and never reloaded
        assert [u.domain for u in watchdog.unavailable] == ["dead"]
        assert [(u["domain"], u["plugs"]) for u in watchdog.unpowered] == [("bravia", ["tv plug"])]
        assert tv.entry_id not in [c.args[0] for c in reload.await_args_list]
        # The plug back on, past its grace period: followed again
        hass.states.async_set("switch.tv_plug", "on")
        freezer.tick(timedelta(minutes=6))
        await hass.services.async_call(DOMAIN, "watchdog_check", {}, blocking=True)
        await hass.async_block_till_done()
        assert sorted(u.domain for u in watchdog.unavailable) == ["bravia", "dead"]
        assert watchdog.unpowered == []


async def test_silent_devices_powered_off_listed_apart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    lamp_device, _lamp = _radio(hass, "Floor lamp", STATE_UNAVAILABLE)
    plug = powered_settings({"powered": [{**TV_PLUG, "switch": "switch.strip", "devices": [lamp_device]}]})
    hass.states.async_set("switch.strip", "off")
    freezer.tick(timedelta(days=2))
    state = silent_state(hass, None, powered_off(hass, plug))
    [row] = state["devices"]
    assert (row["name"], row["silent"], row["powered_off"]["switch"]) == ("Floor lamp", False, "switch.strip")
    assert state["powered_off"] == 1
    # Its plug on again: silent as before
    hass.states.async_set("switch.strip", "on")
    freezer.tick(timedelta(minutes=10))
    [row] = silent_state(hass, None, powered_off(hass, plug))["devices"]
    assert row["silent"] and "powered_off" not in row


async def test_automations_leave_powered_off_entities_out(hass: HomeAssistant) -> None:
    lamp_device, lamp_entity = _radio(hass, "floor_lamp", "on")
    hass.states.async_set("switch.strip", "on", timestamp=(dt_util.utcnow() - timedelta(hours=1)).timestamp())
    assert await async_setup_component(hass, "frontend", {})
    automation = {
        "id": "lamp",
        "alias": "lamp",
        "triggers": [{"trigger": "event", "event_type": "go"}],
        "actions": [{"action": "homeassistant.turn_on", "target": {"entity_id": lamp_entity}}],
    }
    assert await async_setup_component(hass, "automation", {"automation": [automation]})
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={
            "modules": ["automations"],
            "automations": {"unavailable_threshold_minutes": 5},
            "powered": [{"switch": "switch.strip", "devices": [lamp_device], "grace": 5}],
        },
        minor_version=3,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    linked = entry.runtime_data.automations.linked
    # Switched off on purpose: its lamp goes unavailable, never listed
    hass.states.async_set("switch.strip", "off")
    hass.states.async_set(lamp_entity, STATE_UNAVAILABLE)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=30))
    await hass.async_block_till_done()
    assert lamp_entity not in linked
    # On again and the lamp still unavailable: listed once the grace and the minutes are over
    hass.states.async_set("switch.strip", "on")
    await hass.async_block_till_done()
    with patch("homeassistant.util.dt.utcnow", return_value=dt_util.utcnow() + timedelta(minutes=6)):
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=6))
        await hass.async_block_till_done()
    assert lamp_entity not in linked
    with patch("homeassistant.util.dt.utcnow", return_value=dt_util.utcnow() + timedelta(minutes=12)):
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=12))
        await hass.async_block_till_done()
    assert lamp_entity in linked


async def test_save_plugs(hass: HomeAssistant, hass_ws_client) -> None:
    tv = add_integration(hass, "bravia", ["on"])
    tv_device = _device(hass, tv, "Living room TV")
    plug_entry = MockConfigEntry(domain="shelly")
    plug_entry.add_to_hass(hass)
    plug_device = dr.async_get(hass).async_get_or_create(
        config_entry_id=plug_entry.entry_id, identifiers={("shelly", "p")}
    )
    er.async_get(hass).async_get_or_create(
        "switch", "shelly", "p", suggested_object_id="tv_plug", device_id=plug_device.id
    )
    hass.states.async_set("switch.tv_plug", "off")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, options={"modules": []})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)

    async def save(plugs):
        await client.send_json_auto_id({"type": "system_hub/powered_save", "plugs": plugs})
        return await client.receive_json()

    assert (await save([{"switch": "sensor.x", "devices": [tv_device]}]))["error"]["code"] == "invalid_plug"
    assert (await save([{"switch": "switch.tv_plug", "devices": []}]))["error"]["code"] == "no_devices"
    assert (await save([{"switch": "switch.tv_plug", "devices": [plug_device.id]}]))["error"][
        "code"
    ] == "plug_on_device"
    twice = [{"switch": "switch.tv_plug", "devices": [tv_device]}, {"switch": "switch.tv_plug", "devices": [tv_device]}]
    assert (await save(twice))["error"]["code"] == "device_twice"
    result = (await save([{"switch": "switch.tv_plug", "devices": [tv_device], "grace": 3}]))["result"]
    [plug] = result["plugs"]
    assert (plug["status"], plug["powered_off"], plug["grace"], plug["devices"][0]["name"]) == (
        "off",
        True,
        3,
        "Living room TV",
    )
    assert result["off"] == 1
    await hass.async_block_till_done()
    assert entry.options["powered"] == [
        {"switch": "switch.tv_plug", "devices": [tv_device], "when_unavailable": True, "grace": 3}
    ]
    # The panel's state carries them
    await client.send_json_auto_id({"type": "system_hub/state"})
    state = (await client.receive_json())["result"]
    assert state["powered"]["off"] == 1

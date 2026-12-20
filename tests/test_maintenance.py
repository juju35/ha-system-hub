"""Maintenance mode: the automations it pauses, by label, area or one by one, and only those turned on again."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.system_hub import maintenance as maintenance_module


def _automations(hass: HomeAssistant) -> dict[str, list[ServiceCall]]:
    """Fake automation services that switch the state, and the calls they got."""
    calls: dict[str, list[ServiceCall]] = {"turn_off": [], "turn_on": []}

    def handler(service: str):
        async def run(call: ServiceCall) -> None:
            calls[service].append(call)
            for entity_id in call.data["entity_id"]:
                hass.states.async_set(entity_id, "off" if service == "turn_off" else "on")

        return run

    for service in calls:
        hass.services.async_register("automation", service, handler(service))
    return calls


def _house(hass: HomeAssistant) -> None:
    label = lr.async_get(hass).async_create("Zigbee")
    garage = ar.async_get(hass).async_create("Garage")
    entities = er.async_get(hass)
    for uid, labels, area in (("a", {label.label_id}, None), ("b", set(), garage.id), ("c", set(), None)):
        entry = entities.async_get_or_create("automation", "automation", uid, suggested_object_id=uid)
        entities.async_update_entity(entry.entity_id, labels=labels, area_id=area)
        hass.states.async_set(entry.entity_id, "on")
    # Already off: never touched
    entry = entities.async_get_or_create("automation", "automation", "d", suggested_object_id="d")
    entities.async_update_entity(entry.entity_id, labels={label.label_id})
    hass.states.async_set(entry.entity_id, "off")


async def test_pause_and_restore_only_what_it_changed(hass: HomeAssistant) -> None:
    _house(hass)
    calls = _automations(hass)
    maintenance = await maintenance_module.async_setup(hass)
    await maintenance.async_start(30, "Zigbee migration", {"labels": ["zigbee"], "areas": ["garage"], "entity_ids": []})
    assert maintenance.paused == ["automation.a", "automation.b"]
    assert calls["turn_off"][0].data == {"entity_id": ["automation.a", "automation.b"], "stop_actions": False}
    assert maintenance.state()["paused"] == ["automation.a", "automation.b"]
    # Someone turns b back on during the maintenance: left on, and a is the only one turned on at the end
    hass.states.async_set("automation.b", "on")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=31))
    await hass.async_block_till_done()
    assert not maintenance.is_on
    assert calls["turn_on"][0].data["entity_id"] == ["automation.a"]
    assert hass.states.get("automation.d").state == "off"
    assert maintenance.paused == []


async def test_paused_kept_across_a_restart(hass: HomeAssistant, hass_storage) -> None:
    _house(hass)
    calls = _automations(hass)
    hass.states.async_set("automation.a", "off")
    # Saved by a maintenance that ended while Home Assistant was stopped
    await Store(hass, maintenance_module.STORAGE_VERSION, maintenance_module.STORAGE_KEY).async_save(
        {
            "started": (dt_util.utcnow() - timedelta(hours=2)).isoformat(),
            "until": (dt_util.utcnow() - timedelta(hours=1)).isoformat(),
            "reason": "",
            "paused": ["automation.a", "not.an_automation"],
        }
    )
    maintenance = maintenance_module.Maintenance(hass)
    await maintenance.async_load()
    await hass.async_block_till_done()
    assert calls["turn_on"][0].data["entity_id"] == ["automation.a"]
    assert maintenance.paused == []


async def test_pause_that_fails_halfway_keeps_what_it_turned_off(hass: HomeAssistant) -> None:
    _house(hass)

    async def turn_off(call: ServiceCall) -> None:
        hass.states.async_set("automation.a", "off")
        raise RuntimeError("b refused")

    hass.services.async_register("automation", "turn_off", turn_off)
    hass.services.async_register("automation", "turn_on", lambda call: None)
    maintenance = await maintenance_module.async_setup(hass)
    await maintenance.async_start(30, "", {"labels": ["zigbee"], "areas": ["garage"]})
    # The maintenance starts all the same, and a (the one turned off) comes back at its end
    assert maintenance.is_on
    assert maintenance.paused == ["automation.a"]
    await maintenance.async_stop()

"""Read-only House dependency graph."""

import json
from unittest.mock import patch

from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import dependencies


async def test_dependency_links(hass):
    area = ar.async_get(hass).async_create("Kitchen")
    entry = MockConfigEntry(domain="demo", title="Meter")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("demo", "meter")})
    dr.async_get(hass).async_update_device(device.id, area_id=area.id)
    sensor = er.async_get(hass).async_get_or_create(
        "sensor", "demo", "watts", device_id=device.id, config_entry=entry, suggested_object_id="watts"
    )
    helper = MockConfigEntry(domain="threshold", options={"entity_id": sensor.entity_id})
    helper.add_to_hass(hass)
    output = er.async_get(hass).async_get_or_create("binary_sensor", "threshold", "limit", config_entry=helper)
    hass.states.async_set("scene.evening", "unknown", {"entity_id": [sensor.entity_id], "id": "evening"})
    hass.states.async_set("group.room", "unknown", {"entity_id": [sensor.entity_id]})
    hass.states.async_set("automation.heat", "on", {"id": "123"})
    hass.states.async_set("script.test", "off")

    def targets(*args):
        return [sensor.entity_id]

    def broken(*args):
        raise ValueError

    inputs = {
        "automation": (targets, lambda *_: [device.id], lambda *_: [area.id]),
        "script": (targets, broken, lambda *_: []),
    }
    cards = [
        {"entity": sensor.entity_id},
        {"content": "secret " + sensor.entity_id},
        {"entity": sensor.entity_id + "_other"},
    ]
    board = {
        "id": "home",
        "name": "Board",
        "text": json.dumps({"views": [{"path": "living room", "sections": [{"cards": cards}]}]}),
    }
    with (
        patch.object(dependencies, "_INPUTS", inputs),
        patch.object(dependencies, "async_dashboards", return_value=[board]),
    ):
        graph = await dependencies.async_dependencies(hass)
    links = set(graph["links"])
    source = f"entity:{sensor.entity_id}"
    root = f"device:{device.id}"
    assert (f"integration:{entry.entry_id}", root, "registered") in links
    assert (root, source, "registered") in links
    assert (f"area:{area.id}", source, "registered") in links
    assert (root, "entity:automation.heat", "direct") in links
    assert (f"area:{area.id}", "entity:automation.heat", "direct") in links
    for consumer in ("scene.evening", "group.room", "automation.heat", "script.test", output.entity_id):
        assert (source, "entity:" + consumer, "direct") in links
    card = "dashboard:home/views[0].sections[0].cards"
    assert (source, card + "[0]", "direct") in links
    assert (source, card + "[1]", "possible") in links
    missing = source + "_other"
    assert (missing, card + "[2]", "direct") in links
    assert graph["nodes"][missing]["status"] == "missing"
    assert graph["nodes"][source]["status"] == "not_loaded"
    assert graph["nodes"]["entity:scene.evening"]["status"] == "unknown"
    assert graph["nodes"][card + "[0]"]["path"] == "/home/living%20room"
    assert graph["nodes"]["entity:automation.heat"]["path"] == "/config/automation/edit/123"
    assert graph["nodes"]["entity:" + output.entity_id]["kind"] == "helper"
    assert graph["incomplete"]
    assert "secret" not in json.dumps(graph)


async def test_dependency_snapshot_preserves_unavailable_and_disabled_entities(hass):
    disabled = er.async_get(hass).async_get_or_create(
        "sensor", "demo", "disabled", disabled_by=er.RegistryEntryDisabler.USER
    )
    hass.states.async_set("sensor.offline", "unavailable")
    hass.states.async_set(
        "group.room",
        "unknown",
        {"entity_id": ["sensor.offline", disabled.entity_id, "sensor.missing", "{{ inputs.variable }}"]},
    )
    graph = await dependencies.async_dependencies(hass)
    nodes = graph["nodes"]
    assert nodes["entity:sensor.offline"]["status"] == "unavailable"
    assert nodes["entity:" + disabled.entity_id]["status"] == "disabled"
    assert nodes["entity:sensor.missing"]["status"] == "missing"
    assert "entity:{{ inputs.variable }}" not in nodes

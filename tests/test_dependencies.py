"""Read-only House dependency graph."""

import json
from unittest.mock import patch

import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import DOMAIN, dependencies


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


async def test_loaded_script_actions_and_nested_automation(hass):
    call = {"action": "script.callee"}
    config = {
        "script": {
            "callee": {"sequence": [{"delay": 1}]},
            "caller": {"sequence": [{"repeat": {"count": 1, "sequence": [call.copy(), call.copy()]}}]},
            "other": {"sequence": [{"action": "script.turn_on", "target": {"entity_id": "script.callee"}}]},
            "dynamic": {"sequence": [{"action": "script.{{ target }}"}]},
        },
        "automation": [
            {
                "alias": "Nested",
                "trigger": [{"platform": "event", "event_type": "unused_test_event"}],
                "action": [{"choose": [{"conditions": [], "sequence": [call.copy()]}]}],
            }
        ],
    }
    for domain in config:
        assert await async_setup_component(hass, domain, config)
    await hass.async_block_till_done()
    graph = await dependencies.async_dependencies(hass)
    links = graph["links"]
    callee = "entity:script.callee"
    assert links.count((callee, "entity:script.caller", "service")) == 1
    assert (callee, "entity:automation.nested", "service") in links
    assert (callee, "entity:script.other", "direct") in links
    assert "entity:script.turn_on" not in graph["nodes"]
    assert graph["incomplete_kinds"] == ["script"]
    assert "{{" not in json.dumps(graph)


async def test_child_references_and_inherited_area(hass):
    devices = dr.async_get(hass)
    if not hasattr(devices, "async_get_or_create_child"):
        pytest.skip("This Home Assistant version has no child devices")
    entry = MockConfigEntry(domain="demo")
    entry.add_to_hass(hass)
    area = ar.async_get(hass).async_create("Office")
    parent = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("demo", "parent")})
    devices.async_update_device(parent.id, area_id=area.id)
    child = devices.async_get_or_create_child(
        config_entry_id=entry.entry_id, identifiers={("demo", "child")}, parent_device_id=parent.id
    )
    sensor = er.async_get(hass).async_get_or_create("sensor", "demo", "child", device_id=child.id, config_entry=entry)
    board = {"id": "home", "name": "Board", "text": json.dumps({"views": [{"cards": [{"device_id": child.id}]}]})}
    with patch.object(dependencies, "async_dashboards", return_value=[board]):
        graph = await dependencies.async_dependencies(hass)
    links = graph["links"]
    key = "device:" + child.id
    assert ("device:" + parent.id, key, "registered") in links
    assert (key, "entity:" + sensor.entity_id, "registered") in links
    assert (key, "dashboard:home/views[0].cards[0]", "direct") in links
    for target in (key, "entity:" + sensor.entity_id):
        assert ("area:" + area.id, target, "registered") in links
    assert not graph["incomplete"]


async def test_single_card_paths_and_partial_coverage(hass):
    board = {
        "id": "home",
        "name": "Board",
        "text": json.dumps(
            {
                "views": [
                    {
                        "path": "main",
                        "cards": [
                            {
                                "header": {"card": {"entity": "sensor.a"}},
                                "footer": {"card": {"entity": "sensor.b"}},
                                "card": {"entity": "sensor.c"},
                            }
                        ],
                    }
                ]
            }
        ),
    }
    hass.states.async_set("script.test", "off")
    with (
        patch.object(dependencies, "async_dashboards", return_value=[board]),
        patch.object(
            dependencies, "_INPUTS", {"script": (lambda *_: [], lambda *_: ["unknown_device"], lambda *_: [])}
        ),
    ):
        graph = await dependencies.async_dependencies(hass)
    for sensor, location in (("a", "header.card"), ("b", "footer.card"), ("c", "card")):
        card = f"dashboard:home/views[0].cards[0].{location}"
        assert ("entity:sensor." + sensor, card, "direct") in graph["links"]
        assert graph["nodes"][card]["path"] == "/home/main"
    assert graph["incomplete"]
    assert "device" in graph["incomplete_kinds"]


async def test_declared_integration_dependencies_modes_and_lifecycle(hass):
    coord_entry = MockConfigEntry(domain="load_shedding", title="Load Shedding")
    coord_entry.add_to_hass(hass)
    reg_entry = MockConfigEntry(domain="heater_ctrl", title="Heater Control")
    reg_entry.add_to_hass(hass)
    entities = er.async_get(hass)
    auth = entities.async_get_or_create(
        "binary_sensor", "load_shedding", "auth", config_entry=coord_entry, suggested_object_id="shedding_auth"
    )
    reserve = entities.async_get_or_create(
        "sensor", "heater_ctrl", "reserve", config_entry=reg_entry, suggested_object_id="heater_reserve"
    )
    climate = entities.async_get_or_create(
        "climate", "heater_ctrl", "main", config_entry=reg_entry, suggested_object_id="heater_main"
    )

    # Declared via hass.data before or independently of system_hub loading (dict + list forms).
    hass.data[dependencies.DATA_DECLARED_DEPENDENCIES] = {
        reg_entry.entry_id: {
            "entry_id": reg_entry.entry_id,
            "consumer": climate.entity_id,
            "dependencies": [
                {"entity_id": auth.entity_id, "mode": "blocking"},
                "sensor.missing_source",
            ],
        },
        coord_entry.entry_id: [
            {"entity_id": reserve.entity_id, "consumer": auth.entity_id, "mode": "fallback"},
            {"entity_id": reserve.entity_id, "consumer": auth.entity_id, "mode": "degraded"},
            {"entity_id": "sensor.ambient_temp", "consumer": f"integration:{coord_entry.entry_id}"},
        ],
    }

    graph = await dependencies.async_dependencies(hass)
    links = set(graph["links"])
    assert (f"entity:{auth.entity_id}", f"entity:{climate.entity_id}", "declared_blocking") in links
    assert ("entity:sensor.missing_source", f"entity:{climate.entity_id}", "declared") in links
    assert graph["nodes"]["entity:sensor.missing_source"]["status"] == "missing"
    # Higher severity declared link wins when the same (source, consumer) pair has multiple modes.
    assert (f"entity:{reserve.entity_id}", f"entity:{auth.entity_id}", "declared_degraded") in links
    assert (f"entity:{reserve.entity_id}", f"entity:{auth.entity_id}", "declared_fallback") not in links
    assert ("entity:sensor.ambient_temp", f"integration:{coord_entry.entry_id}", "declared") in links
    assert not graph["incomplete"]

    # Disabled entry's declarations are excluded; invalid declarations mark integration incomplete.
    from homeassistant.config_entries import ConfigEntryDisabler

    hass.data[dependencies.DATA_DECLARED_DEPENDENCIES]["bad"] = {"consumer": climate.entity_id, "dependencies": [123]}
    await hass.config_entries.async_set_disabled_by(reg_entry.entry_id, ConfigEntryDisabler.USER)
    graph = await dependencies.async_dependencies(hass)
    links = set(graph["links"])
    assert (f"entity:{auth.entity_id}", f"entity:{climate.entity_id}", "declared_blocking") not in links
    assert graph["incomplete"]
    assert "integration" in graph["incomplete_kinds"]


async def test_declare_dependencies_service_reconfigure_and_clear(hass):
    from homeassistant.exceptions import ServiceValidationError

    assert await async_setup_component(hass, DOMAIN, {})
    coord_entry = MockConfigEntry(domain="load_shedding", title="Load Shedding")
    coord_entry.add_to_hass(hass)
    reg_entry = MockConfigEntry(domain="heater_ctrl", title="Heater Control")
    reg_entry.add_to_hass(hass)
    entities = er.async_get(hass)
    auth = entities.async_get_or_create(
        "binary_sensor", "load_shedding", "auth", config_entry=coord_entry, suggested_object_id="shedding_auth"
    )
    reserve = entities.async_get_or_create(
        "sensor", "heater_ctrl", "reserve", config_entry=reg_entry, suggested_object_id="heater_reserve"
    )
    other = entities.async_get_or_create(
        "sensor", "heater_ctrl", "other", config_entry=reg_entry, suggested_object_id="heater_other"
    )

    await hass.services.async_call(
        DOMAIN,
        "declare_dependencies",
        {
            "entry_id": coord_entry.entry_id,
            "consumer": auth.entity_id,
            "dependencies": [{"entity_id": reserve.entity_id, "mode": "fallback"}],
        },
        blocking=True,
    )
    graph = await dependencies.async_dependencies(hass)
    assert (f"entity:{reserve.entity_id}", f"entity:{auth.entity_id}", "declared_fallback") in set(graph["links"])

    # Reconfigure: replaces previous dependencies for this entry/consumer.
    await hass.services.async_call(
        DOMAIN,
        "declare_dependencies",
        {
            "entry_id": coord_entry.entry_id,
            "consumer": auth.entity_id,
            "dependencies": [{"entity_id": other.entity_id, "mode": "blocking"}],
        },
        blocking=True,
    )
    graph = await dependencies.async_dependencies(hass)
    links = set(graph["links"])
    assert (f"entity:{reserve.entity_id}", f"entity:{auth.entity_id}", "declared_fallback") not in links
    assert (f"entity:{other.entity_id}", f"entity:{auth.entity_id}", "declared_blocking") in links

    # Clear on unload / reset.
    await hass.services.async_call(
        DOMAIN,
        "declare_dependencies",
        {"entry_id": coord_entry.entry_id, "consumer": auth.entity_id, "dependencies": []},
        blocking=True,
    )
    graph = await dependencies.async_dependencies(hass)
    assert (f"entity:{other.entity_id}", f"entity:{auth.entity_id}", "declared_blocking") not in set(graph["links"])

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "declare_dependencies", {"dependencies": ["sensor.a"]}, blocking=True)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "declare_dependencies", {"entry_id": "missing_entry", "dependencies": ["sensor.a"]}, blocking=True
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "declare_dependencies",
            {"entry_id": coord_entry.entry_id, "dependencies": ["invalid_entity"]},
            blocking=True,
        )

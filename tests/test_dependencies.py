"""Read-only House dependency graph."""

import json
import time
import zlib
from pathlib import Path
from types import SimpleNamespace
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


class _Stored:
    """A storage-mode dashboard."""

    mode = "storage"

    @property
    def config(self):
        return {"title": "Stored"}

    async def async_load(self, force):
        return {"views": [{"cards": [{"entity": "sensor.kitchen"}]}]}


async def test_yaml_dashboards_are_read_without_writing(hass, tmp_path):
    from homeassistant.components.lovelace.dashboard import LovelaceYAML  # noqa: PLC0415

    from custom_components.system_hub.orphans.references import async_dashboards  # noqa: PLC0415

    folder = Path(hass.config.config_dir) / "dashboards"
    folder.mkdir(exist_ok=True)
    (folder / "wall.yaml").write_text("views:\n  - path: hall\n    cards:\n      - entity: sensor.hall\n")
    (folder / "bad.yaml").write_text("views: [\n")
    boards = {
        "stored": _Stored(),
        "wall": LovelaceYAML(hass, "wall", {"filename": "dashboards/wall.yaml", "title": "Wall"}),
        "bad": LovelaceYAML(hass, "bad", {"filename": "dashboards/bad.yaml", "title": "Bad"}),
        "gone": LovelaceYAML(hass, "gone", {"filename": "dashboards/gone.yaml", "title": "Gone"}),
    }
    hass.data["lovelace"] = SimpleNamespace(dashboards=boards)
    errors: list[str] = []
    found = await async_dashboards(hass, errors=errors)
    assert errors == ["bad"]  # a YAML error leaves the scan incomplete; a missing file is skipped like an empty board
    by_id = {d["id"]: d for d in found}
    assert set(by_id) == {"stored", "wall"}
    assert by_id["stored"]["mode"] == "storage" and "file" not in by_id["stored"]
    wall = by_id["wall"]
    assert (wall["name"], wall["mode"], wall["file"], wall["path"]) == (
        "Wall · YAML",
        "yaml",
        "dashboards/wall.yaml",
        "/wall",
    )
    assert "sensor.hall" in wall["text"]

    hass.states.async_set("sensor.hall", "12")
    graph = await dependencies.async_dependencies(hass)
    card = "dashboard:wall/views[0].cards[0]"
    assert ("entity:sensor.hall", card, "direct") in set(graph["links"])
    assert graph["nodes"][card] == {"kind": "dashboard", "name": "Wall · YAML", "path": "/wall/hall"}
    assert graph["incomplete_kinds"] == ["dashboard"]


async def test_more_ui_helpers_and_template_references(hass):
    for entity_id in ("sensor.room", "switch.heater", "sensor.out", "sensor.hum", "binary_sensor.door", "sensor.watts"):
        hass.states.async_set(entity_id, "1")
    thermostat = MockConfigEntry(
        domain="generic_thermostat", options={"heater": "switch.heater", "target_sensor": "sensor.room"}
    )
    mold = MockConfigEntry(
        domain="mold_indicator",
        options={
            "indoor_temp_sensor": "sensor.room",
            "indoor_humidity_sensor": "sensor.hum",
            "outdoor_temp_sensor": "sensor.out",
        },
    )
    bayes = MockConfigEntry(
        domain="bayesian",
        options={"name": "Home"},
        subentries_data=[
            {
                "data": {"platform": "state", "entity_id": "binary_sensor.door", "to_state": "on"},
                "subentry_type": "observation",
                "title": "Door",
                "unique_id": None,
            },
            {
                "data": {"platform": "template", "value_template": "{{ states('sensor.watts') | float > 5 }}"},
                "subentry_type": "observation",
                "title": "Power",
                "unique_id": None,
            },
        ],
    )
    template = MockConfigEntry(
        domain="template",
        options={
            "name": "sensor.room is warm",
            "template_type": "sensor",
            "state": "{{ states('sensor.room') }} {{ states('sensor.nowhere') }}",
        },
    )
    outputs = {}
    for entry, domain in ((thermostat, "climate"), (mold, "sensor"), (bayes, "binary_sensor"), (template, "sensor")):
        entry.add_to_hass(hass)
        outputs[entry.domain] = (
            er.async_get(hass).async_get_or_create(domain, entry.domain, entry.entry_id, config_entry=entry).entity_id
        )
    graph = await dependencies.async_dependencies(hass)
    links = set(graph["links"])
    out = {domain: "entity:" + entity_id for domain, entity_id in outputs.items()}
    assert ("entity:switch.heater", out["generic_thermostat"], "direct") in links
    assert ("entity:sensor.room", out["generic_thermostat"], "direct") in links
    for source in ("sensor.room", "sensor.hum", "sensor.out"):
        assert ("entity:" + source, out["mold_indicator"], "direct") in links
    assert ("entity:binary_sensor.door", out["bayesian"], "direct") in links
    assert ("entity:sensor.watts", out["bayesian"], "possible") in links
    assert ("entity:sensor.room", out["template"], "possible") in links
    # Never rendered: an unknown ID in a template is no missing entity, and the name is no template.
    assert "entity:sensor.nowhere" not in graph["nodes"]
    assert not any(b == out["template"] and how != "possible" and a.startswith("entity:") for a, b, how in links)
    assert {graph["nodes"][key]["kind"] for key in out.values()} == {"helper"}


async def test_broken_bayesian_observation(hass):
    from custom_components.system_hub.orphans.broken import Checker, _helpers  # noqa: PLC0415

    hass.states.async_set("binary_sensor.door", "off")
    MockConfigEntry(
        domain="bayesian",
        title="Home",
        subentries_data=[
            {
                "data": {"platform": "state", "entity_id": eid, "to_state": "on"},
                "subentry_type": "observation",
                "title": eid,
                "unique_id": None,
            }
            for eid in ("binary_sensor.door", "binary_sensor.old_window")
        ],
    ).add_to_hass(hass)
    items = _helpers(hass, Checker(hass))
    assert [(i["name"], [r["id"] for r in i["refs"]]) for i in items] == [("Home", ["binary_sensor.old_window"])]
    assert items[0]["edit"] == "/config/integrations/integration/bayesian"


async def test_dependency_snapshot_scale(hass):
    """A large synthetic installation: snapshot build time and size, recorded in the roadmap."""
    entries = [MockConfigEntry(domain=f"demo{i}", title=f"Hub {i}") for i in range(20)]
    registry, devices = er.async_get(hass), dr.async_get(hass)
    areas = [ar.async_get(hass).async_create(f"Room {i}") for i in range(40)]
    entity_ids = []
    for i in range(400):
        entry = entries[i % 20]
        if i < 20:
            entry.add_to_hass(hass)
        device = devices.async_get_or_create(
            config_entry_id=entry.entry_id, identifiers={(entry.domain, str(i))}, name=f"Device {i}"
        )
        devices.async_update_device(device.id, area_id=areas[i % 40].id)
        for j in range(10):
            item = registry.async_get_or_create(
                "sensor", entry.domain, f"{i}-{j}", device_id=device.id, config_entry=entry
            )
            hass.states.async_set(item.entity_id, "1")
            entity_ids.append(item.entity_id)
    cards = [{"entity": entity_ids[k]} for k in range(0, len(entity_ids), 2)]
    board = {
        "id": "big",
        "name": "Big",
        "text": json.dumps({"views": [{"cards": cards[n : n + 50]} for n in range(0, len(cards), 50)]}),
    }
    with patch.object(dependencies, "async_dashboards", return_value=[board]):
        start = time.perf_counter()
        graph = await dependencies.async_dependencies(hass)
        elapsed = time.perf_counter() - start
    text = json.dumps(graph, separators=(",", ":")).encode()
    packed = len(zlib.compress(text, 6))  # the WebSocket connection is deflate-compressed when the browser allows
    print(
        f"\n{len(graph['nodes'])} nodes, {len(graph['links'])} links: {elapsed * 1000:.0f} ms,"
        f" {len(text) / 1024:.0f} KiB, {packed / 1024:.0f} KiB compressed"
    )
    assert len(graph["nodes"]) > 6000 and len(graph["links"]) > 14000
    assert elapsed < 5  # generous: a slow CI runner, measured well under one second
    assert len(text) / len(graph["nodes"]) < 350  # bytes per node, links included: a guard against regressions
    assert packed < len(text) / 8

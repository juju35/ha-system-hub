"""Cleanup reviews static data only. Repairs must revalidate the confirmed resource."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.const import DOMAIN
from custom_components.system_hub.orphans import broken, checks, issues, leftovers
from custom_components.system_hub.repairs import async_create_fix_flow


def test_nested_triggers():
    config = {
        "triggers": [
            {"trigger": "state", "enabled": False},
            {"triggers": [{"trigger": "state"}, {"trigger": "event", "id": "named"}]},
        ]
    }
    assert broken._trigger_ids(config) == {"0", "1", "named"}


async def test_literal_checks(hass: HomeAssistant):
    hass.states.async_set("light.hall", "on", {"brightness": 200})
    hass.states.async_set("sensor.late", "unavailable")
    hass.states.async_set("automation.demo", "on", {"id": "demo"})
    raw = {
        "trigger_variables": {"site": "{{ states('light.hall') }}"},
        "variables": {"declared": 42},
        "conditions": [{"condition": "template", "value_template": "{{ 1 == 0 }}"}],
        "actions": [{"action": "light.turn_on", "target": {"entity_id": "switch.plug"}}],
        "text": "{{ wrong_func(declared) }} {{ missing_var }} "
        "{{ state_attr('sensor.late','unit') }} {{ is_state('light.hall','open') }} {{ states.sensor.gone.state }}",
    }
    dashboard = {
        "name": "Test",
        "path": "/home",
        "text": json.dumps(
            {
                "views": [
                    {
                        "path": "top",
                        "cards": [
                            {
                                "entity": "light.hall",
                                "attribute": "bad",
                                "icon": "mdi:bad icon",
                                "navigation_path": "/home/gone",
                                "theme": "removed",
                                "user": "a" * 32,
                            },
                            {"entity": "light.hall", "attribute": "brightness", "navigation_path": "/home/top"},
                        ],
                    }
                ]
            }
        ),
    }
    yaml = {"template": [{"sensor": [{"state": "{{ states(target) }}"}, {"state": "{{ 1 | missing_filter }}"}]}]}
    hass.data["frontend_themes"] = {"mine": {}}
    with (
        patch.object(checks, "_raw_config", return_value=raw),
        patch("homeassistant.config.async_hass_config_yaml", return_value=yaml),
    ):
        results = await checks.async_checks(hass, broken.Checker(hass), [dashboard])
    pairs = {(r["code"], r["id"]) for r in results}
    assert {
        ("target", "light.turn_on → switch.plug"),
        ("function", "wrong_func"),
        ("function", "missing_filter"),
        ("variable", "missing_var"),
        ("limited", "states"),
        ("attribute", "light.hall · bad"),
        ("state", "light.hall · open"),
        ("view", "/home/gone"),
        ("theme", "removed"),
        ("user", "a" * 32),
        ("entity", "sensor.gone"),
        ("never", "false"),
        ("icon", "mdi:bad icon"),
    } <= pairs
    assert {
        ("variable", "declared"),
        ("attribute", "sensor.late · unit"),
        ("attribute", "light.hall · brightness"),
        ("view", "/home/top"),
    }.isdisjoint(pairs)
    issues.sync_checks(hass, results)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issues.CONFIG)
    issues.sync_checks(hass, [])
    assert not ir.async_get(hass).async_get_issue(DOMAIN, issues.CONFIG)


async def test_configuration_coverage_regressions(hass: HomeAssistant):
    """Split device references, device event triggers, mismatched action domains, card conditions, icons, views and
    themes, each reported with its path in the configuration."""
    from homeassistant.helpers import device_registry as dr  # noqa: PLC0415
    from homeassistant.helpers import entity_registry as er  # noqa: PLC0415

    entry = MockConfigEntry(domain="demo")
    entry.add_to_hass(hass)
    devices, entities = dr.async_get(hass), er.async_get(hass)
    lamp = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("demo", "lamp")})
    remote = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("demo", "remote")})
    button = entities.async_get_or_create("event", "demo", "button", device_id=remote.id, config_entry=entry)
    light = entities.async_get_or_create("light", "demo", "lamp", device_id=lamp.id, config_entry=entry)
    for state in (button.entity_id, light.entity_id, "switch.fan"):
        hass.states.async_set(state, "on")
    hass.states.async_set("automation.demo", "on", {"id": "demo"})
    raw = {
        "triggers": [
            # The entity of the remote under the lamp's device: a split reference (by registry ID, as the UI writes it)
            {"trigger": "device", "domain": "demo", "device_id": lamp.id, "entity_id": button.id, "type": "pressed"},
            {"trigger": "device", "domain": "demo", "device_id": lamp.id, "entity_id": light.id, "type": "turned_on"},
            {"trigger": "event", "event_type": "zha_event", "event_data": {"device_id": "0" * 32}},
            {
                "trigger": "event",
                "event_type": "demo",
                "event_data": {"device_id": remote.id, "entity_id": "event.gone"},
            },
        ],
        "conditions": [
            {"condition": "device", "domain": "demo", "device_id": remote.id, "entity_id": button.entity_id}
        ],
        "actions": [
            {"action": "light.turn_on", "target": {"entity_id": light.entity_id}},
            {"action": "light.turn_on", "data": {"entity_id": "switch.fan"}},
            {"action": "valve.open_valve", "entity_id": "switch.fan"},
            {"action": "light.turn_on", "target": {"entity_id": "group.lights"}},
        ],
    }
    view = {
        "path": "main",
        "cards": [
            {"type": "tile", "entity": light.entity_id, "icon": "mdi:not-an-icon-xyz-"},
            {
                "type": "conditional",
                "conditions": [
                    {"condition": "state", "entity": light.entity_id, "state": "on"},
                    {"condition": "weather"},
                ],
                "card": {"type": "button", "tap_action": {"action": "navigate", "navigation_path": "/home/missing"}},
            },
        ],
        "visible": [{"condition": "screen", "media_query": "(min-width: 0px)"}],
        "theme": "gone",
    }
    dashboard = {"name": "Home", "path": "/home", "text": json.dumps({"views": [view]})}
    hass.data["frontend_themes"] = {"mine": {}}
    with (
        patch.object(checks, "_raw_config", return_value=raw),
        patch("homeassistant.config.async_hass_config_yaml", return_value={}),
    ):
        results = await checks.async_checks(hass, broken.Checker(hass), [dashboard])
    found = {(r["code"], r["id"]): r for r in results}
    assert found[("device_entity", button.entity_id)]["path"] == "triggers[0]"
    assert found[("device_entity", button.entity_id)]["confidence"] == "confirmed"
    assert ("device_entity", light.entity_id) not in found
    assert found[("event_device", "0" * 32)]["path"] == "triggers[2]"
    assert found[("entity", "event.gone")]["path"] == "triggers[3]"
    assert found[("target", "light.turn_on → switch.fan")]["path"] == "actions[1]"
    assert found[("target", "valve.open_valve → switch.fan")]["path"] == "actions[2]"
    assert ("target", "light.turn_on → group.lights") not in found
    assert ("target", f"light.turn_on → {light.entity_id}") not in found
    condition = found[("condition", "weather")]
    assert (condition["path"], condition["confidence"]) == ("views[0].cards[1].conditions[1]", "review")
    assert ("condition", "screen") not in found and ("condition", "state") not in found
    assert found[("icon", "mdi:not-an-icon-xyz-")]["path"] == "views[0].cards[0]"
    assert found[("view", "/home/missing")]["path"] == "views[0].cards[1].card.tap_action"
    assert found[("theme", "gone")]["path"] == "views[0]"
    # A device condition naming its own device's entity is fine
    assert not any(r["path"] == "conditions[0]" for r in results)


async def test_template_review(hass: HomeAssistant):
    """A state ordered against a number without a filter, conditions that can never hold together; none is run."""
    from homeassistant.helpers.template import TemplateEnvironment  # noqa: PLC0415

    from custom_components.system_hub.orphans.template_checks import inspect_template  # noqa: PLC0415

    env = TemplateEnvironment(hass)

    def run(text, variables=(), condition=True):
        return set(inspect_template(env, text, set(variables), False, condition))

    assert ("text_compare", "sensor.t") in run("{{ states('sensor.t') > 20 }}")
    assert ("text_compare", "sensor.t") in run("{{ 5 <= states.sensor.t.state }}")
    assert not any(code == "text_compare" for code, _ in run("{{ states('sensor.t') | float(0) > 20 }}"))
    assert not any(code == "text_compare" for code, _ in run("{{ states('sensor.t') == '20' }}"))
    assert ("never", "states('light.a') = 'on' and 'off'") in run(
        "{{ is_state('light.a', 'on') and states('light.a') == 'off' }}"
    )
    assert ("never", "trigger.to_state.state = 'on' and 'off'") in run(
        "{{ trigger.to_state.state == 'on' and trigger.to_state.state == 'off' }}"
    )
    assert ("never", "x = 1 and 3") in run("{{ x == 1 and y == 2 and x == 3 }}", {"x", "y"})
    # Either may hold, or the same value twice: no finding
    assert not any(code == "never" for code, _ in run("{{ is_state('light.a', 'on') or is_state('light.a', 'off') }}"))
    assert not any(code == "never" for code, _ in run("{{ x == 1 and x == 1 }}", {"x"}))


async def test_integration_sources(hass: HomeAssistant):
    hass.states.async_set("person.example", "home", {"device_trackers": ["device_tracker.missing"]})
    MockConfigEntry(domain="homekit", options={"filter": {"include_entities": ["light.missing"]}}).add_to_hass(hass)
    MockConfigEntry(
        domain="proximity", data={"tracked_entities": ["person.missing"], "zone": "zone.missing"}
    ).add_to_hass(hass)
    audit = checks.Audit(hass, broken.Checker(hass), set())
    audit.integrations(
        {
            "sensor": [{"platform": "statistics", "entity_id": "sensor.missing"}],
            "group": {"test": {"entities": ["switch.old"]}},
            "notify": [{"platform": "group", "services": [{"service": "missing"}]}],
            "alert": {"door": {"entity_id": "binary_sensor.old"}},
        }
    )
    assert {r["id"] for r in audit.rows.values()} == {
        "device_tracker.missing",
        "light.missing",
        "person.missing",
        "zone.missing",
        "sensor.missing",
        "switch.old",
        "notify.missing",
        "binary_sensor.old",
    }


@pytest.mark.parametrize("changed", [False, True])
async def test_resource_repair(hass: HomeAssistant, tmp_path: Path, changed: bool):
    hass.config.config_dir = str(tmp_path)
    folder = tmp_path / "www" / "community" / "demo"
    folder.mkdir(parents=True)
    (folder / "card.js").write_text("ok")
    assert await async_setup_component(hass, "lovelace", {})
    collection = leftovers._resources_collection(hass)
    await collection.async_get_info()
    for url in ("/hacsfiles/demo/card.js", "/local/community/demo/card.js"):
        await collection.async_create_item({"url": url, "res_type": "module"})
    result = await leftovers.async_leftovers(hass, [], force=True)
    row = result["resource"][0]
    issue_id = issues.PREFIX + row["id"]
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    flow = await async_create_fix_flow(hass, issue_id, issue.data)
    flow.hass = hass
    flow.handler = DOMAIN
    flow.issue_id = issue_id
    assert (await flow.async_step_init())["type"] is FlowResultType.FORM
    assert len(list(collection.async_items())) == 2
    if changed:
        await collection.async_update_item(row["id"], {"url": "/local/other.js"})
    response = await flow.async_step_confirm({})
    assert response["type"] is (FlowResultType.ABORT if changed else FlowResultType.CREATE_ENTRY)
    assert len(list(collection.async_items())) == (2 if changed else 1)
    assert (folder / "card.js").exists()


async def test_unreadable_resources_preserve_files(hass: HomeAssistant, tmp_path: Path):
    hass.config.config_dir = str(tmp_path)
    target = tmp_path / "www" / "community" / "demo"
    target.mkdir(parents=True)
    (target / "card.js").write_text("ok")
    with patch.object(leftovers, "_resources_collection", return_value=None):
        result = await leftovers.async_leftovers(hass, [], force=True)
        assert not result["file"] and result["truncated"]
        assert await leftovers.async_remove_leftovers(hass, "file", ["community/demo"]) == []
    assert (target / "card.js").exists()


async def test_optional_sources(hass: HomeAssistant):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    hass.config.components.update({"energy", "assist_pipeline"})
    audit = checks.Audit(hass, broken.Checker(hass), set())
    energy = SimpleNamespace(
        data={
            "energy_sources": [{"stat_energy_from": "sensor.missing", "config_entry_solar_forecast": ["missing_entry"]}]
        }
    )
    engine = SimpleNamespace(name="Example", stt_engine="stt.missing")
    with patch.dict(
        "sys.modules",
        {
            "homeassistant.components.energy.data": SimpleNamespace(async_get_manager=AsyncMock(return_value=energy)),
            "homeassistant.components.assist_pipeline.pipeline": SimpleNamespace(
                async_get_pipelines=lambda _hass: [engine]
            ),
        },
    ):
        await audit.async_optional()
    assert {row["id"] for row in audit.rows.values()} == {"sensor.missing", "missing_entry", "stt.missing"}


async def test_loaded_yaml_platforms_are_not_leftovers(hass: HomeAssistant, tmp_path: Path) -> None:
    """A YAML platform can be loaded as domain.sensor alone, without a config entry (#244)."""
    for domain in ("example", "example_local", "other_local", "direct", "via_entry", "unused", "broken_local"):
        folder = tmp_path / "custom_components" / domain
        folder.mkdir(parents=True)
        manifest = {"domain": domain, "name": domain}
        if domain != "broken_local":
            manifest["version"] = "1.0.0"
        (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    hass.config.components.update({"example_local.sensor", "other_local.switch", "direct", "broken_local.sensor"})
    MockConfigEntry(domain="via_entry").add_to_hass(hass)
    found = await hass.async_add_executor_job(leftovers._integrations, hass, tmp_path)
    assert {item["id"]: item["broken"] for item in found} == {"example": False, "unused": False, "broken_local": True}

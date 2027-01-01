"""Automations module: what its tracker found, read for the panel's Automations tab."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events

from custom_components.system_hub.const import CONF_MODULES, DOMAIN

FAILURES = [
    {
        "entity_id": "automation.old",
        "name": "Old",
        "last_error_time": "2026-11-01T10:00:00+00:00",
        "error_message": "boom",
        "error_step": "unknown",
        "consecutive_failures": 1,
    },
    {
        "entity_id": "automation.lights",
        "last_error_time": "2026-11-10T08:00:00+00:00",
        "error_message": "Entity light.hall is unavailable",
        "error_step": "action/0",
        "consecutive_failures": 3,
    },
    {"name": "no entity id: left out"},
]
LINKED = [
    {
        "entity_id": "light.hall",
        "name": "Hall",
        "unavailable_since": "2026-11-09T12:00:00+00:00",
        "referenced_by_details": [{"entity_id": "automation.lights", "name": "Lights"}],
    },
    {
        "entity_id": "switch.pump",
        "unavailable_since": "2026-11-10T09:00:00+00:00",
        "referenced_by": ["script.water", "scene.evening"],
    },
]


async def _setup(hass: HomeAssistant, modules: list[str], options: dict | None = None) -> MockConfigEntry:
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: modules, **(options or {})})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _monitor(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """What the module's tracker found, put in place of a real run."""
    tracker = entry.runtime_data.automations
    tracker.failures.update({f"{f.get('entity_id', 'x')}::0": dict(f) for f in FAILURES})
    tracker.linked.update({e["entity_id"]: dict(e) for e in LINKED})
    hass.states.async_set("automation.lights", "on", {"id": "1700000000", "friendly_name": "Lights"})
    hass.states.async_set("automation.old", "on", {"id": "old id"})
    hass.states.async_set("scene.evening", "scening", {"id": "42", "friendly_name": "Evening"})


async def _state(hass: HomeAssistant, hass_ws_client) -> dict:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/state"})
    return (await client.receive_json())["result"]


async def test_failures_and_linked_entities(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass, ["automations"])
    _monitor(hass, entry)
    data = (await _state(hass, hass_ws_client))["automations"]
    assert data["available"] is True
    assert data["failed_entity"] == "sensor.system_hub_automations_failed_automations"
    assert data["linked_entity"] == "sensor.system_hub_automations_unavailable_linked_entities"
    assert data["failed_na"] is False
    assert data["automations"] == 2
    # Most recent first; the name from the automation when none was kept
    assert data["failures"] == [
        {
            "entity_id": "automation.lights",
            "name": "Lights",
            "last_error_time": "2026-11-10T08:00:00+00:00",
            "error_message": "Entity light.hall is unavailable",
            "error_step": "action/0",
            "consecutive_failures": 3,
            "trace": "/config/automation/trace/1700000000",
            "edit": "/config/automation/edit/1700000000",
        },
        {
            "entity_id": "automation.old",
            "name": "Old",
            "last_error_time": "2026-11-01T10:00:00+00:00",
            "error_message": "boom",
            "error_step": None,
            "consecutive_failures": 1,
            "trace": "/config/automation/trace/old%20id",
            "edit": "/config/automation/edit/old%20id",
        },
    ]
    assert [e["entity_id"] for e in data["linked"]] == ["switch.pump", "light.hall"]
    assert data["linked"][0]["used_by"] == [
        {"entity_id": "script.water", "name": "script.water", "edit": "/config/script/edit/water"},
        {"entity_id": "scene.evening", "name": "Evening", "edit": "/config/scene/edit/42"},
    ]
    assert data["linked"][1] == {
        "entity_id": "light.hall",
        "name": "Hall",
        "unavailable_since": "2026-11-09T12:00:00+00:00",
        "used_by": [{"entity_id": "automation.lights", "name": "Lights", "edit": "/config/automation/edit/1700000000"}],
    }


async def test_linked_entity_ignored(hass: HomeAssistant, hass_ws_client) -> None:
    """Ignored (#357): counted nowhere, kept apart, taken back at once since it is still followed."""
    entry = await _setup(hass, ["automations"], {"automations": {"repairs_linked": True}})
    _monitor(hass, entry)
    tracker = entry.runtime_data.automations
    tracker.failures.clear()
    for entity_id, info in tracker.linked.items():
        info.setdefault("name", entity_id)
    tracker.async_ignored_changed()
    events = [async_capture_events(hass, f"system_hub_linked_{kind}") for kind in ("unavailable", "available")]
    sensor = "sensor.system_hub_automations_unavailable_linked_entities"
    issue = ("system_hub", "linked_unavailable:light.hall")
    ws = await hass_ws_client(hass)

    async def ignore(on: bool) -> list[str]:
        await ws.send_json_auto_id({"type": "system_hub/linked_ignore", "entity_id": "light.hall", "ignore": on})
        result = (await ws.receive_json())["result"]["ignored"]
        await hass.async_block_till_done()
        return result

    await hass.async_block_till_done()
    assert hass.states.get(sensor).state == "2"
    assert issue in ir.async_get(hass).issues
    assert await ignore(True) == ["light.hall"]
    assert entry.options["automations"]["ignored_linked"] == ["light.hall"]
    data = (await _state(hass, hass_ws_client))["automations"]
    assert [e["entity_id"] for e in data["linked"]] == ["switch.pump"]
    assert data["linked_ignored"] == [
        {"entity_id": "light.hall", "name": "Hall", "unavailable_since": "2026-11-09T12:00:00+00:00"}
    ]
    assert hass.states.get(sensor).state == "1"
    assert issue not in ir.async_get(hass).issues
    # Ignored is not back: no event says so
    assert events[1] == []
    assert await ignore(False) == []
    data = (await _state(hass, hass_ws_client))["automations"]
    assert [e["entity_id"] for e in data["linked"]] == ["switch.pump", "light.hall"]
    assert data["linked_ignored"] == []
    assert hass.states.get(sensor).state == "2"
    # Not an entity id: refused
    await ws.send_json_auto_id({"type": "system_hub/linked_ignore", "entity_id": "<b>"})
    assert (await ws.receive_json())["error"]["code"] == "invalid_format"


async def test_nothing_found_yet(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass, ["automations"])
    result = await _state(hass, hass_ws_client)
    assert result["modules"] == ["automations"]
    data = result["automations"]
    assert data["available"] is True
    assert (data["failures"], data["linked"], data["automations"]) == ([], [], 0)
    assert data["inactive"] == {"days": 60, "ignored": 0, "list": []}


async def test_module_off_sends_nothing_and_has_no_entities(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass, ["automations"])
    registry = er.async_get(hass)
    assert sorted(e.domain for e in er.async_entries_for_config_entry(registry, entry.entry_id)) == [
        "sensor",
        "sensor",
        "switch",
    ]
    hass.config_entries.async_update_entry(entry, options={CONF_MODULES: []})
    await hass.async_block_till_done()
    assert "automations" not in await _state(hass, hass_ws_client)
    # With every module off, the maintenance mode's switch goes too
    assert er.async_entries_for_config_entry(registry, entry.entry_id) == []


async def test_on_by_default(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    defaults = {str(key): key.default() for key in result["data_schema"].schema}
    assert defaults["automations"] is True
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert "automations" in result["options"][CONF_MODULES]


async def _setup_with(hass: HomeAssistant, automations: dict) -> MockConfigEntry:
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(
        domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["automations"], "automations": automations}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_excluded_entities_by_id_and_pattern(hass: HomeAssistant, hass_ws_client) -> None:
    """Ids or patterns with * and ?, case-insensitive: left out of the lists and counted as hidden."""
    entry = await _setup_with(hass, {"exclude_entities": ["AUTOMATION.OL?", "switch.*"]})
    _monitor(hass, entry)
    data = (await _state(hass, hass_ws_client))["automations"]
    assert [f["entity_id"] for f in data["failures"]] == ["automation.lights"]
    assert [e["entity_id"] for e in data["linked"]] == ["light.hall"]
    assert data["failures_hidden"] == 1
    assert data["linked_hidden"] == 1


async def test_excluded_devices_by_id_and_name(hass: HomeAssistant, hass_ws_client) -> None:
    """A device given by id or by name: its entities' failures and unavailability are left out."""
    config = MockConfigEntry(domain="test")
    config.add_to_hass(hass)
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    hall = devices.async_get_or_create(
        config_entry_id=config.entry_id, identifiers={("test", "hall")}, name="Hall lamp"
    )
    pump = devices.async_get_or_create(config_entry_id=config.entry_id, identifiers={("test", "pump")}, name="Pump")
    entities.async_get_or_create(
        "light", "test", "hall", suggested_object_id="hall", device_id=hall.id, config_entry=config
    )
    entities.async_get_or_create(
        "switch", "test", "pump", suggested_object_id="pump", device_id=pump.id, config_entry=config
    )
    entry = await _setup_with(hass, {"exclude_devices": [pump.id, "hall LAMP"]})
    _monitor(hass, entry)
    data = (await _state(hass, hass_ws_client))["automations"]
    assert data["linked"] == []
    assert data["linked_hidden"] == 2
    assert data["failures_hidden"] == 0


async def test_settings_form(hass: HomeAssistant) -> None:
    entry = await _setup_with(
        hass, {"exclude_entities": ["automation.test_*"], "normal_conflicts": ["light.a|automation.a|automation.b"]}
    )
    result = await hass.config_entries.options.async_init(entry.entry_id, context={"source": "system_hub_panel"})
    assert "automations" in result["menu_options"]
    form = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "automations"})
    assert form["step_id"] == "automations"
    done = await hass.config_entries.options.async_configure(
        form["flow_id"], {"exclude_devices": [], "exclude_entities": [" sensor.a ", "", "automation.b*"]}
    )
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    assert entry.options["automations"] == {
        # Said normal in the tab: kept
        "normal_conflicts": ["light.a|automation.a|automation.b"],
        "exclude_devices": [],
        "exclude_entities": ["sensor.a", "automation.b*"],
        "excluded_labels": [],
        "unavailable_threshold_minutes": 15,
        "exclude_off_automations": False,
        "excluded_from_linked": [],
        "failure_streak_threshold": 1,
        "entity_streak_overrides": {},
        "excluded_from_failures": [],
        "ignored_error_texts": [],
        "conditional_labels": {},
        "condition_grace_minutes": 5,
        "repairs_failed": False,
        "repairs_linked": False,
        "ignored_linked": [],
        "inactive_days": 60,
        "ignored_inactive": [],
    }

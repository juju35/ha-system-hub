"""Administration actions on Repairs, traces, logs, Z-Wave and updates."""

from __future__ import annotations

import logging
from datetime import UTC

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.administration.operations import _jsonable
from custom_components.system_hub.const import CONF_MODULES, DOMAIN


@pytest.fixture
async def hub(hass: HomeAssistant) -> MockConfigEntry:
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: []}, minor_version=3)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _call(hass: HomeAssistant, action: str, data: dict, response: bool = False):
    return await hass.services.async_call(DOMAIN, action, data, blocking=True, return_response=response)


async def test_repairs(hass: HomeAssistant, hub) -> None:
    made = await _call(
        hass, "repair_create", {"title": "Filter", "description": "Change it", "issue_id": "filter"}, True
    )
    assert made == {"issue_id": "user_filter"}
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "user_filter")
    assert issue.translation_placeholders == {"title": "Filter", "description": "Change it"}
    listed = (await _call(hass, "repair_list", {"domain": DOMAIN}, True))["issues"]
    assert [i["issue"] for i in listed] == [f"{DOMAIN}.user_filter"]
    ir.async_create_issue(
        hass, "other", "thing", is_fixable=False, severity=ir.IssueSeverity.WARNING, translation_key="x"
    )
    changed = (await _call(hass, "repair_ignore", {"domain": "other"}, True))["issues"]
    assert changed == ["other.thing"]
    assert ir.async_get(hass).async_get_issue("other", "thing").dismissed_version is not None
    assert not (await _call(hass, "repair_list", {"domain": "other"}, True))["issues"]
    await _call(hass, "repair_ignore", {"issue": ["other.thing"], "ignore": False})
    assert ir.async_get(hass).async_get_issue("other", "thing").dismissed_version is None
    await _call(hass, "repair_remove", {"issue_id": ["filter"]})
    assert ir.async_get(hass).async_get_issue(DOMAIN, "user_filter") is None
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "repair_remove", {"issue_id": ["filter"]})
    assert err.value.translation_key == "admin_unknown_issue"


async def test_traces(hass: HomeAssistant, hub) -> None:
    assert await async_setup_component(
        hass,
        "automation",
        {"automation": {"id": "hello", "alias": "Hello", "triggers": [], "actions": [{"delay": 0}]}},
    )
    await hass.async_block_till_done()
    assert (await _call(hass, "trace_get", {"entity_id": "automation.hello"}, True)) == {"trace": None}
    await hass.services.async_call("automation", "trigger", {"entity_id": "automation.hello"}, blocking=True)
    await hass.async_block_till_done()
    runs = (await _call(hass, "trace_list", {"entity_id": "automation.hello"}, True))["runs"]
    assert len(runs) == 1
    trace = (await _call(hass, "trace_get", {"entity_id": "automation.hello"}, True))["trace"]
    assert trace["run_id"] == runs[0]["run_id"] and trace["state"] == "stopped"
    with pytest.raises(ServiceValidationError):
        await _call(hass, "trace_get", {"entity_id": "automation.hello", "run_id": "nope"}, True)
    with pytest.raises(ServiceValidationError):
        await _call(hass, "trace_list", {"entity_id": "light.kitchen"}, True)


async def test_logs_and_notifications(hass: HomeAssistant, hub) -> None:
    assert await async_setup_component(hass, "system_log", {})
    logging.getLogger("custom_components.demo_thing").error("Broken thing")
    await hass.async_block_till_done()
    wanted = {"integration": ["demo_thing"], "level": "ERROR"}
    entries = (await _call(hass, "system_log_get", wanted, True))["entries"]
    assert entries and "Broken thing" in entries[0]["message"][0]
    assert not (await _call(hass, "system_log_get", {"integration": ["demo_thing"], "level": "CRITICAL"}, True))[
        "entries"
    ]
    from homeassistant.components import persistent_notification

    persistent_notification.async_create(hass, "Hello", "Title", "note1")
    notes = (await _call(hass, "notification_list", {}, True))["notifications"]
    assert [n["notification_id"] for n in notes] == ["note1"]
    with pytest.raises(ServiceValidationError):
        await _call(hass, "logbook_get", {}, True)


async def test_unavailable(hass: HomeAssistant, hub) -> None:
    with pytest.raises(ServiceValidationError):
        await _call(hass, "zwave_rebuild_routes", {})
    with pytest.raises(ServiceValidationError):
        await _call(hass, "update_release_notes", {"entity_id": "update.nothing"}, True)


def test_jsonable() -> None:
    from datetime import datetime

    when = datetime(2026, 1, 1, tzinfo=UTC)
    assert _jsonable({"a": {when}, 1: (None, 2)}) == {"a": [when.isoformat()], "1": [None, 2]}


async def test_release_notes(hass: HomeAssistant, hub) -> None:
    from homeassistant.components.update import UpdateEntityFeature

    class Update:
        release_url = "https://example.com/notes"

        def __init__(self, features: int) -> None:
            self.supported_features = features

        async def async_release_notes(self) -> str:
            return "Better"

    class Component:
        def get_entity(self, entity_id: str):
            return {"update.with": Update(UpdateEntityFeature.RELEASE_NOTES), "update.without": Update(0)}.get(
                entity_id
            )

    hass.data["update"] = Component()
    with_notes = await _call(hass, "update_release_notes", {"entity_id": "update.with"}, True)
    assert with_notes == {"release_notes": "Better", "release_url": "https://example.com/notes"}
    # An update without release notes of its own answers none
    without = await _call(hass, "update_release_notes", {"entity_id": "update.without"}, True)
    assert without["release_notes"] is None

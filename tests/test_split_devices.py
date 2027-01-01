"""The old IDs of the devices Home Assistant split: listed apart from what is broken, an event trigger excepted."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import label_registry as lr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.orphans import broken, checks
from custom_components.system_hub.registry_compat import split_devices

OLD = "a" * 32


def test_the_registry_tells_or_not() -> None:
    new = [SimpleNamespace(id="1"), SimpleNamespace(id="2")]
    assert split_devices(SimpleNamespace(async_get_devices_for_composite_device_id=lambda _id: new), OLD) == new
    # The ID of a device, and a Home Assistant that does not split them
    assert split_devices(SimpleNamespace(async_get_devices_for_composite_device_id=lambda _id: new), "2") == []
    assert split_devices(SimpleNamespace(), OLD) == []


@pytest.fixture
def camera(hass: HomeAssistant):
    """A camera split in two: OLD is the ID both had."""
    registry = dr.async_get(hass)
    devices = []
    for domain, name in (("rtsp", "Garden camera"), ("cloud", "Camera")):
        entry = MockConfigEntry(domain=domain)
        entry.add_to_hass(hass)
        devices.append(
            registry.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(domain, "1")}, name=name)
        )
    with patch.object(broken, "split_devices", lambda _devices, device_id: devices if device_id == OLD else []):
        yield devices


async def _automations(hass: HomeAssistant) -> None:
    event = {"trigger": "event", "event_type": "camera_event", "event_data": {"device_id": OLD}}
    other = {"trigger": "event", "event_type": "other"}
    action = {"action": "test.record", "target": {"device_id": OLD}}
    log = {"action": "test.log"}
    hass.services.async_register("test", "record", lambda _call: None)
    hass.services.async_register("test", "log", lambda _call: None)
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {"id": "1", "alias": "Records", "triggers": [other], "actions": [action]},
                {"id": "2", "alias": "Waits", "triggers": [event], "actions": [log]},
                {"id": "3", "alias": "Both", "triggers": [event], "actions": [action]},
            ]
        },
    )
    await hass.async_block_till_done()


async def test_listed_apart_and_not_broken(hass: HomeAssistant, camera) -> None:
    await _automations(hass)
    # As before 2026.10 too: Home Assistant's own registry may not know the old ID
    with patch.object(broken.Checker, "device_gone", lambda _self, _id: False):
        found = await broken.async_broken_references(hass, [], force=True)
    assert (found["items"], found["count"], broken.cached_count(hass, [])) == ([], 0, 0)
    assert {i["name"] for i in found["split"]} == {"Records", "Both"}
    ref = found["split"][0]["refs"][0]
    assert (ref["type"], ref["id"]) == ("split_device", OLD)
    assert [(d["name"], d["integration"], d["id"]) for d in ref["devices"]] == [
        ("Camera", "cloud", camera[1].id),
        ("Garden camera", "rtsp", camera[0].id),
    ]
    # The event triggers never run again: confirmed checks, with where they are
    waits = {c["source"]: c for c in found["checks"] if c["code"] == "split_event"}
    assert len(waits) == 2
    assert {(c["confidence"], c["path"], len(c["devices"])) for c in waits.values()} == {
        ("confirmed", "triggers[0]", 2)
    }
    assert not [c for c in found["checks"] if c["code"] == "event_device"]


async def test_ignored_ones_are_hidden(hass: HomeAssistant, camera) -> None:
    await _automations(hass)
    with patch.object(broken.Checker, "device_gone", lambda _self, _id: False):
        found = await broken.async_broken_references(hass, [f"automation.records|{OLD}"], force=True)
    assert [i["name"] for i in found["split"]] == ["Both"]
    assert [(h["what"], h["reason"]) for h in found["hidden"]] == [("split_device", "ignored")]


def _stored(entries: list[str]) -> dict:
    """Home Assistant's device registry as saved before 2026.8: one camera for two integrations."""
    return {
        "version": 1,
        "minor_version": 12,
        "key": dr.STORAGE_KEY,
        "data": {
            "devices": [
                {
                    "area_id": None,
                    "config_entries": entries,
                    "config_entries_subentries": {entry: [None] for entry in entries},
                    "configuration_url": None,
                    "connections": [["mac", "aa:bb:cc:dd:ee:ff"]],
                    "created_at": "2025-01-01T00:00:00+00:00",
                    "disabled_by": None,
                    "entry_type": None,
                    "hw_version": None,
                    "id": OLD,
                    "identifiers": [["rtsp", "1"], ["cloud", "1"]],
                    "labels": [],
                    "manufacturer": None,
                    "model": None,
                    "model_id": None,
                    "modified_at": "2025-01-01T00:00:00+00:00",
                    "name_by_user": None,
                    "name": "Garden camera",
                    "primary_config_entry": entries[0],
                    "serial_number": None,
                    "sw_version": None,
                    "via_device_id": None,
                }
            ],
            "deleted_devices": [],
        },
    }


@pytest.mark.skipif(
    not hasattr(dr.DeviceRegistry, "async_get_devices_for_composite_device_id"),
    reason="Home Assistant does not split the devices yet",
)
@pytest.mark.parametrize("load_registries", [False])
async def test_with_the_migration_of_home_assistant_itself(hass: HomeAssistant, hass_storage: dict) -> None:
    entries = [MockConfigEntry(domain=domain) for domain in ("rtsp", "cloud")]
    for entry in entries:
        entry.add_to_hass(hass)
    hass_storage[dr.STORAGE_KEY] = _stored([e.entry_id for e in entries])
    dr.async_setup(hass)
    await asyncio.gather(*(registry.async_load(hass) for registry in (ar, dr, er, fr, ir, lr)))
    registry = dr.async_get(hass)
    new = split_devices(registry, OLD)
    assert len(new) == 2 and OLD not in {d.id for d in new}
    assert split_devices(registry, new[0].id) == []

    button = er.async_get(hass).async_get_or_create(
        "button",
        "cloud",
        "1",
        config_entry=entries[1],
        device_id=next(d.id for d in new if d.config_entry_id == entries[1].entry_id),
    )
    other = registry.async_get_or_create(config_entry_id=entries[0].entry_id, identifiers={("rtsp", "2")}, name="Door")
    light = er.async_get(hass).async_get_or_create("light", "rtsp", "2", config_entry=entries[0], device_id=other.id)
    await _automations(hass)
    raw = {
        "conditions": [
            {"condition": "device", "domain": "button", "device_id": OLD, "entity_id": button.entity_id, "type": "x"},
            {"condition": "device", "domain": "light", "device_id": OLD, "entity_id": light.entity_id, "type": "x"},
        ]
    }
    audit = checks.Audit(hass, broken.Checker(hass), None)
    for where, node in checks.walk_paths(raw):
        audit.path = where
        audit.device_parts(node)
    # Its own entity is fine, another device's is not
    assert [(r["code"], r["id"]) for r in audit.rows.values()] == [("device_entity", light.entity_id)]

    found = await broken.async_broken_references(hass, [], force=True)
    assert (found["items"], found["count"]) == ([], 0)
    assert {i["name"] for i in found["split"]} == {"Records", "Both"}
    assert {d["integration"] for d in found["split"][0]["refs"][0]["devices"]} == {"rtsp", "cloud"}
    assert {c["code"] for c in found["checks"] if c["id"] == OLD} == {"split_event"}

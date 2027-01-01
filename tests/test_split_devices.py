"""The old IDs of the devices Home Assistant split: listed apart from what is broken, an event trigger excepted."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.orphans import broken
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

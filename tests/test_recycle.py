"""Cleanup's recycle bin: removals kept, restored with their settings, emptied, expired, turned off."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.system_hub.const import DOMAIN
from custom_components.system_hub.orphans.recycle import FAIL_NO_ENTRY, FAIL_TAKEN

from .test_orphans import RESTORED, _entity, _integration, _scan, _setup


def _scanner(hass: HomeAssistant):
    return hass.config_entries.async_entries(DOMAIN)[0].runtime_data.orphans


async def _client(hass: HomeAssistant, hass_ws_client, **options):
    assert await async_setup_component(hass, "frontend", {})
    await _setup(hass, **options)
    return await hass_ws_client(hass)


async def _ws(client, **msg):
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def test_removed_entity_is_kept_and_restored_with_its_settings(hass: HomeAssistant, hass_ws_client) -> None:
    acme = _integration(hass, "acme")
    kitchen = ar.async_get(hass).async_create("Kitchen")
    label = lr.async_get(hass).async_create("Spare")
    old = _entity(hass, "acme", "old_lamp", STATE_UNAVAILABLE, acme, attributes=RESTORED)
    registry = er.async_get(hass)
    registry.async_update_entity(old, name="Old lamp", icon="mdi:lamp", area_id=kitchen.id, labels={label.label_id})
    client = await _client(hass, hass_ws_client)
    await _scan(hass)

    await hass.services.async_call(DOMAIN, "orphans_remove", {"entities": [old]}, blocking=True)
    await hass.async_block_till_done()
    assert registry.async_get(old) is None

    result = (await _ws(client, type="system_hub/recycle_bin"))["result"]
    assert result["days"] == 30
    [item] = result["items"]
    assert item["kind"] == "entity"
    assert item["entity_id"] == old
    assert item["name"] == "Old lamp"
    state = (await _ws(client, type="system_hub/state"))["result"]
    assert state["orphans"]["recycle"] == 1

    result = (await _ws(client, type="system_hub/recycle_restore", ids=[item["id"]]))["result"]
    assert result["failed"] == []
    assert result["restored"] == [{"id": item["id"], "entity_id": old}]
    assert result["items"] == []
    entry = registry.async_get(old)
    assert entry is not None
    assert entry.name == "Old lamp"
    assert entry.icon == "mdi:lamp"
    assert entry.area_id == kitchen.id
    assert entry.labels == {label.label_id}
    assert entry.config_entry_id == acme.entry_id

    # Restored twice: it is no longer in the bin
    result = (await _ws(client, type="system_hub/recycle_restore", ids=[item["id"]]))["result"]
    assert result["failed"] == [{"id": item["id"], "reason": "not_in_bin"}]


async def test_restore_refuses_an_entity_registered_again(hass: HomeAssistant) -> None:
    acme = _integration(hass, "acme")
    old = _entity(hass, "acme", "old", STATE_UNAVAILABLE, acme, attributes=RESTORED)
    await _setup(hass)
    await _scan(hass)
    scanner = _scanner(hass)
    scanner.async_remove([old])
    await hass.async_block_till_done()
    # The integration created it again since
    er.async_get(hass).async_get_or_create("sensor", "acme", "old", config_entry=acme)
    [item] = scanner.bin.items
    restored, failed = scanner.bin.async_restore([item["id"]])
    assert restored == []
    assert failed == [{"id": item["id"], "reason": FAIL_TAKEN}]
    assert len(scanner.bin.items) == 1


async def test_device_with_identifiers_of_mixed_types_is_kept_and_restored(hass: HomeAssistant) -> None:
    acme = _integration(hass, "acme")
    devices = dr.async_get(hass)
    identifiers = {("acme", "hub", 1, 48, 1), ("acme", 7), ("acme", "hub", "a")}
    device = devices.async_get_or_create(config_entry_id=acme.entry_id, identifiers=identifiers, name="Hub")
    await _setup(hass)
    scanner = _scanner(hass)
    scanner.bin.async_keep_device(device, [])
    [item] = scanner.bin.items
    devices.async_remove_device(device.id)
    await hass.async_block_till_done()
    [done], failed = scanner.bin.async_restore([item["id"]])
    assert failed == []
    assert devices.async_get(done["device_id"]).identifiers == identifiers


async def test_orphan_device_needs_an_entry_to_come_back(hass: HomeAssistant) -> None:
    acme = _integration(hass, "acme")
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(config_entry_id=acme.entry_id, identifiers={("acme", "hub")}, name="Hub")
    _entity(hass, "acme", "hub_temp", STATE_UNAVAILABLE, acme, attributes=RESTORED, device_id=device.id)
    await _setup(hass)
    scanner = _scanner(hass)
    # Kept by hand, as a removal does: the bin copies the device and its entities
    on_device = er.async_entries_for_device(er.async_get(hass), device.id, include_disabled_entities=True)
    scanner.bin.async_keep_device(device, on_device)
    [item] = scanner.bin.items
    assert item["kind"] == "device"
    assert len(item["entities"]) == 1
    devices.async_remove_device(device.id)
    await hass.async_block_till_done()
    # Its config entry still exists: back with its entity
    restored, failed = scanner.bin.async_restore([item["id"]])
    assert failed == []
    [done] = restored
    assert devices.async_get(done["device_id"]).name == "Hub"
    assert done["entities"] == ["sensor.hub_temp"]

    # Once its entry is gone, it cannot come back
    device = devices.async_get(done["device_id"])
    scanner.bin.async_keep_device(device, [])
    [item] = scanner.bin.items
    devices.async_remove_device(device.id)
    await hass.config_entries.async_remove(acme.entry_id)
    await hass.async_block_till_done()
    restored, failed = scanner.bin.async_restore([item["id"]])
    assert restored == []
    assert failed == [{"id": item["id"], "reason": FAIL_NO_ENTRY}]


async def test_empty_and_expire(hass: HomeAssistant, hass_ws_client, freezer: FrozenDateTimeFactory) -> None:
    acme = _integration(hass, "acme")
    a = _entity(hass, "acme", "a", STATE_UNAVAILABLE, acme, attributes=RESTORED)
    b = _entity(hass, "acme", "b", STATE_UNAVAILABLE, acme, attributes=RESTORED)
    c = _entity(hass, "acme", "c", STATE_UNAVAILABLE, acme, attributes=RESTORED)
    client = await _client(hass, hass_ws_client, recycle_days=2)
    await _scan(hass)
    _scanner(hass).async_remove([a, b, c])
    await hass.async_block_till_done()
    items = (await _ws(client, type="system_hub/recycle_bin"))["result"]["items"]
    assert len(items) == 3
    result = (await _ws(client, type="system_hub/recycle_empty", ids=[items[0]["id"]]))["result"]
    assert result["emptied"] == 1
    assert len(result["items"]) == 2
    # An empty list empties nothing: only no IDs at all empties the bin
    result = (await _ws(client, type="system_hub/recycle_empty", ids=[]))["result"]
    assert result["emptied"] == 0
    assert len(result["items"]) == 2

    # Past its days, an item goes at the next hourly check
    freezer.tick(timedelta(days=2, hours=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _scanner(hass).bin.items == []

    result = (await _ws(client, type="system_hub/recycle_empty"))["result"]
    assert result["emptied"] == 0


async def test_bin_turned_off(hass: HomeAssistant) -> None:
    acme = _integration(hass, "acme")
    a = _entity(hass, "acme", "a", STATE_UNAVAILABLE, acme, attributes=RESTORED)
    await _setup(hass, recycle_days=0)
    await _scan(hass)
    scanner = _scanner(hass)
    assert not scanner.bin.enabled
    scanner.async_remove([a])
    assert scanner.bin.items == []

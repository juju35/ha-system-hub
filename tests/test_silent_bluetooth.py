"""Silent devices module, Bluetooth network view: the scanners and who hears each Bluetooth device of the registry."""

from __future__ import annotations

import sys
from datetime import timedelta
from types import ModuleType, SimpleNamespace

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.silent.bluetooth import bluetooth_state

NOW = 1000.0


class _Scanner:
    """A scanner as Home Assistant's Bluetooth manager gives it: what it heard, when, and its connection slots."""

    def __init__(self, source, name, kind, heard, slots=None, mode="active"):
        self.source = source
        self.name = name
        self.adapter = "hci0" if kind != "remote" else name
        self.connectable = True
        self.scanning = True
        self.current_mode = SimpleNamespace(value=mode)
        self.requested_mode = None
        self.details = SimpleNamespace(scanner_type=SimpleNamespace(value=kind))
        self._heard = heard
        self._slots = slots

    @property
    def discovered_device_timestamps(self):
        return {address: stamp for address, (stamp, _rssi) in self._heard.items()}

    def get_discovered_device_advertisement_data(self, address):
        if address not in self._heard:
            return None
        return None, SimpleNamespace(rssi=self._heard[address][1])

    def get_allocations(self):
        return self._slots


def _device(hass: HomeAssistant, name: str, connections: set[tuple[str, str]]) -> str:
    owner = MockConfigEntry(domain="xiaomi_ble")
    owner.add_to_hass(hass)
    return dr.async_get(hass).async_get_or_create(config_entry_id=owner.entry_id, connections=connections, name=name).id


@pytest.fixture
def scanners(monkeypatch: pytest.MonkeyPatch) -> list[_Scanner]:
    """Home Assistant's adapter and a proxy; a thermometer both hear, a tag only the proxy hears, two strangers."""
    local = _Scanner("00:00:00:00:00:A0", "hci0 (00:00:00:00:00:A0)", "usb", {"CC:00:00:00:00:01": (NOW - 5, -61)})
    proxy = _Scanner(
        "AA:AA:AA:AA:AA:01",
        "living-room-proxy",
        "remote",
        {"CC:00:00:00:00:01": (NOW - 3, -78), "CC:00:00:00:00:02": (NOW - 600, -88)},
        slots=SimpleNamespace(slots=3, free=2, allocated=["cc:00:00:00:00:02"]),
        mode="passive",
    )
    last = {
        "CC:00:00:00:00:01": SimpleNamespace(source="00:00:00:00:00:A0", rssi=-61, time=NOW - 10),
        "CC:00:00:00:00:02": SimpleNamespace(source="AA:AA:AA:AA:AA:01", rssi=-88, time=NOW - 600),
    }
    heard = [
        SimpleNamespace(address=a)
        for a in ("CC:00:00:00:00:01", "CC:00:00:00:00:02", "DE:AD:00:00:00:01", "DE:AD:00:00:00:02")
    ]
    # Home Assistant's Bluetooth integration and its clock, faked: the real ones need the system's Bluetooth stack
    fake = ModuleType("homeassistant.components.bluetooth")
    fake.async_current_scanners = lambda hass: [local, proxy]
    fake.async_last_service_info = lambda hass, address, connectable=True: last.get(address)
    fake.async_discovered_service_info = lambda hass, connectable=True: heard
    fake.async_address_present = lambda hass, address, connectable=True: address == "CC:00:00:00:00:01"
    clock = ModuleType("bluetooth_data_tools")
    clock.monotonic_time_coarse = lambda: NOW
    import homeassistant.components as components  # noqa: PLC0415

    monkeypatch.setitem(sys.modules, "homeassistant.components.bluetooth", fake)
    monkeypatch.setitem(sys.modules, "bluetooth_data_tools", clock)
    monkeypatch.setattr(components, "bluetooth", fake, raising=False)
    return [local, proxy]


async def test_scanners_and_who_hears_whom(hass: HomeAssistant, scanners: list[_Scanner], freezer) -> None:
    hass.config.components.add("bluetooth")
    thermo = _device(hass, "Thermometer", {(dr.CONNECTION_BLUETOOTH, "cc:00:00:00:00:01")})
    _device(hass, "Tag", {(dr.CONNECTION_BLUETOOTH, "CC:00:00:00:00:02")})
    # The proxy's own device is a scanner, not a Bluetooth device; a Zigbee device is neither
    _device(
        hass,
        "Proxy",
        {(dr.CONNECTION_BLUETOOTH, "aa:aa:aa:aa:aa:01"), (dr.CONNECTION_NETWORK_MAC, "11:11:11:11:11:11")},
    )
    _device(hass, "Plug", {(dr.CONNECTION_ZIGBEE, "00:11:22:33:44:55:66:77")})
    state = bluetooth_state(hass)
    assert state["available"] is True
    by_source = {s["source"]: s for s in state["scanners"]}
    assert by_source["00:00:00:00:00:A0"]["scanner_type"] == "usb"
    assert by_source["AA:AA:AA:AA:AA:01"] | {"name": None} == {
        "source": "AA:AA:AA:AA:AA:01",
        "name": None,
        "adapter": "living-room-proxy",
        "scanner_type": "remote",
        "connectable": True,
        "mode": "passive",
        "slots": 3,
        "free": 2,
        "allocated": ["CC:00:00:00:00:02"],
        "online": True,
    }
    devices = {d["address"]: d for d in state["devices"]}
    assert set(devices) == {"CC:00:00:00:00:01", "CC:00:00:00:00:02"}
    first = devices["CC:00:00:00:00:01"]
    assert (first["source"], first["rssi"]) == ("00:00:00:00:00:A0", -61)
    # Every scanner that heard it, the strongest first
    assert [(h["source"], h["rssi"]) for h in first["hears"]] == [
        ("00:00:00:00:00:A0", -61),
        ("AA:AA:AA:AA:AA:01", -78),
    ]
    assert devices["CC:00:00:00:00:02"]["hears"][0]["source"] == "AA:AA:AA:AA:AA:01"
    assert first["last_seen"] > devices["CC:00:00:00:00:02"]["last_seen"]
    # Home Assistant's own verdict; the time, the latest any scanner heard it at (the proxy, after the adapter's)
    assert (first["present"], devices["CC:00:00:00:00:02"]["present"]) == (True, False)
    assert first["last_seen"] == (dt_util.utcnow() - timedelta(seconds=3)).isoformat()
    # The two strangers: only counted
    assert state["unknown"] == 2
    assert thermo


async def test_without_bluetooth(hass: HomeAssistant) -> None:
    assert bluetooth_state(hass) == {"available": False, "scanners": [], "devices": [], "unknown": 0}


async def test_command(hass: HomeAssistant, hass_ws_client, scanners: list[_Scanner]) -> None:
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["silent"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.config.components.add("bluetooth")
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/silent_bluetooth"})
    result = (await client.receive_json())["result"]
    assert [s["source"] for s in result["scanners"]] == ["00:00:00:00:00:A0", "AA:AA:AA:AA:AA:01"]


async def test_silent_list_follows_bluetooth_devices(hass: HomeAssistant, scanners: list[_Scanner], freezer) -> None:
    """Bluetooth chosen: a Bluetooth device is followed whatever its integration, silent once no more present."""
    from homeassistant.helpers import entity_registry as er  # noqa: PLC0415

    from custom_components.system_hub.silent import silent_state  # noqa: PLC0415

    hass.config.components.add("bluetooth")
    registry = er.async_get(hass)
    ids = {}
    for name, mac in (("Thermometer", "cc:00:00:00:00:01"), ("Tag", "cc:00:00:00:00:02")):
        ids[name] = _device(hass, name, {(dr.CONNECTION_BLUETOOTH, mac)})
        entity = registry.async_get_or_create("sensor", "xiaomi_ble", f"{name}_t", device_id=ids[name])
        hass.states.async_set(entity.entity_id, "21")
    # Its reading unchanged for two days: still present for Home Assistant, so heard (and its last RSSI kept)
    freezer.tick(timedelta(days=2))
    state = silent_state(hass, None)
    assert state["integrations"] == ["bluetooth"]
    assert state["bluetooth"] is True
    assert state["tracked"] == 2
    rows = {r["name"]: r for r in state["devices"]}
    assert set(rows) == {"Tag"}
    # The tag, no longer present for Home Assistant but heard 10 minutes ago: not silent, listed for its weak signal
    assert not rows["Tag"]["silent"] and rows["Tag"]["integration"] == "bluetooth"
    assert rows["Tag"]["signal"] == {"kind": "rssi", "value": -88, "weak": True}
    # Not heard for three days (over the 24 hours set): silent
    proxy = scanners[1]
    proxy._heard["CC:00:00:00:00:02"] = (NOW - 3 * 86400, -88)
    fake = sys.modules["homeassistant.components.bluetooth"]
    fake.async_last_service_info = lambda hass, address, connectable=True: None
    freezer.tick(timedelta(days=1))
    rows = {r["name"]: r for r in silent_state(hass, None)["devices"]}
    assert rows["Tag"]["silent"]
    # Still present for Home Assistant: never silent, however long since it was heard
    assert "Thermometer" not in rows
    # Bluetooth left out of the integrations followed: neither is followed
    assert silent_state(hass, {"integrations": ["zha"]})["tracked"] == 0


async def test_silent_list_leaves_scanners_out(hass: HomeAssistant, scanners: list[_Scanner], freezer) -> None:
    """A proxy's device holding its Bluetooth address, its own integration not followed: a scanner, never silent."""
    from homeassistant.helpers import entity_registry as er  # noqa: PLC0415

    from custom_components.system_hub.silent import silent_state  # noqa: PLC0415

    hass.config.components.add("bluetooth")
    registry = er.async_get(hass)
    proxy = _device(
        hass,
        "Proxy",
        {(dr.CONNECTION_BLUETOOTH, "aa:aa:aa:aa:aa:01"), (dr.CONNECTION_NETWORK_MAC, "11:11:11:11:11:11")},
    )
    entity = registry.async_get_or_create("sensor", "esphome", "proxy_uptime", device_id=proxy)
    hass.states.async_set(entity.entity_id, "3600")
    # An adapter offline, known by its entry only, with a device and an entity of its own
    MockConfigEntry(domain="bluetooth", unique_id="00:00:00:00:00:B0").add_to_hass(hass)
    adapter = _device(hass, "Spare adapter", {(dr.CONNECTION_BLUETOOTH, "00:00:00:00:00:b0")})
    entity = registry.async_get_or_create("sensor", "xiaomi_ble", "adapter_t", device_id=adapter)
    hass.states.async_set(entity.entity_id, "1")
    freezer.tick(timedelta(days=2))
    state = silent_state(hass, {"integrations": ["bluetooth"]})
    assert state["tracked"] == 0
    assert state["devices"] == []

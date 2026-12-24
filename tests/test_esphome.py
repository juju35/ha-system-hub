"""ESPHome view of the Silent devices tab: the nodes, their state, what is worth a look, and how their API is
protected (Security tab)."""

from __future__ import annotations

import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import house
from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.silent import silent_state
from custom_components.system_hub.silent.esphome import _compiled, esphome_api, esphome_state
from custom_components.system_hub.silent.firmware import firmware_state

DASHBOARD = "custom_components.system_hub.silent.esphome._dashboard"


@pytest.fixture
def nodes(hass: HomeAssistant):
    """Adds ESPHome nodes; their entries are marked not loaded at the end, there is nothing to unload."""
    entries = []

    def add(name: str, *, available: bool = True, data: dict | None = None, proxy=None, **info) -> MockConfigEntry:
        entry = MockConfigEntry(domain="esphome", title=name, data=data or {"noise_psk": "k3y"})
        entry.add_to_hass(hass)
        entry.mock_state(hass, ConfigEntryState.LOADED)
        described = {"name": name, "esphome_version": "2026.12.1", "has_deep_sleep": False, **info}
        entry.runtime_data = SimpleNamespace(
            available=available, device_info=SimpleNamespace(**described), api_version=None, bluetooth_device=proxy
        )
        mac = f"aa:bb:cc:00:00:{len(entries):02x}"
        dr.async_get(hass).async_get_or_create(
            config_entry_id=entry.entry_id,
            connections={(dr.CONNECTION_NETWORK_MAC, mac)},
            name=name,
            manufacturer="Espressif",
            model="esp32dev",
        )
        entries.append(entry)
        return entry

    yield add
    for entry in entries:
        entry.mock_state(hass, ConfigEntryState.NOT_LOADED)


def _entity(hass, entry, domain, key, state, attrs=None, device_class=None, **more):
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    item = er.async_get(hass).async_get_or_create(
        domain,
        "esphome",
        f"{entry.title}_{key}",
        suggested_object_id=f"{entry.title}_{key}",
        device_id=device.id,
        config_entry=entry,
        original_device_class=device_class,
        **more,
    )
    hass.states.async_set(item.entity_id, state, attrs or {})
    return device.id


def _by_name(state):
    return {n["name"]: n for n in state["nodes"]}


async def test_nodes(hass: HomeAssistant, nodes, freezer: FrozenDateTimeFactory) -> None:
    proxy = nodes(
        "proxy",
        bluetooth_proxy_feature_flags=3,
        compilation_time="Dec 12 2026, 10:12:13",
        project_name="acme.proxy",
        project_version="1.2",
        devices=[1, 2],
        proxy=SimpleNamespace(ble_connections_free=0, ble_connections_limit=3),
    )
    _entity(hass, proxy, "sensor", "wifi", "-84", {"unit_of_measurement": "dBm"}, "signal_strength")
    _entity(hass, proxy, "sensor", "uptime", "2", {"unit_of_measurement": "h"}, "duration")
    nodes("gone", available=False, esphome_version="2026.9.1")
    state = esphome_state(hass, {})
    assert [n["name"] for n in state["nodes"]] == ["gone", "proxy"]
    assert state["builder"] is None
    row = _by_name(state)["proxy"]
    assert row["state"] == "online"
    assert row["roles"] == ["bluetooth"]
    assert row["slots"] == {"used": 3, "total": 3}
    assert row["signal"] == {"kind": "rssi", "value": -84, "weak": True}
    assert row["hardware"] == "Espressif esp32dev"
    assert row["project"] == "acme.proxy 1.2"
    assert row["compiled"] == "2026-12-12T10:12:13"
    assert row["sub_devices"] == 2
    assert row["configured"] is None
    started = hass.states.get("sensor.proxy_uptime").last_updated - timedelta(hours=2)
    assert row["up_since"] == started.isoformat()
    gone = _by_name(state)["gone"]
    assert (gone["state"], gone["signal"], gone["slots"]) == ("offline", None, None)
    # Its key never leaves Home Assistant
    assert "k3y" not in json.dumps(state)


async def test_deep_sleep_powered_off_and_ignored(hass: HomeAssistant, nodes, freezer: FrozenDateTimeFactory) -> None:
    sleeper = nodes("sleeper", available=False, has_deep_sleep=True)
    device_id = _entity(hass, sleeper, "sensor", "temperature", "unavailable", None, "temperature")
    unplugged = nodes("unplugged", available=False)
    plug_id = _entity(hass, unplugged, "sensor", "power", "unavailable")
    powered = {plug_id: {"name": "Plug"}}
    found = _by_name(esphome_state(hass, {"ignored_devices": [device_id]}, powered))
    assert found["sleeper"]["state"] == "asleep" and found["sleeper"]["ignored"]
    assert found["unplugged"]["state"] == "powered_off"
    assert "sleeper" not in {r["name"] for r in silent_state(hass, {}, powered)["devices"]}
    # Not heard within the hours set: offline here, silent in the list
    freezer.tick(timedelta(hours=25))
    assert _by_name(esphome_state(hass, {}))["sleeper"]["state"] == "offline"
    assert "sleeper" in {r["name"] for r in silent_state(hass, {}, powered)["devices"] if r["silent"]}


async def test_updates_and_device_builder(hass: HomeAssistant, nodes) -> None:
    late = nodes("late", esphome_version="2026.10.2")
    _entity(hass, late, "update", "fw", "on", {"installed_version": "2026.10.2", "latest_version": "2026.12.1"})
    skipped = nodes("skipped", esphome_version="2026.10.2")
    _entity(hass, skipped, "update", "fw", "off", {"installed_version": "2026.10.2", "latest_version": "2026.12.1"})
    nodes("offline", available=False, esphome_version="2026.9.1")
    nodes("foreign")
    built = {n: {"current_version": "2026.12.1"} for n in ("late", "skipped", "offline")}
    with patch(DASHBOARD, return_value=SimpleNamespace(data=built, last_update_success=True)):
        state = esphome_state(hass, {})
    assert state["builder"] == {"available": True, "version": "2026.12.1"}
    found = _by_name(state)
    assert found["late"]["update"]["latest"] == "2026.12.1"
    # A version skipped in Home Assistant is not offered again here
    assert found["skipped"]["update"] is None
    # Offline: compared with Device Builder's version
    assert found["offline"]["update"] == {"entity_id": None, "installed": "2026.9.1", "latest": "2026.12.1"}
    assert found["foreign"]["configured"] is False and not found["foreign"]["updatable"]
    with patch(DASHBOARD, return_value=SimpleNamespace(data=None, last_update_success=False)):
        state = esphome_state(hass, {})
    assert state["builder"] == {"available": False, "version": None}
    # Nothing known of the configurations: none is said to be missing
    assert all(n["configured"] is None for n in state["nodes"])


async def test_own_connectivity_sensor(hass: HomeAssistant, nodes) -> None:
    """A connected node watching a router that is down is neither silent nor unreachable."""
    watcher = nodes("watcher")
    _entity(hass, watcher, "binary_sensor", "router", "off", None, "connectivity")
    assert silent_state(hass, {})["devices"] == []
    [row] = house.async_house(hass)["no_area"]
    assert row["status"] != "unreachable"
    watcher.runtime_data.available = False
    assert silent_state(hass, {})["devices"][0]["silent"]


async def test_api_protection(hass: HomeAssistant, nodes) -> None:
    nodes("safe")
    nodes("old", data={"password": "s3cret"})
    nodes("open", data={"host": "10.0.0.2", "password": "", "noise_psk": ""})
    rows = esphome_api(hass)
    assert [(r["name"], r["api"]) for r in rows] == [("open", "plain"), ("old", "password"), ("safe", "encrypted")]
    assert "s3cret" not in json.dumps(rows)


def test_compiled() -> None:
    assert _compiled("2026-12-12 10:12:13 +0100") == "2026-12-12T10:12:13+01:00"
    assert _compiled("Dec  2 2026, 10:12:13") == "2026-12-02T10:12:13"
    assert _compiled("yesterday") == "yesterday"
    assert _compiled("") is None


async def test_command(hass: HomeAssistant, hass_ws_client, nodes) -> None:
    """The panel's command answers with the module on only."""
    nodes("proxy")
    entry = MockConfigEntry(domain=DOMAIN, options={CONF_MODULES: ["silent"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/esphome"})
    answer = await client.receive_json()
    assert [n["name"] for n in answer["result"]["nodes"]] == ["proxy"]


async def test_update_entity_off_by_default(hass: HomeAssistant, nodes) -> None:
    """Home Assistant adds Device Builder's update entity turned off: the update is told, the Firmware view has none."""
    late = nodes("late", esphome_version="2026.9.1")
    _entity(hass, late, "update", "fw", "on", None, None, disabled_by=er.RegistryEntryDisabler.INTEGRATION)
    hass.states.async_remove("update.late_fw")
    built = {"late": {"current_version": "2026.12.1"}}
    with patch(DASHBOARD, return_value=SimpleNamespace(data=built, last_update_success=True)):
        row = _by_name(esphome_state(hass, {}))["late"]
    assert row["update"]["latest"] == "2026.12.1"
    assert not row["installable"]
    assert firmware_state(hass)["updates"] == []


async def test_signal_is_the_nodes_own(hass: HomeAssistant, nodes) -> None:
    """A proxy measures beacons: only its Wi-Fi sensor tells its signal, in the view and in the list."""
    dbm = {"unit_of_measurement": "dBm"}
    proxy = nodes("proxy")
    _entity(hass, proxy, "sensor", "beacon", "-95", dbm, "signal_strength")
    assert _by_name(esphome_state(hass, {}))["proxy"]["signal"] is None
    assert silent_state(hass, {})["devices"] == []
    _entity(hass, proxy, "sensor", "wifi_signal", "-50", dbm, "signal_strength")
    assert _by_name(esphome_state(hass, {}))["proxy"]["signal"]["value"] == -50
    # Named otherwise, its only diagnostic signal is its own
    other = nodes("other")
    _entity(
        hass, other, "sensor", "puissance", "-84", dbm, "signal_strength", entity_category=EntityCategory.DIAGNOSTIC
    )
    assert _by_name(esphome_state(hass, {}))["other"]["signal"]["weak"]


async def test_uptime_whatever_its_name(hass: HomeAssistant, nodes) -> None:
    node = nodes("node")
    grows = {"unit_of_measurement": "s", "state_class": "total_increasing"}
    diagnostic = {"entity_category": EntityCategory.DIAGNOSTIC}
    _entity(hass, node, "sensor", "cycle", "40", {"unit_of_measurement": "s"}, "duration", **diagnostic)
    assert _by_name(esphome_state(hass, {}))["node"]["up_since"] is None
    _entity(hass, node, "sensor", "fonctionnement", "3600", grows, "duration", **diagnostic)
    assert _by_name(esphome_state(hass, {}))["node"]["up_since"]
    # Two that could be it: none is guessed
    _entity(hass, node, "sensor", "pompe", "60", grows, "duration", **diagnostic)
    assert _by_name(esphome_state(hass, {}))["node"]["up_since"] is None


async def test_battery_sleeper_has_the_hours_of_the_list(
    hass: HomeAssistant, nodes, freezer: FrozenDateTimeFactory
) -> None:
    sleeper = nodes("sleeper", available=False, has_deep_sleep=True)
    _entity(hass, sleeper, "sensor", "battery", "unavailable", None, "battery")
    hours = {"battery_hours": 48, "mains_hours": 24}
    freezer.tick(timedelta(hours=30))
    assert _by_name(esphome_state(hass, hours))["sleeper"]["state"] == "asleep"
    assert silent_state(hass, hours)["devices"] == []
    freezer.tick(timedelta(hours=20))
    assert _by_name(esphome_state(hass, hours))["sleeper"]["state"] == "offline"
    assert silent_state(hass, hours)["devices"][0]["silent"]


async def test_sleeper_watching_a_router(hass: HomeAssistant, nodes) -> None:
    sleeper = nodes("sleeper", available=False, has_deep_sleep=True)
    _entity(hass, sleeper, "binary_sensor", "router", "off", None, "connectivity")
    assert _by_name(esphome_state(hass, {}))["sleeper"]["state"] == "asleep"
    assert silent_state(hass, {})["devices"] == []

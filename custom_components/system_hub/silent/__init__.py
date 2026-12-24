"""Silent devices module: the devices of the radio integrations not heard from for a while, and the weak signals.

A device is followed when one of its entities comes from a chosen integration (ZHA, Zigbee2MQTT through MQTT, Z-Wave,
Matter, ESPHome, deCONZ by default). It was last heard when one of its entities last reported a state (the state's
last_reported, which moves even when the value stays the same); with every entity unavailable, since they all went.
It is silent beyond the hours set, one value for the devices on a battery (a battery entity) and one for the others.
Its signal is its LQI (Zigbee, from 0 to 255, weak below 50) or its RSSI (dBm, weak below −80).

With "bluetooth" chosen (by default too), a device with a Bluetooth connection is followed whatever its integration
(Xiaomi BLE, SwitchBot, BTHome…): it was last heard when any scanner last heard it (even an advertisement whose content
did not change) or one of its entities last reported, and it is silent once Home Assistant's Bluetooth integration no
longer counts it present AND it was not heard within the hours set — a sleepy device (a button, a door sensor that
advertises only when used) or one also reached over the network (a mower) drops out of Home Assistant's presence
within minutes without being silent. With no signal entity, its RSSI is its last advertisement's.

An ESPHome device whose API connection is up is heard now, whatever its entities last reported: a Bluetooth proxy may
have nothing but buttons and an update. Without the connection, its entities decide; one that goes to deep sleep is only
silent beyond the hours set.
Nothing is stored: everything is read from the registries and the states when the panel asks. No entities of its own.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from math import isfinite
from typing import Any, Final

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, EntityCategory
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from ..registry_compat import all_devices
from .bluetooth import bluetooth_macs, bluetooth_presence, scanner_sources

CONF_INTEGRATIONS: Final = "integrations"
CONF_BATTERY_HOURS: Final = "battery_hours"
CONF_MAINS_HOURS: Final = "mains_hours"
CONF_IGNORED_DEVICES: Final = "ignored_devices"
# The integrations of devices that talk over a radio and go quiet when they fail
DEFAULT_INTEGRATIONS: Final = ("zha", "mqtt", "zwave_js", "matter", "esphome", "deconz", "bluetooth")
DEFAULT_BATTERY_HOURS: Final = 24
DEFAULT_MAINS_HOURS: Final = 24
# Weak below these
WEAK_LQI: Final = 50
WEAK_RSSI: Final = -80
LQI_KEYS: Final = ("lqi", "linkquality", "link_quality")
_STATUS_SUFFIX: Final = "_status"
_WIFI: Final = re.compile(r"wi[-_ ]?fi|wlan", re.IGNORECASE)


def connectivity_down(hass: HomeAssistant, items: list[er.RegistryEntry]) -> datetime | None:
    """Earliest change timestamp if an integration's own connectivity status sensor says 'off'.

    Not for an ESPHome device whose API connection is up, or down because it sleeps: such a sensor tells of something
    it watches."""
    if esphome_connected(hass, items) or _deep_sleeper(hass, items):
        return None
    earliest: datetime | None = None
    for item in items:
        if item.disabled_by or item.domain != "binary_sensor":
            continue
        if (item.device_class or item.original_device_class) != "connectivity":
            continue
        obj = item.entity_id.split(".", 1)[1]
        if item.platform != "esphome" and obj != "status" and not obj.endswith(_STATUS_SUFFIX):
            continue
        state = hass.states.get(item.entity_id)
        if state is not None and state.state == "off":
            changed = state.last_changed
            earliest = changed if earliest is None else min(earliest, changed)
    return earliest


def esphome_connected(hass: HomeAssistant, items: list[er.RegistryEntry]) -> bool:
    """Whether the ESPHome integration's API connection to the device of these entities is up."""
    for entry_id in {i.config_entry_id for i in items if i.platform == "esphome" and i.config_entry_id}:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            continue
        if getattr(getattr(entry, "runtime_data", None), "available", False) is True:
            return True
    return False


def esphome_sleeps(data: Any) -> bool:
    """Whether an ESPHome device goes to deep sleep, from its entry's runtime data: without a connection is then
    normal, for a while."""
    return bool(getattr(getattr(data, "device_info", None), "has_deep_sleep", False))


def _deep_sleeper(hass: HomeAssistant, items: list[er.RegistryEntry]) -> bool:
    """Whether these entities are those of an ESPHome device that goes to deep sleep."""
    entries = {i.config_entry_id for i in items if i.platform == "esphome" and i.config_entry_id}
    return any(
        entry is not None and entry.state is ConfigEntryState.LOADED and esphome_sleeps(entry.runtime_data)
        for entry in map(hass.config_entries.async_get_entry, entries)
    )


def settings(options: Any) -> dict[str, Any]:
    """The module's settings, with their defaults."""
    options = options if isinstance(options, dict) else {}
    integrations = options.get(CONF_INTEGRATIONS)
    return {
        CONF_INTEGRATIONS: list(integrations)
        if isinstance(integrations, list) and integrations
        else list(DEFAULT_INTEGRATIONS),
        CONF_BATTERY_HOURS: int(options.get(CONF_BATTERY_HOURS) or DEFAULT_BATTERY_HOURS),
        CONF_MAINS_HOURS: int(options.get(CONF_MAINS_HOURS) or DEFAULT_MAINS_HOURS),
        CONF_IGNORED_DEVICES: [str(d) for d in options.get(CONF_IGNORED_DEVICES) or []],
    }


def _number(state: State | None) -> float | None:
    try:
        return float(state.state) if state is not None else None
    except (TypeError, ValueError):
        return None


def _without_foreign_signals(items: list[er.RegistryEntry]) -> list[er.RegistryEntry]:
    """The entities, less the signals an ESPHome device measures of others (a beacon, a LoRa node): kept, its Wi-Fi
    sensor, known by its name, else by being its only diagnostic signal."""
    measured = [
        i
        for i in items
        if i.platform == "esphome"
        and i.domain == "sensor"
        and (i.device_class or i.original_device_class) == "signal_strength"
    ]
    # Not the entity id: it starts with the device's name
    own = [i for i in measured if _WIFI.search(f"{i.original_name or ''} {i.unique_id}")]
    if not own and len(measured) == 1 and measured[0].entity_category is EntityCategory.DIAGNOSTIC:
        own = measured
    return [i for i in items if i.platform != "esphome" or i in own[:1]]


def device_signal(
    hass: HomeAssistant, items: list[er.RegistryEntry], *, details: bool = False
) -> dict[str, Any] | None:
    """The device's LQI, else its RSSI, with whether it is weak."""
    items = _without_foreign_signals(items)
    suffixes = tuple(f"_{k}" for k in LQI_KEYS)
    lqi = [i for i in items if (i.translation_key or "").lower() in LQI_KEYS or i.entity_id.endswith(suffixes)]
    rssi = [i for i in items if (i.device_class or i.original_device_class) == "signal_strength"]
    for kind, found, weak in (("lqi", lqi, WEAK_LQI), ("rssi", rssi, WEAK_RSSI)):
        for item in found:
            state = hass.states.get(item.entity_id)
            if state is None or state.attributes.get("restored"):
                continue
            # A relative signal in dB is not received power in dBm.
            if kind == "rssi" and state.attributes.get("unit_of_measurement") != "dBm":
                continue
            value = _number(state)
            if value is None or not isfinite(value):
                continue
            signal: dict[str, Any] = {"kind": kind, "value": round(value), "weak": value < weak}
            if details:
                signal.update(
                    source=item.entity_id, reported=getattr(state, "last_reported", state.last_updated).isoformat()
                )
            return signal
    return None


def device_battery(hass: HomeAssistant, items: list[er.RegistryEntry]) -> tuple[bool, float | None]:
    """Whether the device runs on a battery (it has a battery entity), and its level."""
    on_battery = False
    for item in items:
        if (item.device_class or item.original_device_class) != "battery":
            continue
        on_battery = True
        if item.domain == "sensor" and (level := _number(hass.states.get(item.entity_id))) is not None:
            return True, level
    return on_battery, None


def _last_heard(states: list[State]) -> tuple[datetime, bool]:
    """When the device was last heard, and whether every entity is unavailable (then: since when)."""
    alive = [s for s in states if s.state != STATE_UNAVAILABLE]
    if alive:
        return max(getattr(s, "last_reported", s.last_updated) for s in alive), False
    return max(s.last_changed for s in states), True


def silent_state(hass: HomeAssistant, options: Any, powered: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """The silent devices and the weak signals (silent first, the longest silent first), and the counts.

    `powered`: the devices powered off on purpose (their plug off, see powered.py), by device id. They are not silent:
    listed after the others with their plug, counted apart.
    """
    chosen = settings(options)
    powered = powered or {}
    integrations = set(chosen[CONF_INTEGRATIONS])
    ignored = set(chosen[CONF_IGNORED_DEVICES])
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    areas = ar.async_get(hass)
    # The Bluetooth devices, whatever their integration, when Bluetooth is chosen: device id → its addresses. A
    # scanner's own device (an adapter, a proxy) is left out: it never advertises, so Home Assistant never counts it
    # present
    bt_macs: dict[str, list[str]] = {}
    if "bluetooth" in integrations:
        scanners = scanner_sources(hass)
        bt_macs = {
            d.id: macs
            for d in all_devices(devices)
            if (macs := bluetooth_macs(d)) and not any(m in scanners for m in macs)
        }
    presence = bluetooth_presence(hass) if bt_macs else None
    by_device: dict[str, list[er.RegistryEntry]] = {}
    for item in entities.entities.values():
        if item.device_id and (item.platform in integrations or item.device_id in bt_macs) and not item.disabled_by:
            by_device.setdefault(item.device_id, []).append(item)
    now = dt_util.utcnow()
    rows = []
    tracked = 0
    ignored_count = 0
    powered_count = 0
    seen_integrations: set[str] = set()
    for device_id, items in by_device.items():
        device = devices.async_get(device_id)
        if device is None or device.disabled_by:
            continue
        if device_id in ignored:
            ignored_count += 1
            continue
        states = [s for item in items if (s := hass.states.get(item.entity_id)) is not None]
        if not states:
            continue
        tracked += 1
        chosen_items = [i for i in items if i.platform in integrations]
        integration = chosen_items[0].platform if chosen_items else "bluetooth"
        seen_integrations.add(integration)
        last, unavailable = _last_heard(states)
        if (conn_down := connectivity_down(hass, items)) is not None:
            unavailable = True
            last = min(last, conn_down)
        elif esphome_connected(hass, chosen_items):
            last, unavailable = now, False
        elif unavailable and _deep_sleeper(hass, chosen_items):
            # Asleep: silent once not heard within the hours set, not as soon as its entities are unavailable
            unavailable = False
        on_battery, level = device_battery(hass, items)
        # On a plug switched off on purpose: listed apart, never silent
        plug = powered.get(device_id)
        powered_count += plug is not None
        hours = chosen[CONF_BATTERY_HOURS] if on_battery else chosen[CONF_MAINS_HOURS]
        silent = unavailable or now - last > timedelta(hours=hours)
        signal = device_signal(hass, items)
        if presence is not None and device_id in bt_macs and integration == "bluetooth":
            # Bluetooth: Home Assistant's own verdict, the latest time a scanner heard it, its last RSSI
            present, heard, rssi = presence(bt_macs[device_id])
            if heard is not None:
                last, unavailable = max(last, heard), False
            # Absent for Home Assistant is not enough: a device that advertises rarely, or that is reached over the
            # network too, counts as silent only once nothing was heard from it within the hours set
            silent = not present and (unavailable or now - last > timedelta(hours=hours))
            if signal is None and rssi is not None:
                signal = {"kind": "rssi", "value": round(rssi), "weak": rssi < WEAK_RSSI}
        if plug is not None:
            silent, signal = False, None
        elif not silent and not (signal and signal["weak"]):
            continue
        area = areas.async_get_area(device.area_id) if device.area_id else None
        rows.append(
            ({"powered_off": plug} if plug is not None else {})
            | {
                "device_id": device_id,
                "name": device.name_by_user or device.name or device_id,
                "area": area.name if area else None,
                "integration": integration,
                "last_heard": last.isoformat(),
                "unavailable": unavailable,
                "silent": silent,
                "battery": on_battery,
                "level": round(level) if level is not None else None,
                "signal": signal,
            }
        )
    # The silent first (the longest first), the weak signals, then the devices powered off on purpose
    rows.sort(key=lambda r: (not r["silent"], "powered_off" in r, r["last_heard"]))
    return {
        "devices": rows,
        "tracked": tracked,
        "ignored": ignored_count,
        "powered_off": powered_count,
        "integrations": sorted(seen_integrations),
        # Bluetooth followed: the list's verdict is the network map's too (a device absent for Home Assistant but heard
        # within the hours set is not silent there either)
        "bluetooth": bool(bt_macs),
        "battery_hours": chosen[CONF_BATTERY_HOURS],
        "mains_hours": chosen[CONF_MAINS_HOURS],
    }

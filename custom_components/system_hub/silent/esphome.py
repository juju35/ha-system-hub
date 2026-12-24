"""Silent devices module, ESPHome view: the nodes, what each one is and whether something is worth a look.

Everything is what Home Assistant already holds, read when the panel asks: the runtime data of the ESPHome entries (the
API connection, the device's own description, the free Bluetooth slots), the entities of each node (its signal, its
uptime, its update) and what the ESPHome integration last read from Device Builder. Nothing is asked from the devices,
nothing is stored. The parts of the ESPHome integration read here are its own, not an API: each is read with care, a
missing one leaves its line out.

A node is online while its API connection is up; asleep when it goes to deep sleep and was heard within the hours set
for the silent devices; offline otherwise.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Final

from awesomeversion import AwesomeVersion, AwesomeVersionException
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import DurationConverter

from . import (
    CONF_BATTERY_HOURS,
    CONF_IGNORED_DEVICES,
    CONF_MAINS_HOURS,
    device_battery,
    device_signal,
    esphome_connected,
    esphome_sleeps,
    settings,
)

_LOGGER = logging.getLogger(__name__)

DOMAIN: Final = "esphome"
CONF_NOISE_PSK: Final = "noise_psk"
CONF_PASSWORD: Final = "password"
# How ESPHome writes when a firmware was compiled, by age of the firmware
_COMPILED: Final = ("%Y-%m-%d %H:%M:%S %z", "%b %d %Y, %H:%M:%S")


def api_security(entry: ConfigEntry) -> str:
    """How Home Assistant talks to a node: encrypted, with a password only (deprecated) or in clear."""
    if entry.data.get(CONF_NOISE_PSK):
        return "encrypted"
    return "password" if entry.data.get(CONF_PASSWORD) else "plain"


def esphome_api(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Each node with how its API is protected, those to look at first (Security tab). Never the key or password."""
    devices = dr.async_get(hass)
    rows = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.disabled_by:
            continue
        device = _main_device(devices, entry)
        rows.append(
            {"device_id": device.id if device else None, "name": _name(device, entry), "api": api_security(entry)}
        )
    order = {"plain": 0, "password": 1, "encrypted": 2}
    return sorted(rows, key=lambda r: (order[r["api"]], r["name"].lower()))


def _main_device(devices: dr.DeviceRegistry, entry: ConfigEntry) -> dr.DeviceEntry | None:
    """The node itself among the devices of its entry: the one with a MAC address (its sub-devices have none)."""
    found = dr.async_entries_for_config_entry(devices, entry.entry_id)
    return next(
        (d for d in found if any(kind == dr.CONNECTION_NETWORK_MAC for kind, _ in d.connections)),
        found[0] if found else None,
    )


def _name(device: dr.DeviceEntry | None, entry: ConfigEntry) -> str:
    return (device.name_by_user or device.name if device else None) or entry.title


def _dashboard(hass: HomeAssistant) -> Any:
    """What the ESPHome integration reads Device Builder with; None without Device Builder."""
    if DOMAIN not in hass.config.components:
        return None
    try:
        from homeassistant.components.esphome.dashboard import async_get_dashboard  # noqa: PLC0415 - only with ESPHome

        return async_get_dashboard(hass)
    except (ImportError, AttributeError, KeyError):
        _LOGGER.debug("Could not read Device Builder's state", exc_info=True)
        return None


def _flags(info: Any, api_version: Any, kind: str) -> int:
    """A feature's flags, the old way of telling them (before API 1.9) included."""
    compat = getattr(info, f"{kind}_feature_flags_compat", None)
    if compat is not None and api_version is not None:
        return int(compat(api_version))
    return int(getattr(info, f"{kind}_feature_flags", 0) or 0)


def _roles(info: Any, api_version: Any) -> list[str]:
    if info is None:
        return []
    found = {
        "bluetooth": _flags(info, api_version, "bluetooth_proxy"),
        "voice": _flags(info, api_version, "voice_assistant"),
        "zwave": getattr(info, "zwave_proxy_feature_flags", 0),
        "serial": getattr(info, "serial_proxies", None),
    }
    return [role for role, value in found.items() if value]


def _slots(data: Any) -> dict[str, int] | None:
    """The Bluetooth connection slots of an active proxy: how many are used."""
    proxy = getattr(data, "bluetooth_device", None)
    total = getattr(proxy, "ble_connections_limit", 0) or 0
    if not total:
        return None
    free = getattr(proxy, "ble_connections_free", 0) or 0
    return {"used": max(0, total - free), "total": total}


def _compiled(value: str | None) -> str | None:
    """When the firmware was compiled, as an ISO date when it can be read, else as the device says it."""
    if not value:
        return None
    text = " ".join(value.split())
    for pattern in _COMPILED:
        try:
            return datetime.strptime(text, pattern).isoformat()
        except ValueError:
            continue
    return text


def _uptime_sensors(hass: HomeAssistant, items: list[er.RegistryEntry]) -> list[er.RegistryEntry]:
    """The node's uptime sensor: the ones named so, else its only diagnostic sensor that can be one, whatever its name
    (a duration that only grows, or a time)."""
    timed = [
        i
        for i in items
        if i.domain == "sensor"
        and i.platform == DOMAIN
        and not i.disabled_by
        and (i.device_class or i.original_device_class) in ("duration", "timestamp")
    ]
    # Not the entity id: it starts with the device's name
    if named := [i for i in timed if "uptime" in f"{i.original_name or ''} {i.unique_id}".lower()]:
        return named
    likely = [
        i
        for i in timed
        if i.entity_category is EntityCategory.DIAGNOSTIC
        and (
            (i.device_class or i.original_device_class) == "timestamp"
            or ((state := hass.states.get(i.entity_id)) and state.attributes.get("state_class") == "total_increasing")
        )
    ]
    return likely if len(likely) == 1 else []


def _up_since(hass: HomeAssistant, items: list[er.RegistryEntry]) -> str | None:
    """Since when the node runs, from its uptime sensor (a duration, or the time it started)."""
    for item in _uptime_sensors(hass, items):
        state = hass.states.get(item.entity_id)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            continue
        if (item.device_class or item.original_device_class) == "timestamp":
            started = dt_util.parse_datetime(state.state)
        else:
            try:
                seconds = DurationConverter.convert(
                    float(state.state), state.attributes.get("unit_of_measurement") or "s", "s"
                )
                started = state.last_updated - timedelta(seconds=seconds)
            except (ValueError, OverflowError, HomeAssistantError):
                # Not a number, or a unit that is no duration
                continue
        if started is not None:
            return started.isoformat()
    return None


def _newer(latest: str | None, installed: str | None) -> bool:
    if not latest or not installed:
        return False
    try:
        return AwesomeVersion(latest) > AwesomeVersion(installed)
    except AwesomeVersionException:
        return False


def _update(hass: HomeAssistant, items: list[er.RegistryEntry]) -> tuple[bool, bool, dict[str, Any] | None]:
    """The node's update entities: whether it has one, whether one says there is nothing to install (up to date, or a
    version skipped), and the update to install."""
    found = [i for i in items if i.domain == "update" and not i.disabled_by]
    states = [(i, s) for i in found if (s := hass.states.get(i.entity_id)) is not None]
    for item, state in states:
        if state.state == "on":
            return (
                True,
                False,
                {
                    "entity_id": item.entity_id,
                    "installed": state.attributes.get("installed_version"),
                    "latest": state.attributes.get("latest_version"),
                },
            )
    return bool(found), any(state.state == "off" for _, state in states), None


def _heard(hass: HomeAssistant, items: list[er.RegistryEntry]) -> datetime | None:
    """When the node was last heard: its entities' last report, or since when they are all unavailable."""
    states = [s for i in items if i.platform == DOMAIN and (s := hass.states.get(i.entity_id)) is not None]
    alive = [s.last_reported for s in states if s.state != STATE_UNAVAILABLE and not s.attributes.get("restored")]
    return max(alive or [s.last_changed for s in states], default=None)


def esphome_state(
    hass: HomeAssistant, options: Any, powered: dict[str, dict[str, Any]] | None = None
) -> dict[str, Any]:
    """The nodes, those to look at first, and Device Builder.

    `powered`: the devices powered off on purpose (their plug off), by device id: never offline.
    """
    chosen = settings(options)
    powered = powered or {}
    ignored = set(chosen[CONF_IGNORED_DEVICES])
    devices, entities, areas = dr.async_get(hass), er.async_get(hass), ar.async_get(hass)
    dashboard = _dashboard(hass)
    configured = getattr(dashboard, "data", None) or {}
    answers = dashboard is not None and bool(getattr(dashboard, "last_update_success", False))
    now = dt_util.utcnow()
    nodes = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.disabled_by:
            continue
        data = getattr(entry, "runtime_data", None) if entry.state is ConfigEntryState.LOADED else None
        info = getattr(data, "device_info", None)
        device = _main_device(devices, entry)
        if device is not None and device.disabled_by:
            continue
        items = er.async_entries_for_config_entry(entities, entry.entry_id)
        # Those of its sub-devices tell nothing of the node itself
        own = [i for i in items if i.device_id == device.id] if device is not None else items
        plug = powered.get(device.id) if device else None
        heard = _heard(hass, items)
        # The hours the list of the silent devices gives it
        hours = chosen[CONF_BATTERY_HOURS if device_battery(hass, own)[0] else CONF_MAINS_HOURS]
        if esphome_connected(hass, items) or getattr(data, "available", False) is True:
            state = "online"
        elif plug is not None:
            state = "powered_off"
        elif esphome_sleeps(data) and (heard is None or now - heard <= timedelta(hours=hours)):
            state = "asleep"
        else:
            state = "offline"
        online = state == "online"
        name = getattr(info, "name", None) or entry.data.get("device_name")
        version = getattr(info, "esphome_version", None) or None
        has_update, settled, update = _update(hass, own)
        built = configured.get(name) if name else None
        # Offline, its update entity says nothing: Device Builder's version is compared here
        if update is None and not settled and built and _newer(built.get("current_version"), version):
            update = {"entity_id": None, "installed": version, "latest": built.get("current_version")}
        signal = device_signal(hass, own) if online else None
        area = areas.async_get_area(device.area_id) if device and device.area_id else None
        nodes.append(
            {
                "entry_id": entry.entry_id,
                "device_id": device.id if device else None,
                "name": _name(device, entry),
                "area": area.name if area else None,
                "state": state,
                "heard": heard.isoformat() if heard else None,
                "ignored": bool(device and device.id in ignored),
                "loaded": data is not None,
                "hardware": " ".join(p for p in (device.manufacturer, device.model) if p) if device else "",
                "version": version,
                "compiled": _compiled(getattr(info, "compilation_time", None)),
                "project": " ".join(
                    p for p in (getattr(info, "project_name", ""), getattr(info, "project_version", "")) if p
                ),
                "roles": _roles(info, getattr(data, "api_version", None)),
                "deep_sleep": esphome_sleeps(data),
                "sub_devices": len(getattr(info, "devices", None) or []),
                "slots": _slots(data) if online else None,
                "signal": signal,
                "up_since": _up_since(hass, own) if online else None,
                "update": update,
                # Its update entity is off by default: without it, the Firmware view has nothing to install
                "installable": has_update,
                "api": api_security(entry),
                # Device Builder: None when it can't be told; missing only counts for a node nothing else updates
                "configured": bool(built) if configured and name else None,
                "updatable": has_update or bool(built),
            }
        )
    order = {"offline": 0, "online": 1, "powered_off": 2, "asleep": 3}
    nodes.sort(key=lambda n: (order[n["state"]], n["name"].lower()))
    return {
        "nodes": nodes,
        "builder": None
        if dashboard is None
        else {
            "available": answers,
            "version": next((d.get("current_version") for d in configured.values() if d.get("current_version")), None),
        },
    }

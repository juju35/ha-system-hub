"""House (Devices → House): the home drawn floor by floor, room by room, each device with what it is and how it does.

Read from the registries (floors, areas, devices, entities) and the states, on demand. A device is:
- **unreachable** when every enabled entity has a live unavailable state;
- **unknown** when there are no usable reports and an outage cannot be confirmed;
- **battery low** when its battery sensor reads 20 % or less, or its battery binary sensor is on;
- a **hub** when other devices connect through it (`via_device`);
- **disabled** when its registry entry says so.
Twins (one physical thing seen by two integrations) are not merged: Home Assistant shows them as two devices.

A device asked for in detail comes with how it connects (its `via_device` chain up to the first device without one),
what uses it — directly, through its entities, or through its area — and what depends on it: the devices that connect
through it (all the way down) and what uses those.
"""

from __future__ import annotations

import re
from typing import Any, Final

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.loader import async_get_loaded_integration

from .const import CONF_HOUSE_ROOMS, DOMAIN, MODULE_BATTERIES, MODULE_ORPHANS, MODULE_SILENT, MODULE_WATCHDOG
from .house_devices import device_details, merge_twins, server_ip, tracker_index, yaml_entities
from .house_network import router_links
from .house_rooms import ROOM_DEFAULT, picked_rooms, room_kind
from .orphans.references import (
    _ref,
    async_dashboards,
    find_dashboard_references,
    find_device_references,
    find_references,
)
from .registry_compat import all_devices, device_attr
from .silent import connectivity_down, device_signal
from .silent.bluetooth import bluetooth_macs, scanner_sources

_PROTOCOLS: Final = {
    "zha": "Zigbee",
    "deconz": "Zigbee",
    "zwave_js": "Z-Wave",
    "matter": "Matter",
    "bluetooth": "Bluetooth",
    "mqtt": "MQTT",
}

BATTERY_LOW: Final = 20
# What a device is, from its entities: the first domain (and device class) found, in this order
KINDS: Final = (
    ("camera", None, "camera"),
    ("lock", None, "lock"),
    ("vacuum", None, "vacuum"),
    ("lawn_mower", None, "mower"),
    ("media_player", "speaker", "speaker"),
    ("media_player", None, "tv"),
    ("climate", None, "thermostat"),
    ("water_heater", None, "water_heater"),
    ("cover", None, "cover"),
    ("light", None, "light"),
    ("fan", None, "fan"),
    ("siren", None, "siren"),
    ("alarm_control_panel", None, "alarm"),
    ("binary_sensor", "moisture", "leak"),
    ("binary_sensor", "smoke", "smoke"),
    ("binary_sensor", "door", "door"),
    ("binary_sensor", "window", "window"),
    ("binary_sensor", "garage_door", "door"),
    ("binary_sensor", "opening", "door"),
    ("binary_sensor", "motion", "motion"),
    ("binary_sensor", "occupancy", "motion"),
    ("binary_sensor", "presence", "motion"),
    ("switch", "outlet", "plug"),
    ("switch", None, "plug"),
    ("sensor", "temperature", "thermometer"),
    ("sensor", "power", "meter"),
    ("sensor", "energy", "meter"),
    ("device_tracker", None, "phone"),
    ("button", None, "button"),
    ("sensor", None, "sensor"),
)


def _kind(entries: list[er.RegistryEntry], hass: HomeAssistant) -> tuple[str, str | None]:
    """What a device is, and the entity that says how it does (the lamp of a light, else its first main one)."""
    found = []
    for entry in entries:
        state = hass.states.get(entry.entity_id)
        device_class = (
            entry.device_class
            or entry.original_device_class
            or (state.attributes.get("device_class") if state else None)
        )
        found.append((entry.domain, device_class, entry))
    for domain, device_class, kind in KINDS:
        mine = [e for d, c, e in found if d == domain and (device_class is None or c == device_class)]
        if mine:
            # A button only says when it was last pressed
            main = next((e for e in mine if e.entity_category is None), mine[0])
            return kind, None if domain == "button" else main.entity_id
    return "device", None


def _ignored(hass: HomeAssistant) -> dict[str, set[str]]:
    """What System Hub's own settings ignore, read from its entry: the integrations and entries whose unavailability
    is not a problem (Cleanup's and the Sentinel's ignored integrations, the Sentinel's ignored entries, the silent
    devices ignored), and the integrations and entities whose batteries are not followed (Batteries')."""
    found: dict[str, set[str]] = {
        key: set() for key in ("domains", "entries", "devices", "battery_domains", "battery_entities")
    }
    entry = next(iter(hass.config_entries.async_entries(DOMAIN)), None)
    if entry is None:
        return found
    options = entry.options

    def part(module: str) -> dict[str, Any]:
        value = options.get(module)
        return value if isinstance(value, dict) else {}

    found["domains"] |= {str(d) for d in part(MODULE_ORPHANS).get("ignored_integrations") or []}
    found["domains"] |= {str(d) for d in part(MODULE_WATCHDOG).get("ignored_integrations") or []}
    found["entries"] |= {str(e) for e in part(MODULE_WATCHDOG).get("ignored_entries") or []}
    found["devices"] |= {str(d) for d in part(MODULE_SILENT).get("ignored_devices") or []}
    batteries = part(MODULE_BATTERIES)
    found["battery_domains"] |= {str(d) for d in batteries.get("ignored_integrations", ["mobile_app"]) or []}
    found["battery_entities"] |= {str(e) for e in batteries.get("ignored_entities") or []}
    return found


def _battery(
    entries: list[er.RegistryEntry], hass: HomeAssistant, ignored: frozenset[str] = frozenset()
) -> tuple[bool, float | None]:
    level: float | None = None
    low = False
    for entry in entries:
        if entry.entity_id in ignored:
            continue
        state = hass.states.get(entry.entity_id)
        if state is None:
            continue
        device_class = entry.device_class or entry.original_device_class or state.attributes.get("device_class")
        if device_class != "battery":
            continue
        if entry.domain == "sensor":
            try:
                value = float(state.state)
            except ValueError:
                continue
            level = value if level is None else min(level, value)
            low = low or value <= BATTERY_LOW
        elif entry.domain == "binary_sensor" and state.state == "on":
            low = True
    return low, level


def _access(hass: HomeAssistant, domain: str) -> str | None:
    """Transport declared by the integration, independent of physical connectivity."""
    try:
        mode = async_get_loaded_integration(hass, domain).iot_class
    except Exception:  # noqa: BLE001 - unloaded integrations have no available manifest
        return None
    if mode in ("local_polling", "local_push"):
        return "local"
    if mode in ("cloud_polling", "cloud_push"):
        return "cloud"
    return None


def _devices(hass: HomeAssistant) -> list[dict[str, Any]]:
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    every = all_devices(devices)
    attachments = router_links(hass, every)
    scanners = scanner_sources(hass)
    tracker_macs, tracker_list = tracker_index(hass)
    entry_map: dict[str, list[str]] = {}
    devices_per_entry: dict[str, int] = {}
    for device in every:
        eids = [device.config_entry_id] if getattr(device, "config_entry_id", None) else list(device.config_entries)
        entry_map[device.id] = eids
        for eid in eids:
            devices_per_entry[eid] = devices_per_entry.get(eid, 0) + 1
    access: dict[str, str | None] = {}
    parents = {d.via_device_id for d in every if d.via_device_id}
    ignored = _ignored(hass)
    found = []
    for device in every:
        if getattr(device, "entry_type", None) == dr.DeviceEntryType.SERVICE:
            continue
        mine = er.async_entries_for_device(entities, device.id, include_disabled_entities=True)
        enabled = [e for e in mine if e.disabled_by is None]
        states = [hass.states.get(e.entity_id) for e in enabled]
        states = [s for s in states if s is not None and not s.attributes.get("restored")]
        conn_down = connectivity_down(hass, enabled)
        all_unavailable = (
            bool(states) and len(states) == len(enabled) and all(s.state == STATE_UNAVAILABLE for s in states)
        )
        unreachable = all_unavailable or conn_down is not None
        entry_ids = entry_map[device.id]
        entry = hass.config_entries.async_get_entry(entry_ids[0]) if entry_ids else None
        domains = {e.domain for e in (hass.config_entries.async_get_entry(i) for i in entry_ids) if e is not None}
        low, level = _battery(enabled, hass, frozenset(ignored["battery_entities"]))
        if domains & ignored["battery_domains"]:
            low = False
        # Unreachable, but System Hub is told to leave its integration, its entry or the device itself alone (the
        # Cleanup's or the Sentinel's ignored integrations, a silent device ignored): drawn apart, not counted
        quiet = bool(
            domains & ignored["domains"] or set(entry_ids) & ignored["entries"] or device.id in ignored["devices"]
        )
        reports = [
            getattr(state, "last_reported", state.last_updated)
            for state in states
            if state.state not in (STATE_UNAVAILABLE, "unknown")
        ]
        status = (
            "disabled"
            if device.disabled_by is not None
            else "ignored"
            if unreachable and quiet
            else "unreachable"
            if unreachable
            else "unknown"
            if not reports
            else "battery"
            if low
            else "hub"
            if device.id in parents
            else "ok"
        )
        area_id = device.area_id
        inferred = False
        if area_id is None:
            # A device without an area, its entities all in one: that area
            areas = {e.area_id for e in enabled if e.area_id}
            area_id = areas.pop() if len(areas) == 1 else None
            inferred = area_id is not None
        for domain in domains:
            if domain not in access:
                access[domain] = _access(hass, domain)
        protocols = {_PROTOCOLS[domain] for domain in domains if domain in _PROTOCOLS}
        attachment = attachments.get(device.id)
        if attachment:
            protocols.add(attachment["protocol"])
        z2m = False
        # Some integrations use more than two elements (ECHONET Lite: five)
        for domain, *rest in device.identifiers:
            if domain != "mqtt" or not rest:
                continue
            identifier = rest[0]
            if re.fullmatch(r"zigbee2mqtt_0x[0-9a-f]+", str(identifier), re.IGNORECASE):
                protocols.add("Zigbee")
                z2m = True
            if re.fullmatch(r"zwavejs2mqtt_0x[0-9a-f]+_node[0-9]+", str(identifier), re.IGNORECASE):
                protocols.add("Z-Wave")
        if any(mac not in scanners for mac in bluetooth_macs(device)):
            protocols.add("Bluetooth")
        manufacturer = device_attr(devices, device, "manufacturer")
        model_name = device_attr(devices, device, "model")
        sw_version = device_attr(devices, device, "sw_version")
        kind, main_entity = _kind(enabled, hass)
        details = device_details(
            hass,
            device,
            enabled,
            domains,
            entry_ids,
            devices_per_entry,
            tracker_macs,
            tracker_list,
            model_name,
        )
        down_since = (
            (conn_down.isoformat() if conn_down is not None else max(s.last_changed for s in states).isoformat())
            if status == "unreachable"
            else None
        )
        found.append(
            {
                "id": device.id,
                "protocols": sorted(protocols),
                "attachment": attachment,
                "access": {domain: access[domain] for domain in sorted(domains) if access[domain]},
                "z2m": z2m,
                "signal": device_signal(hass, enabled, details=True),
                "reported": max(reports).isoformat() if reports else None,
                "down_since": down_since,
                "name": device.name_by_user or device.name or model_name or device.id,
                "manufacturer": manufacturer,
                "model": model_name,
                "sw_version": sw_version,
                "added": details["added"],
                "ip": details["ip"],
                "ip_suggest": details["ip_suggest"],
                "mac": details["mac"],
                "temp": details["temp"],
                "internet_switch": details["internet_switch"],
                "ble_switch": details["ble_switch"],
                "ble": details["ble"],
                "channels": details["channels"],
                "area_id": area_id,
                # Drawn in the area of all its entities, the device itself has none: Put away confirms it
                "area_inferred": inferred,
                "kind": kind,
                # Its state is shown beside its name in the room
                "entity": main_entity,
                "status": status,
                "hub": device.id in parents,
                "battery": level,
                "integration": entry.domain if entry else None,
                "domains": sorted(domains),
                "entities": len(enabled),
                "via": device.via_device_id,
                "_weak": details["weak"],
            }
        )
    docs = hass.data.get(DOMAIN, {}).get("house_docs")
    preferred = docs.preferred_ids() if docs else None
    merged = merge_twins(found, preferred=preferred)
    if docs:
        docs.apply_ip_overrides(merged)
    return merged


def async_house(hass: HomeAssistant, refresh_token_id: str | None = None) -> dict[str, Any]:
    """The floors (top floor first), their areas and each area's devices; the areas on no floor; the devices with no
    area; and the counts."""
    devices = _devices(hass)
    by_area: dict[str | None, list[dict[str, Any]]] = {}
    for device in devices:
        by_area.setdefault(device["area_id"], []).append(device)
    for items in by_area.values():
        items.sort(
            key=lambda d: (
                {"unreachable": 0, "battery": 1, "hub": 2, "ok": 3, "ignored": 4, "disabled": 5, "unknown": 6}[
                    d["status"]
                ],
                d["name"].casefold(),
            )
        )
    areas = ar.async_get(hass)

    own = next(iter(hass.config_entries.async_entries(DOMAIN)), None)
    picked = picked_rooms(own.options.get(CONF_HOUSE_ROOMS)) if own else {}

    def area_dict(area: ar.AreaEntry) -> dict[str, Any]:
        told = room_kind(area.name, area.icon, hass.config.language)
        return {
            "id": area.id,
            "name": area.name,
            "icon": area.icon,
            "kind": picked.get(area.id) or told or ROOM_DEFAULT,
            # What its name or its icon tells, None when nothing does: the settings say so
            "told": told,
            "devices": by_area.get(area.id, []),
        }

    floors = sorted(fr.async_get(hass).async_list_floors(), key=lambda f: -(f.level if f.level is not None else -999))
    result_floors = []
    for floor in floors:
        mine = [
            area_dict(a)
            for a in sorted(areas.async_list_areas(), key=lambda a: a.name.casefold())
            if a.floor_id == floor.floor_id
        ]
        result_floors.append(
            {"id": floor.floor_id, "name": floor.name, "level": floor.level, "icon": floor.icon, "areas": mine}
        )
    loose = [area_dict(a) for a in sorted(areas.async_list_areas(), key=lambda a: a.name.casefold()) if not a.floor_id]
    known = {a.id for a in areas.async_list_areas()}
    no_area = [d for area_id, items in by_area.items() if area_id is None or area_id not in known for d in items]
    counts = {
        "floors": len(floors),
        "areas": len(known),
        "devices": len(devices),
        "entities": sum(d["entities"] for d in devices),
        "hubs": sum(1 for d in devices if d["hub"]),
        "unreachable": sum(1 for d in devices if d["status"] == "unreachable"),
        "battery": sum(1 for d in devices if d["status"] == "battery"),
        "ignored": sum(1 for d in devices if d["status"] == "ignored"),
        "no_area": len(no_area),
    }
    docs = hass.data.get(DOMAIN, {}).get("house_docs")
    docs_payload = (
        docs.payload(refresh_token_id)
        if docs
        else {"notes": {}, "photos": {}, "manuals": {}, "ai": False, "ai_entities": []}
    )
    return {
        "floors": result_floors,
        "loose": loose,
        "no_area": no_area,
        "counts": counts,
        "server_ip": server_ip(hass),
        "yaml_entities": yaml_entities(hass),
        "docs": docs_payload,
    }


async def async_device(hass: HomeAssistant, device_id: str) -> dict[str, Any]:
    """A device: how it connects, what uses it, and what depends on it."""
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    device = devices.async_get(device_id)
    if device is None:
        raise ValueError(f"No such device: {device_id}")
    model = {d["id"]: d for d in _devices(hass)}
    areas = ar.async_get(hass)

    def short(item_id: str) -> dict[str, Any]:
        item = model.get(item_id) or {"id": item_id, "name": item_id, "kind": "device", "status": "ok"}
        area = areas.async_get_area(item.get("area_id")) if item.get("area_id") else None
        return {
            **{k: item.get(k) for k in ("id", "name", "kind", "status", "integration")},
            "area": area.name if area else None,
        }

    chain = []
    seen = {device_id}
    current = device.via_device_id
    while current and current not in seen:
        seen.add(current)
        chain.append(short(current))
        parent = devices.async_get(current)
        current = parent.via_device_id if parent else None
    chain.reverse()
    children: dict[str, list[str]] = {}
    for child in model.values():
        if child["via"]:
            children.setdefault(child["via"], []).append(child["id"])
    below: list[str] = []
    visited = {device_id}
    stack = list(children.get(device_id, []))
    while stack:
        item = stack.pop()
        if item in visited:
            continue
        visited.add(item)
        below.append(item)
        stack.extend(children.get(item, []))

    # Resolve all entity and device references in one pass for the entire branch.
    owners = {e.entity_id: owner for owner in [device_id, *below] for e in er.async_entries_for_device(entities, owner)}
    entity_ids = [key for key, owner in owners.items() if owner == device_id]
    errors: list[str] = []
    dashboards = await async_dashboards(hass, errors=errors)
    by_entity = find_references(hass, owners, find_dashboard_references(owners, dashboards))
    uses: dict[str, dict[str, Any]] = {}
    impact: dict[str, dict[str, Any]] = {}

    def add(owner: str, ref: dict[str, Any], how: str) -> None:
        key = ref["id"]
        if owner == device_id:
            if key not in uses or how == "device":
                uses[key] = {**ref, "how": how}
            return
        row = impact.setdefault(key, {**ref, "devices": set(), "areas": set()})
        row["areas" if how == "area" else "devices"].add(owner)

    for entity_id, refs in by_entity.items():
        for ref in refs:
            add(owners[entity_id], ref, "entity")
    for owner, refs in find_device_references(hass, visited).items():
        for ref in refs:
            add(owner, ref, "device")

    # An area target might only address some domains. Keep these candidates separate.
    from homeassistant.components import automation, script  # noqa: PLC0415

    area_members: dict[str, set[str]] = {}
    for owner in visited:
        member = devices.async_get(owner)
        if member and member.area_id:
            area_members.setdefault(member.area_id, set()).add(owner)
    for entity_id, owner in owners.items():
        entity = entities.async_get(entity_id)
        if entity and entity.area_id:
            area_members.setdefault(entity.area_id, set()).add(owner)
    for area_id, members in area_members.items():
        for kind, finder in (("automation", automation.automations_with_area), ("script", script.scripts_with_area)):
            if kind not in hass.config.components:
                continue
            for user in finder(hass, area_id):
                ref = _ref(hass, kind, user)
                for owner in members:
                    add(owner, ref, "area")
    for row in impact.values():
        row["areas"] = sorted(row["areas"] - row["devices"])
        row["devices"] = sorted(row["devices"])
    area = areas.async_get_area(device.area_id) if device.area_id else None
    floor = fr.async_get(hass).async_get_floor(area.floor_id) if area and area.floor_id else None
    dev_info = model.get(device_id, {})
    return {
        **short(device_id),
        "manufacturer": device_attr(devices, device, "manufacturer"),
        "model": device_attr(devices, device, "model"),
        "sw_version": dev_info.get("sw_version") or device_attr(devices, device, "sw_version"),
        "added": dev_info.get("added"),
        "ip": dev_info.get("ip"),
        "ip_stale": bool(dev_info.get("ip_stale")),
        "ip_manual": bool(dev_info.get("ip_manual")),
        "ip_suggest": dev_info.get("ip_suggest", []),
        "mac": dev_info.get("mac"),
        "temp": dev_info.get("temp"),
        "signal": dev_info.get("signal"),
        "internet_switch": dev_info.get("internet_switch"),
        "ble_switch": dev_info.get("ble_switch"),
        "ble": dev_info.get("ble"),
        "channels": dev_info.get("channels", []),
        "floor": floor.name if floor else None,
        "entities": len(entity_ids),
        "battery": dev_info.get("battery"),
        "chain": chain,
        "used_by": sorted(
            uses.values(),
            key=lambda u: ({"device": 0, "entity": 1, "area": 2}[u["how"]], str(u.get("name")).casefold()),
        ),
        "below": [short(d) for d in below],
        "depends": sum(bool(row["devices"]) for row in impact.values()),
        "impact": sorted(impact.values(), key=lambda row: (not row["devices"], str(row["name"]).casefold())),
        "dashboards_incomplete": bool(errors),
        "disabled_by": str(device.disabled_by) if device.disabled_by is not None else None,
        # Its area deduced from its entities, none of its own: the dialog offers Put away to set it
        "area_inferred": bool(dev_info.get("area_inferred")),
        "area_id": dev_info.get("area_id"),
        "entity_list": _entity_list(hass, entities, device_id),
    }


MAX_ENTITIES: Final = 12


def _since(state: Any, tracker: Any | None) -> str | None:
    if state is None:
        return None
    moment = state.last_changed
    if tracker is not None and state.state == STATE_UNAVAILABLE and (noted := tracker.noted(state)) is not None:
        moment = min(moment, noted)
    return moment.isoformat()


def _tracker(hass: HomeAssistant) -> Any | None:
    """Cleanup's record of when each entity went unavailable, restarts included (None when Cleanup is off)."""
    entry = next(iter(hass.config_entries.async_entries(DOMAIN)), None)
    scanner = getattr(getattr(entry, "runtime_data", None), "orphans", None) if entry else None
    return getattr(scanner, "tracker", None)


def _entity_list(hass: HomeAssistant, entities: er.EntityRegistry, device_id: str) -> list[dict[str, Any]]:
    """The device's enabled entities with their state, the unavailable ones first (at most MAX_ENTITIES). An entity
    down is dated by Cleanup's record when there is one: after a restart its own last_changed is the start."""
    tracker = _tracker(hass)
    found = []
    for entry in er.async_entries_for_device(entities, device_id):
        if entry.disabled_by is not None:
            continue
        state = hass.states.get(entry.entity_id)
        found.append(
            {
                "entity_id": entry.entity_id,
                "name": state.name if state else (entry.name or entry.original_name or entry.entity_id),
                "state": state.state if state else None,
                "unit": state.attributes.get("unit_of_measurement") if state else None,
                "since": _since(state, tracker),
            }
        )
    found.sort(key=lambda e: (e["state"] not in (STATE_UNAVAILABLE, None), e["name"].casefold()))
    return found[:MAX_ENTITIES]

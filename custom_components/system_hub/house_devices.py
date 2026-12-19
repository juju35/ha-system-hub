"""Device metadata enrichment, network resolution, multi-channel extraction, and twin deduplication for House."""

from __future__ import annotations

import ipaddress
import re
from typing import Any, Final
from urllib.parse import urlparse

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN  # noqa: F401 - kept for package consistency

_UNAVAILABLE: Final = (STATE_UNAVAILABLE, STATE_UNKNOWN)
_MAC_RE: Final = re.compile(r"^([0-9a-f]{2}[:_ -]?){5}[0-9a-f]{2}$", re.IGNORECASE)
_IP_ENTITY_RE: Final = re.compile(r"(^|_)ip(_address)?$")
_INTERNET_SWITCH_RE: Final = re.compile(r"internet_?access|internetzugang")
_BLE_SWITCH_RE: Final = re.compile(r"aioshelly_ble_integration")
_BLE_TRACKER_PLATFORMS: Final = frozenset({"private_ble_device", "bermuda"})
_WEAK_INTEGRATIONS: Final = frozenset({"fritz", "bluetooth", "ping", "nmap_tracker", "unifi", "upnp", "dhcp"})
_CHANNEL_DOMAINS: Final = frozenset({"switch", "light", "cover", "lock", "valve", "fan"})
_CHANNEL_INTEGRATIONS: Final = frozenset(
    {
        "homematicip_local",
        "homematic",
        "homematicip_cloud",
        "mqtt",
        "esphome",
        "tasmota",
        "zha",
        "deconz",
        "matter",
        "zwave_js",
        "hue",
        "tuya",
        "sonoff",
    }
)
_YAML_PLATFORMS: Final = frozenset({"modbus", "knx"})


def valid_ip(value: Any) -> str | None:
    """Return canonical IPv4/IPv6 text when value is a valid IP address."""
    if not isinstance(value, str):
        return None
    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError:
        return None


def lan_ip(value: Any) -> str | None:
    """Return value if it is a valid private/LAN IP address."""
    ip = valid_ip(value)
    if ip and ipaddress.ip_address(ip).is_private:
        return ip
    return None


def server_ip(hass: HomeAssistant) -> str | None:
    """Best-effort LAN IP of the machine running Home Assistant."""
    for url in (hass.config.internal_url, hass.config.external_url):
        host = urlparse(url).hostname if url else None
        if ip := valid_ip(host):
            return ip
    for item in er.async_get(hass).entities.values():
        if item.platform == "systemmonitor" and not item.disabled_by and item.translation_key == "ipv4_address":
            state = hass.states.get(item.entity_id)
            if state and (ip := lan_ip(state.state)):
                return ip
    return None


def norm_mac(value: Any) -> str | None:
    """Normalize a MAC address as AA:BB:CC:DD:EE:FF, or None."""
    text = str(value or "").strip()
    if not _MAC_RE.match(text):
        return None
    raw = re.sub(r"[:_ -]", "", text).upper()
    return ":".join(raw[i : i + 2] for i in range(0, 12, 2))


def mac_from_device(device: dr.DeviceEntry) -> str | None:
    """Extract normalized MAC from device connections, identifiers, or MAC-formatted name."""
    for kind in ("mac", "bluetooth"):
        for conn_kind, val in device.connections:
            if conn_kind == kind and (mac := norm_mac(val)):
                return mac
    for ident in device.identifiers:
        for part in ident[1:]:
            if isinstance(part, str) and (mac := norm_mac(part)):
                return mac
    return norm_mac(device.name_by_user or device.name)


def near_mac(a: str | None, b: str | None, span: int = 4) -> bool:
    """True when two MACs share the first 5 octets and differ by at most `span` in the last octet."""
    if not a or not b or a == b:
        return False
    try:
        return a[:14] == b[:14] and abs(int(a[15:], 16) - int(b[15:], 16)) <= span
    except ValueError:
        return False


def _to_celsius(value: float, unit: Any) -> float:
    text = str(unit or "").strip().upper().replace("°", "")
    if text == "F":
        value = (value - 32) * 5 / 9
    elif text == "K":
        value = value - 273.15
    return round(value, 1)


def _scanner_name(hass: HomeAssistant, source: Any) -> str | None:
    if not isinstance(source, str) or not source:
        return None
    try:
        from homeassistant.components import bluetooth as ha_bluetooth  # noqa: PLC0415

        scanner = ha_bluetooth.async_scanner_by_source(hass, source)
        return scanner.name if scanner else None
    except Exception:  # noqa: BLE001 - optional Bluetooth helper
        return None


def tracker_index(hass: HomeAssistant) -> tuple[dict[str, str], list[tuple[str, str, str, str | None]]]:
    """Build MAC -> IP map and searchable list of (lower_name, name, ip, mac) from device_tracker states."""
    by_mac: dict[str, str] = {}
    items: list[tuple[str, str, str, str | None]] = []
    for state in hass.states.async_all("device_tracker"):
        attrs = state.attributes
        tmac = norm_mac(attrs.get("mac"))
        tip = lan_ip(attrs.get("ip") or attrs.get("ip_address"))
        if tmac and tip:
            by_mac.setdefault(tmac, tip)
        if tip:
            shown = str(attrs.get("friendly_name") or attrs.get("host_name") or "").strip()
            if shown:
                items.append((shown.lower(), shown, tip, tmac))
    return by_mac, items


def entry_ip(entry: Any) -> str | None:
    """Extract host/IP from a single-device config entry's data."""
    if entry is None:
        return None
    data = entry.data
    host = data.get("host") or data.get("ip_address") or data.get("ip") or data.get("address")
    if not host and isinstance(data.get("url"), str):
        host = urlparse(data["url"]).hostname
    if not host and isinstance(data.get("known_hosts"), (list, tuple)) and len(data["known_hosts"]) == 1:
        host = data["known_hosts"][0]
    return str(host) if isinstance(host, str) and host else None


def device_details(
    hass: HomeAssistant,
    device: dr.DeviceEntry,
    enabled: list[er.RegistryEntry],
    domains: set[str],
    entry_ids: list[str],
    devices_per_entry: dict[str, int],
    tracker_macs: dict[str, str],
    tracker_list: list[tuple[str, str, str, str | None]],
    model_name: str | None,
) -> dict[str, Any]:
    """Collect IP, MAC, temperature, switches, BLE metadata, and sub-channels for one device."""
    ip: str | None = None
    for eid in entry_ids:
        if devices_per_entry.get(eid) == 1 and (ip := entry_ip(hass.config_entries.async_get_entry(eid))):
            break

    temp: float | None = None
    temp_prio = -1
    internet_switch: str | None = None
    ble_switch: str | None = None
    tracker: er.RegistryEntry | None = None
    channels: list[dict[str, Any]] = []

    for ent in enabled:
        state = hass.states.get(ent.entity_id)
        if state is None:
            continue
        if ent.domain in _CHANNEL_DOMAINS and not ent.entity_category and not ent.hidden_by:
            channels.append({"entity": ent, "state": state})
        if internet_switch is None and ent.domain == "switch" and _INTERNET_SWITCH_RE.search(ent.entity_id):
            internet_switch = ent.entity_id
        if ble_switch is None and ent.domain == "switch" and _BLE_SWITCH_RE.search(ent.entity_id):
            ble_switch = ent.entity_id
        if tracker is None and ent.domain == "device_tracker" and ent.platform in _BLE_TRACKER_PLATFORMS:
            tracker = ent
        dclass = ent.device_class or ent.original_device_class
        if ent.domain == "sensor" and state.state not in _UNAVAILABLE and dclass == "temperature":
            prio = (
                2
                if ("device_temp" in ent.entity_id or "internal_temp" in ent.entity_id)
                else (1 if ent.entity_category else 0)
            )
            if prio > temp_prio:
                try:
                    temp = _to_celsius(float(state.state), state.attributes.get("unit_of_measurement"))
                    temp_prio = prio
                except (TypeError, ValueError):
                    pass
        if ip is None:
            obj = ent.entity_id.split(".", 1)[1]
            if _IP_ENTITY_RE.search(obj):
                ip = lan_ip(state.state)
            if ip is None:
                ip = lan_ip(state.attributes.get("ip_address") or state.attributes.get("ip"))

    if (
        ip is None
        and device.configuration_url
        and not ("fritzbox" in domains and not str(model_name or "").startswith("FRITZ!Box"))
    ):
        ip = valid_ip(urlparse(str(device.configuration_url)).hostname)

    mac = mac_from_device(device)
    if ip is None and mac:
        ip = tracker_macs.get(mac)

    suggest: list[dict[str, str | None]] = []
    if ip is None:
        names = {
            str(n).strip().lower()
            for n in (device.name_by_user, device.name, model_name)
            if n and len(str(n).strip()) >= 4
        }
        scored: list[tuple[int, str, str, str | None]] = []
        for tname, shown, tip, tmac in tracker_list:
            if tname in names:
                scored.append((0, shown, tip, tmac))
            elif len(tname) >= 4 and any(tname in n or n in tname for n in names):
                scored.append((1, shown, tip, tmac))
        scored.sort(key=lambda row: (row[0], row[1].lower()))
        suggest = [{"name": sh, "ip": tip, "mac": tmac} for _, sh, tip, tmac in scored[:5]]

    ble: dict[str, Any] | None = None
    ble_area: str | None = None
    if tracker is not None and (tstate := hass.states.get(tracker.entity_id)) is not None:
        attrs = tstate.attributes
        dist: float | None = None
        for key in ("distance", "area_distance"):
            try:
                if attrs.get(key) is not None:
                    dist = round(float(attrs[key]), 1)
                    break
            except (TypeError, ValueError):
                pass
        raw_area = attrs.get("area")
        ble_area = raw_area if isinstance(raw_area, str) else None
        ble = {
            "home": (tstate.state == "home") if tstate.state in ("home", "not_home") else None,
            "distance": dist,
            "address": attrs.get("current_address") or attrs.get("address") or mac,
            "scanner": attrs.get("scanner") or _scanner_name(hass, attrs.get("source")),
        }

    formatted_channels = []
    if domains & _CHANNEL_INTEGRATIONS and len(channels) > 1:
        dev_name = str(device.name_by_user or device.name or "").strip().lower()
        for item in channels:
            ent, st = item["entity"], item["state"]
            label = str(st.attributes.get("friendly_name") or ent.name or ent.original_name or ent.entity_id)
            if dev_name and label.lower().startswith(dev_name) and len(label) > len(dev_name):
                label = label[len(dev_name) :].strip(" -_:") or label
            formatted_channels.append(
                {
                    "id": f"{device.id}~{ent.entity_id}",
                    "entity_id": ent.entity_id,
                    "name": label,
                    "domain": ent.domain,
                    "state": st.state,
                    "online": st.state != STATE_UNAVAILABLE,
                    "last_seen": st.last_updated.isoformat(),
                }
            )

    added = (
        device.created_at.isoformat() if getattr(device, "created_at", None) and device.created_at.year > 1970 else None
    )
    return {
        "ip": ip,
        "ip_suggest": suggest,
        "mac": mac,
        "temp": temp,
        "added": added,
        "internet_switch": internet_switch,
        "ble_switch": ble_switch,
        "ble": ble,
        "ble_area": ble_area,
        "channels": formatted_channels,
        "weak": bool(domains) and domains <= _WEAK_INTEGRATIONS,
    }


def _mac_named(device: dict[str, Any]) -> bool:
    return bool(device.get("mac")) and bool(_MAC_RE.match(str(device.get("name") or "").strip()))


def _merge_ble_twins(devices: list[dict[str, Any]], preferred: set[str]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for dev in devices:
        if "Bluetooth" in (dev.get("protocols") or []) and dev.get("ble"):
            groups.setdefault(dev["name"].strip().lower(), []).append(dev)
    drop: set[str] = set()
    for members in groups.values():
        if len(members) < 2:
            continue
        members.sort(key=lambda m: (m["id"] not in preferred, not (m.get("ble") or {}).get("scanner")))
        primary, others = members[0], members[1:]
        for other in others:
            p_ble = primary["ble"] or {}
            for key, value in (other.get("ble") or {}).items():
                if p_ble.get(key) in (None, "") and value not in (None, ""):
                    p_ble[key] = value
            primary["ble"] = p_ble
            for key in ("area_id", "ip", "mac", "temp", "manufacturer", "model", "sw_version", "battery", "signal"):
                if primary.get(key) in (None, "") and other.get(key) not in (None, ""):
                    primary[key] = other[key]
            primary["protocols"] = sorted(set(primary["protocols"]) | set(other["protocols"]))
            primary["domains"] = sorted(set(primary["domains"]) | set(other["domains"]))
            primary.setdefault("merged_ids", []).append(other["id"])
            drop.add(other["id"])
    return [d for d in devices if d["id"] not in drop]


def merge_twins(devices: list[dict[str, Any]], preferred: set[str] | None = None) -> list[dict[str, Any]]:
    """Collapse weak network/Bluetooth mirror devices onto their real device twins."""
    pref = preferred or set()
    reals = [d for d in devices if not (d.get("_weak") and not d.get("hub")) and not _mac_named(d)]
    by_mac = {d["mac"]: d for d in reals if d.get("mac")}
    by_ip = {d["ip"]: d for d in reals if d.get("ip")}

    def find_twin(dev: dict[str, Any]) -> dict[str, Any] | None:
        if dev.get("hub"):
            return None
        if not dev.get("_weak") and not _mac_named(dev):
            return None
        if dev.get("mac") and dev["mac"] in by_mac:
            return by_mac[dev["mac"]]
        if dev.get("ip") and dev["ip"] in by_ip:
            return by_ip[dev["ip"]]
        if _mac_named(dev):
            for real in reals:
                if near_mac(dev.get("mac"), real.get("mac")):
                    return real
        return None

    kept: list[dict[str, Any]] = []
    for dev in devices:
        if (real := find_twin(dev)) is not None:
            if dev.get("internet_switch") and not real.get("internet_switch"):
                real["internet_switch"] = dev["internet_switch"]
            real["protocols"] = sorted(set(real["protocols"]) | set(dev["protocols"]))
            real["domains"] = sorted(set(real["domains"]) | set(dev["domains"]))
            real.setdefault("merged_ids", []).append(dev["id"])
        else:
            kept.append(dev)

    # Collapse multiple weak mirrors sharing one MAC
    mirrors_by_mac: dict[str, dict[str, Any]] = {}

    def rank(dev: dict[str, Any]) -> tuple[Any, ...]:
        return (
            dev["id"] in pref,
            not _mac_named(dev),
            ":" in str(dev.get("name") or ""),
            bool(dev.get("ip")),
            dev.get("reported") or "",
        )

    drop_mirrors: set[str] = set()
    for dev in kept:
        if dev.get("mac") and ((dev.get("_weak") and not dev.get("hub")) or _mac_named(dev)):
            cur = mirrors_by_mac.get(dev["mac"])
            if cur is None:
                mirrors_by_mac[dev["mac"]] = dev
            elif rank(dev) > rank(cur):
                drop_mirrors.add(cur["id"])
                dev["protocols"] = sorted(set(dev["protocols"]) | set(cur["protocols"]))
                dev.setdefault("merged_ids", []).append(cur["id"])
                mirrors_by_mac[dev["mac"]] = dev
            else:
                drop_mirrors.add(dev["id"])
                cur["protocols"] = sorted(set(cur["protocols"]) | set(dev["protocols"]))
                cur.setdefault("merged_ids", []).append(dev["id"])

    deduped = _merge_ble_twins([d for d in kept if d["id"] not in drop_mirrors], pref)
    by_name = {d["name"].lower(): d for d in deduped}
    for dev in deduped:
        dev.pop("_weak", None)
        scanner = (dev.get("ble") or {}).get("scanner")
        if scanner and (match := by_name.get(str(scanner).split(" (")[0].strip().lower())):
            dev["ble"]["scanner_ip"] = match.get("ip")
    return deduped


def yaml_entities(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Device-less entities from YAML platforms (Modbus, KNX) so they appear in the inventory."""
    entities = er.async_get(hass)
    areas = ar.async_get(hass)
    found: list[dict[str, Any]] = []
    for ent in entities.entities.values():
        if ent.platform not in _YAML_PLATFORMS or ent.device_id or ent.disabled_by or ent.hidden_by:
            continue
        state = hass.states.get(ent.entity_id)
        if state is None:
            continue
        area = areas.async_get_area(ent.area_id) if ent.area_id else None
        found.append(
            {
                "id": f"{ent.platform}~{ent.entity_id}",
                "entity_id": ent.entity_id,
                "name": str(state.attributes.get("friendly_name") or ent.original_name or ent.entity_id),
                "domain": ent.domain,
                "integration": ent.platform,
                "area": area.name if area else None,
                "area_id": ent.area_id,
                "state": state.state,
                "online": state.state != STATE_UNAVAILABLE,
                "reported": getattr(state, "last_reported", state.last_updated).isoformat(),
            }
        )
    found.sort(key=lambda item: (item["integration"], item["name"].casefold()))
    return found

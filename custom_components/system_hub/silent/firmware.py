"""Firmware of the radio networks (Silent devices tab): the coordinators and the devices with an update (OTA).

The coordinators are the devices of the network integrations that nothing routes through (ZHA's coordinator, the
Z-Wave controller, the Thread border router, the Zigbee2MQTT bridge, a Home Assistant radio stick) with their firmware
version; the devices are those whose update entity, of a network integration or on a device of one, offers a newer
version. Installed one at a time by the tab (update.install), so that the mesh is never flooded.
"""

from __future__ import annotations

from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from ..registry_compat import all_devices, full_device

# The network of each integration, as the tab names it
NETWORKS: Final = {
    "zha": "zigbee",
    "deconz": "zigbee",
    "zwave_js": "zwave",
    "matter": "matter",
    "otbr": "thread",
    "thread": "thread",
    # The ESPHome nodes (Bluetooth proxies among them), on Wi-Fi or Ethernet
    "esphome": "esphome",
}
# The integrations of the radio sticks and border routers themselves
RADIOS: Final = {
    "homeassistant_sky_connect": "thread",
    "homeassistant_connect_zbt2": "zigbee",
    "homeassistant_yellow": "zigbee",
    "otbr": "thread",
}
# The sticks themselves (their firmware update is theirs), as opposed to the protocol's coordinator they run (ZHA's,
# OTBR's): the two are one radio, shown as one
STICKS: Final = {"homeassistant_sky_connect", "homeassistant_connect_zbt2", "homeassistant_yellow"}
# The Zigbee integrations, as the tab names them
ZIGBEE: Final = {"zha": "zha", "mqtt": "z2m", "deconz": "deconz"}
# A device that holds a battery: its update is slow, done last
BATTERY_CLASS: Final = "battery"


def _domains(device: dr.DeviceEntry) -> set[str]:
    # An identifier is (domain, id) but some integrations give more parts: only the first two are read
    return {ident[0] for ident in device.identifiers if ident}


def _z2m_bridge(device: dr.DeviceEntry | None) -> bool:
    return device is not None and str(device.model or "").lower() == "bridge" and "mqtt" in _domains(device)


def _network(platform: str, device: dr.DeviceEntry, devices: dr.DeviceRegistry) -> str | None:
    """The network of a device's update: its integration's, or Zigbee for a device of the Zigbee2MQTT bridge (MQTT's
    other devices, Tasmota and the like, are on Wi-Fi: left out)."""
    if platform == "mqtt" or (platform not in NETWORKS and "mqtt" in _domains(device)):
        via = full_device(devices, devices.async_get(device.via_device_id)) if device.via_device_id else None
        return "zigbee" if _z2m_bridge(via) else None
    return NETWORKS.get(platform) or next((NETWORKS[d] for d in _domains(device) if d in NETWORKS), None)


def _coordinator(device: dr.DeviceEntry) -> str | None:
    """The network a coordinator device runs, None for any other device."""
    domains = _domains(device)
    if device.via_device_id is not None or device.entry_type is dr.DeviceEntryType.SERVICE:
        return None
    for domain, network in RADIOS.items():
        if domain in domains:
            return network
    # ZHA's devices are routed through its coordinator (via_device): the one without is the coordinator
    if "zha" in domains:
        return "zigbee"
    if _z2m_bridge(device):
        return "zigbee"
    # The Z-Wave controller is node 1 of its network (identifier "<home id>-1")
    if any(len(i) > 1 and i[0] == "zwave_js" and str(i[1]).endswith("-1") for i in device.identifiers):
        return "zwave"
    return None


def _rank(hass: HomeAssistant, entry: er.RegistryEntry | None) -> int:
    """How much an update entity tells of its device's firmware: one with an update first, then a firmware one."""
    if entry is None:
        return -1
    state = hass.states.get(entry.entity_id)
    firmware = (entry.device_class or entry.original_device_class) == "firmware"
    return (2 if state is not None and state.state == "on" else 0) + (1 if firmware else 0)


def _integration(device: dr.DeviceEntry, network: str) -> str | None:
    """The Zigbee integration a device is on (ZHA, Zigbee2MQTT, deCONZ): their firmware sources differ."""
    if network != "zigbee":
        return None
    domains = _domains(device)
    return next((key for domain, key in ZIGBEE.items() if domain in domains), None)


def _described(device: dr.DeviceEntry, network: str) -> dict[str, Any]:
    """What a tile or a row shows of a device: its name, network, Zigbee integration and model."""
    model = " ".join(p for p in (device.manufacturer, device.model) if p)
    if _z2m_bridge(device):
        # The bridge's own version is Zigbee2MQTT's; its coordinator's firmware is its hw_version
        model = f"Zigbee2MQTT {device.sw_version}" if device.sw_version else "Zigbee2MQTT"
    return {
        "device_id": device.id,
        "name": device.name_by_user or device.name or device.model or "",
        "network": network,
        "integration": _integration(device, network),
        "model": model,
    }


def _firmware(device: dr.DeviceEntry) -> str | None:
    """A device's firmware as its registry says: the coordinator's for Zigbee2MQTT's bridge (its hw_version)."""
    return device.hw_version if _z2m_bridge(device) else device.sw_version


def _merge_sticks(coordinators: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A stick and the one coordinator its network runs on it are one radio: one tile, named as the stick, with the
    coordinator's firmware version (EmberZNet…) unless the stick's update says one, and the stick's update."""
    merged = []
    for network in dict.fromkeys(c["network"] for c in coordinators):
        mine = [c for c in coordinators if c["network"] == network]
        sticks = [c for c in mine if c["stick"]]
        others = [c for c in mine if not c["stick"]]
        if len(sticks) == 1 and len(others) == 1:
            stick, coordinator = sticks[0], others[0]
            # The update and its newer version come from the same device: the one with an update, else the stick's
            source = coordinator if coordinator["latest"] and not stick["latest"] else stick
            mine = [
                {
                    **coordinator,
                    "device_id": stick["device_id"],
                    "name": stick["name"],
                    "model": stick["model"] or coordinator["model"],
                    "version": stick["version"] or coordinator["version"],
                    "entity_id": source["entity_id"] or coordinator["entity_id"],
                    "latest": source["latest"],
                }
            ]
        merged.extend({k: v for k, v in c.items() if k != "stick"} for c in mine)
    return merged


def firmware_state(hass: HomeAssistant) -> dict[str, Any]:
    """The coordinators and the device updates available, by network."""
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    battery_devices = {
        e.device_id
        for e in entities.entities.values()
        if e.device_id and (e.original_device_class == BATTERY_CLASS or e.device_class == BATTERY_CLASS)
    }
    updates_by_device: dict[str, er.RegistryEntry] = {}
    updates: list[dict[str, Any]] = []
    for entry in entities.entities.values():
        if entry.domain != "update" or entry.disabled_by or entry.device_id is None:
            continue
        device = full_device(devices, devices.async_get(entry.device_id))
        if device is None:
            continue
        # A coordinator's update, its stick's included (an integration of no network): read below. A device with more
        # than one (ESPHome) is shown with the one that has an update, else its firmware's
        if _rank(hass, entry) > _rank(hass, updates_by_device.get(device.id)):
            updates_by_device[device.id] = entry
        network = _network(entry.platform, device, devices)
        if network is None:
            continue
        state = hass.states.get(entry.entity_id)
        if state is None or state.state != "on":
            continue
        attrs = state.attributes
        pct = attrs.get("update_percentage")
        updates.append(
            {
                "entity_id": entry.entity_id,
                "device_id": device.id,
                "name": device.name_by_user or device.name or state.name,
                "network": network,
                "integration": _integration(device, network),
                "installed": attrs.get("installed_version"),
                "latest": attrs.get("latest_version"),
                "battery": device.id in battery_devices,
                "installing": bool(attrs.get("in_progress")),
                "percentage": pct if isinstance(pct, (int, float)) else None,
            }
        )
    # Mains devices first (quick), battery ones last (a sleepy device takes long), then by name
    updates.sort(key=lambda u: (u["battery"], u["network"], str(u["name"]).lower()))
    coordinators = []
    for device in all_devices(devices):
        if (network := _coordinator(device)) is None:
            continue
        update = updates_by_device.get(device.id)
        state = hass.states.get(update.entity_id) if update else None
        coordinators.append(
            {
                **_described(device, network),
                "version": _firmware(device) or (state.attributes.get("installed_version") if state else None),
                "entity_id": update.entity_id if update else None,
                "latest": state.attributes.get("latest_version") if state and state.state == "on" else None,
                "stick": bool(_domains(device) & STICKS),
            }
        )
    coordinators = _merge_sticks(coordinators)
    coordinators.sort(key=lambda c: (c["network"], str(c["name"]).lower()))
    coordinator_ids = {c["device_id"] for c in coordinators}
    return {
        "coordinators": coordinators,
        "updates": updates,
        "devices": _inventory(hass, devices, updates_by_device, battery_devices, coordinator_ids),
    }


def _inventory(
    hass: HomeAssistant,
    devices: dr.DeviceRegistry,
    updates_by_device: dict[str, er.RegistryEntry],
    battery_devices: set[str],
    coordinator_ids: set[str],
) -> list[dict[str, Any]]:
    """Every device of the networks (the coordinators aside) with its firmware version and where it stands: an update
    available, up to date, not checked (its update entity knows no latest version: no firmware source for it), or no
    update entity at all (its integration offers no OTA for it)."""
    found = []
    for device in all_devices(devices):
        if device.disabled_by or device.id in coordinator_ids or device.entry_type is dr.DeviceEntryType.SERVICE:
            continue
        update = updates_by_device.get(device.id)
        network = _network(update.platform if update else "", device, devices)
        if network is None or _coordinator(device) is not None:
            continue
        state = hass.states.get(update.entity_id) if update else None
        attrs = state.attributes if state else {}
        latest = attrs.get("latest_version")
        if update is None:
            status = "none"
        elif state is not None and state.state == "on":
            status = "update"
        elif state is not None and state.state == "off" and latest:
            status = "current"
        else:
            status = "unknown"
        found.append(
            {
                **_described(device, network),
                "version": attrs.get("installed_version") or _firmware(device),
                "latest": latest if status == "update" else None,
                "status": status,
                "entity_id": update.entity_id if update else None,
                "battery": device.id in battery_devices,
            }
        )
    order = {"update": 0, "unknown": 1, "current": 2, "none": 3}
    found.sort(key=lambda d: (order[d["status"]], d["network"], str(d["name"]).lower()))
    return found

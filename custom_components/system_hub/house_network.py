"""Resolve cached LAN observations against unique device registry connections."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr


def _mac(value: Any) -> str | None:
    if not isinstance(value, str) or not re.fullmatch(
        r"[\da-fA-F]{2}([:-]?)[\da-fA-F]{2}(?:\1[\da-fA-F]{2}){4}", value, re.ASCII
    ):
        return None
    address = value.replace("-", "").replace(":", "").lower()
    return address if int(address, 16) and not int(address[:2], 16) & 1 else None


def _unifi(hub: Any, client: Any) -> tuple[str, str, int | None] | None:
    config = hub.config
    age = datetime.now(UTC) - datetime.fromtimestamp(client.last_seen, UTC)
    if not 0 <= age.total_seconds() <= config.option_detection_time.total_seconds():
        return None
    if client.is_wired is True:
        if not config.option_ignore_wired_bug and hub.entity_loader.wireless_clients.is_wireless(client):
            return None
        port = getattr(client, "switch_port", None)
        return "Ethernet", client.switch_mac, port if type(port) is int and port > 0 else None
    if client.is_wired is False and (not config.option_ssid_filter or client.essid in config.option_ssid_filter):
        return "Wi-Fi", client.access_point_mac, None
    return None


def router_links(hass: Any, devices: Any) -> dict[str, dict[str, Any]]:
    """Keep ambiguous clients and parents off the map. Never send addresses to the panel."""
    entries = [
        e
        for e in hass.config_entries.async_entries()
        if e.domain in {"freebox", "unifi", "tplink_omada"} and e.state == ConfigEntryState.LOADED
    ]
    if not entries:
        return {}
    owners: dict[str, set[str]] = defaultdict(set)
    for device in devices:
        if device.disabled_by or device.entry_type == dr.DeviceEntryType.SERVICE:
            continue
        for kind, value in device.connections:
            if kind == dr.CONNECTION_NETWORK_MAC and (address := _mac(value)):
                owners[address].add(device.id)
    unique = {key: next(iter(ids)) for key, ids in owners.items() if len(ids) == 1}
    reports: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in entries:
        hub = getattr(entry, "runtime_data", None)
        try:
            if entry.domain == "freebox":
                for address, host in hub.devices.items():
                    device_id = unique.get(_mac(address) or "")
                    if (
                        device_id
                        and isinstance(host, dict)
                        and host.get("active") is True
                        and _mac(address) != _mac(hub.mac)
                    ):
                        reports[device_id].append({"source": "Freebox", "protocol": "LAN"})
                continue
            if entry.domain == "unifi":
                if hub.available is not True:
                    continue
                clients = hub.api.clients.values()
            else:
                if hub.clients_coordinator.last_update_success is not True:
                    continue
                clients = hub.clients_coordinator.data.values()
        except (AttributeError, TypeError, KeyError):
            continue
        for client in clients:
            try:
                device_id = unique.get(_mac(client.mac) or "")
                if not device_id:
                    continue
                if entry.domain == "unifi":
                    link = _unifi(hub, client)
                    if not link:
                        continue
                    protocol, upstream, port = link
                    source = "UniFi"
                else:
                    if client.is_active is not True:
                        continue
                    protocol, upstream, port, source = "Wi-Fi", client.ap_mac, None, "Omada"
                parent = unique.get(_mac(upstream) or "")
                if parent and parent != device_id:
                    reports[device_id].append({"source": source, "protocol": protocol, "parent": parent, "port": port})
            except (AttributeError, TypeError, KeyError, ValueError, OverflowError, OSError):
                continue
    result = {}
    for key, rows in reports.items():
        candidates = [row for row in rows if "parent" in row] or rows
        if all(row == candidates[0] for row in candidates):
            result[key] = candidates[0]
    return result

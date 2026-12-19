"""What the panel's Orphans tab shows: a summary in `system_hub/state`, the whole list from `system_hub/orphans`."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.loader import async_get_loaded_integration

from ..const import DOMAIN
from .entities import orphans_list
from .scanner import OrphanScanner


def summary(scanner: OrphanScanner) -> dict[str, Any]:
    """The counts by reason, the orphan devices and the scans, for the tab's tiles."""
    return {
        "total": len(scanner.orphans),
        "counts": scanner.counts(),
        "devices": len(scanner.devices),
        "removed": scanner.removed,
        "ignored": len(scanner.ignored_entities),
        "last_scan": scanner.last_scan.isoformat() if scanner.last_scan else None,
        "next_scan": scanner.next_scan.isoformat() if scanner.next_scan else None,
        "stale_hours": scanner.stale_hours,
        # The recycle bin: how many items it keeps and for how many days (0: off)
        "recycle": len(scanner.bin.items) if scanner.bin is not None else 0,
        "recycle_days": scanner.bin.days if scanner.bin is not None else 0,
    }


def _integration_names(hass: HomeAssistant, domains: set[str]) -> dict[str, str]:
    """The names of the integrations loaded among `domains`; the others are shown by their domain."""
    names = {}
    for domain in domains:
        try:
            names[domain] = async_get_loaded_integration(hass, domain).name
        except Exception:  # noqa: BLE001 - not loaded (removed, YAML platform gone): the domain is the name
            continue
    return names


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/orphans"})
@callback
def ws_orphans(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Every orphan entity and device of the last scan, with what uses it and the integrations' names."""
    entry = next((e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED), None)
    scanner = entry.runtime_data.orphans if entry is not None else None
    if scanner is None:
        connection.send_error(msg["id"], "module_disabled", "The Orphans module is turned off")
        return
    listed = orphans_list(scanner)
    listed["diagnostics"] = [item.as_dict() for item in scanner.diagnostics]
    domains = {item["platform"] for item in listed["entities"] + listed["diagnostics"]}
    connection.send_result(msg["id"], {**summary(scanner), **listed, "integrations": _integration_names(hass, domains)})


def _scanner(hass: HomeAssistant) -> OrphanScanner | None:
    entry = next((e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED), None)
    return entry.runtime_data.orphans if entry is not None else None


def _bin(scanner: OrphanScanner) -> dict[str, Any]:
    return {"days": scanner.bin.days, "items": scanner.bin.as_list()}


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/recycle_bin"})
@callback
def ws_recycle_bin(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Cleanup → Recycle bin: what the removals kept, the most recent first, and for how long."""
    scanner = _scanner(hass)
    if scanner is None or scanner.bin is None:
        connection.send_error(msg["id"], "module_disabled", "The Cleanup module is turned off")
        return
    scanner.bin.async_expire()
    connection.send_result(msg["id"], _bin(scanner))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/recycle_restore",
        vol.Required("ids"): vol.All([str], vol.Length(min=1, max=1000)),
    }
)
@callback
def ws_recycle_restore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Restore items of the bin to the registries; the next scan lists them again if they are still orphaned."""
    scanner = _scanner(hass)
    if scanner is None or scanner.bin is None:
        connection.send_error(msg["id"], "module_disabled", "The Cleanup module is turned off")
        return
    restored, failed = scanner.bin.async_restore(msg["ids"])
    if restored:
        scanner.async_scan(force=True)
    connection.send_result(msg["id"], {**_bin(scanner), "restored": restored, "failed": failed})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/recycle_empty", vol.Optional("ids"): vol.All([str], vol.Length(max=5000))}
)
@callback
def ws_recycle_empty(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Drop items of the bin for good; without IDs, all of them."""
    scanner = _scanner(hass)
    if scanner is None or scanner.bin is None:
        connection.send_error(msg["id"], "module_disabled", "The Cleanup module is turned off")
        return
    # No IDs: all of them; an empty list: none
    gone = scanner.bin.async_forget(msg.get("ids"))
    connection.send_result(msg["id"], {**_bin(scanner), "emptied": gone})

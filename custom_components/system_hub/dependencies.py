"""Read-only House dependency graph. Edges point from a source to its consumer."""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import quote

from homeassistant.components import automation, script
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .orphans.broken import HELPER_SOURCES, _entity_ids
from .orphans.references import _ref, async_dashboards
from .registry_compat import all_devices

_ENTITY = re.compile(r"(?<![\w.])[a-z_][a-z0-9_]*\.[a-z0-9_]+(?!\w)")
_INPUTS = {
    "automation": (automation.entities_in_automation, automation.devices_in_automation, automation.areas_in_automation),
    "script": (script.entities_in_script, script.devices_in_script, script.areas_in_script),
}


def _cards(dashboard: dict[str, Any], nodes: dict, edges: set) -> None:
    """Locate dashboard matches without sending card contents or arbitrary configuration keys."""
    config = json.loads(dashboard["text"])
    if not isinstance(config, dict) or not isinstance(config.get("views"), list):
        raise ValueError("Invalid views")
    base = quote(dashboard["id"], safe="")

    def visit(value: Any, location: str, field: str, url: str) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                visit(child, location, key, url)
        elif isinstance(value, list):
            for index, item in enumerate(value):
                suffix = f".{field}[{index}]" if field in {"cards", "sections", "badges", "elements"} else ""
                visit(item, location + suffix, field, url)
        elif isinstance(value, str):
            targets = {f"entity:{match}" for match in _ENTITY.findall(value)}
            if field in {"area_id", "device_id"}:
                targets.add(f"{field[:-3]}:{value}")
            for target in targets:
                if target not in nodes and not (
                    field in {"entity", "entities", "entity_id"}
                    and target == f"entity:{value}"
                    and valid_entity_id(value)
                ):
                    continue
                key = f"dashboard:{base}/{location}"
                nodes[key] = {"kind": "dashboard", "name": dashboard["name"], "path": url}
                literal = (
                    field in {"entity", "entities", "entity_id", "area_id", "device_id"}
                    and target.split(":", 1)[1] == value
                )
                edges.add((target, key, "direct" if literal else "possible"))

    for index, view in enumerate(config["views"]):
        if not isinstance(view, dict):
            raise ValueError("Invalid view")
        path = quote(str(view.get("path") or index), safe="")
        visit(view, f"views[{index}]", "", f"/{base}/{path}")


async def async_dependencies(hass: HomeAssistant) -> dict[str, Any]:
    """Build one snapshot on request, including registered entities without live states."""
    errors: list[str] = []
    dashboards = await async_dashboards(hass, errors=errors)
    nodes: dict[str, dict[str, Any]] = {}
    edges: set[tuple[str, str, str]] = set()
    entries = {entry.entry_id: entry for entry in hass.config_entries.async_entries()}
    for entry_id, entry in entries.items():
        nodes[f"integration:{entry_id}"] = {
            "kind": "integration",
            "name": f"{entry.title} · {entry.domain}",
            "path": f"/config/integrations/integration/{entry.domain}",
        }
    for area in ar.async_get(hass).async_list_areas():
        nodes[f"area:{area.id}"] = {
            "kind": "area",
            "name": area.name,
            "path": f"/config/areas/area/{quote(area.id, safe='')}",
        }
    devices = {d.id: d for d in all_devices(dr.async_get(hass))}
    for device_id, device in devices.items():
        key = f"device:{device_id}"
        nodes[key] = {
            "kind": "device",
            "name": device.name_by_user or device.name or device_id,
            "path": f"/config/devices/device/{device_id}",
        }
        ids = [device.config_entry_id] if getattr(device, "config_entry_id", None) else device.config_entries
        for entry_id in ids:
            edges.add((f"integration:{entry_id}", key, "registered"))
        if device.via_device_id:
            edges.add((f"device:{device.via_device_id}", key, "registered"))
        if device.area_id:
            edges.add((f"area:{device.area_id}", key, "registered"))

    registry = er.async_get(hass)
    for entity_id in set(registry.entities).union(hass.states.async_entity_ids()):
        state = hass.states.get(entity_id)
        item = registry.async_get(entity_id)
        entry = entries.get(item.config_entry_id) if item else None
        key = f"entity:{entity_id}"
        domain = entity_id.split(".", 1)[0]
        kind = domain if domain in {"automation", "script", "scene", "group"} else "entity"
        if domain.startswith("input_") or (entry and entry.domain in HELPER_SOURCES):
            kind = "helper"
        name = state.name if state else (item.name or item.original_name or entity_id)
        nodes[key] = {"kind": kind, "name": name, "path": _ref(hass, domain, entity_id)["path"]}
        if item and item.disabled_by is not None:
            nodes[key]["status"] = "disabled"
        elif not state:
            nodes[key]["status"] = "not_loaded"
        elif state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            nodes[key]["status"] = state.state
        if item:
            if entry:
                edges.add((f"integration:{entry.entry_id}", key, "registered"))
                for field in HELPER_SOURCES.get(entry.domain, ()):
                    for source in _entity_ids(entry.options.get(field, entry.data.get(field))):
                        edges.add((f"entity:{source}", key, "direct"))
            if item.device_id:
                edges.add((f"device:{item.device_id}", key, "registered"))
            area_id = item.area_id or getattr(devices.get(item.device_id), "area_id", None)
            if area_id:
                edges.add((f"area:{area_id}", key, "registered"))
        if state and (domain in {"scene", "group"} or (item and item.platform == "group")):
            for member in _entity_ids(state.attributes.get("entity_id")):
                edges.add((f"entity:{member}", key, "direct"))
        if state and domain in _INPUTS:
            for prefix, finder in zip(("entity", "device", "area"), _INPUTS[domain], strict=True):
                try:
                    for source in finder(hass, entity_id):
                        edges.add((f"{prefix}:{source}", key, "direct"))
                except Exception:  # noqa: BLE001 - preserve other relationships if a component fails
                    errors.append(entity_id)
    for dashboard in dashboards:
        try:
            _cards(dashboard, nodes, edges)
        except (ValueError, TypeError, RecursionError):
            errors.append(dashboard["id"])
    for source, _, relation in edges:
        if relation != "direct" or source in nodes or not source.startswith("entity:"):
            continue
        identifier = source.removeprefix("entity:")
        if valid_entity_id(identifier):
            nodes[source] = {"kind": "entity", "name": identifier, "status": "missing", "path": None}
    links = sorted((a, b, how) for a, b, how in edges if a != b and a in nodes and b in nodes)
    return {"nodes": nodes, "links": links, "incomplete": bool(errors)}

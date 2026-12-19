"""Read-only House dependency graph. Edges point from a source to its consumer."""

from __future__ import annotations

import json
import re
from typing import Any, Final
from urllib.parse import quote

from homeassistant.components import automation, script
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .orphans.broken import HELPER_SOURCES, _entity_ids, helper_sources, helper_templates
from .orphans.references import _ref, async_dashboards
from .registry_compat import all_devices

DATA_DECLARED_DEPENDENCIES: Final = "system_hub_dependencies"
DECLARED_MODES: Final = frozenset({"blocking", "degraded", "fallback"})
DECLARED_RELATIONS: Final = frozenset({"declared", *(f"declared_{mode}" for mode in DECLARED_MODES)})
_DECLARED_PRIORITY: Final = {
    "declared_blocking": 3,
    "declared_degraded": 2,
    "declared_fallback": 1,
    "declared": 0,
}

_ENTITY = re.compile(r"(?<![\w.])[a-z_][a-z0-9_]*\.[a-z0-9_]+(?!\w)")
_INPUTS = {
    "automation": (automation.entities_in_automation, automation.devices_in_automation, automation.areas_in_automation),
    "script": (script.entities_in_script, script.devices_in_script, script.areas_in_script),
}


def _script_calls(hass: HomeAssistant, domain: str, entity_id: str) -> set[str]:
    """Read validated action sequences, never service data or template output."""
    component = hass.data.get(getattr(automation, "DATA_COMPONENT", domain) if domain == "automation" else domain)
    entity = component.get_entity(entity_id) if component else None
    engine = getattr(entity, "action_script" if domain == "automation" else "script", None)
    if engine is None:
        raise ValueError("No loaded action sequence")
    pending = list(engine.sequence)
    calls = set()
    while pending:
        step = pending.pop()
        action = step.get("action", step.get("service", step.get("service_template")))
        if action is not None:
            if not isinstance(action, str) or not valid_entity_id(action):
                calls.add("")
            elif action.startswith("script.") and action not in {
                "script.turn_on",
                "script.turn_off",
                "script.toggle",
                "script.reload",
            }:
                calls.add(action)
        for field in ("sequence", "then", "else", "default", "parallel"):
            pending.extend(step.get(field, ()))
        for choice in step.get("choose", ()):
            pending.extend(choice["sequence"])
        if "repeat" in step:
            pending.extend(step["repeat"]["sequence"])
    return calls


def _cards(dashboard: dict[str, Any], nodes: dict, edges: set) -> None:
    """Locate dashboard matches without sending card contents or arbitrary configuration keys."""
    config = json.loads(dashboard["text"])
    if not isinstance(config, dict) or not isinstance(config.get("views"), list):
        raise ValueError("Invalid views")
    base = quote(dashboard["id"], safe="")

    def visit(value: Any, location: str, field: str, url: str) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                suffix = (
                    f".{key}" if key in {"header", "footer", "card", "start", "end"} and isinstance(child, dict) else ""
                )
                visit(child, location + suffix, key, url)
        elif isinstance(value, list):
            for index, item in enumerate(value):
                suffix = f".{field}[{index}]" if field in {"cards", "sections", "badges", "elements"} else ""
                visit(item, location + suffix, field, url)
        elif isinstance(value, str):
            targets = {f"entity:{match}" for match in _ENTITY.findall(value)}
            if field in {"area_id", "device_id"}:
                targets.add(f"{field[:-3]}:{value}")
            for target in targets:
                if (
                    target not in nodes
                    and target.startswith("entity:")
                    and not (
                        field in {"entity", "entities", "entity_id"}
                        and target == f"entity:{value}"
                        and valid_entity_id(value)
                    )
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


def declared_dependency_key(entry_id: str | None, consumer: str | None) -> str | None:
    """Storage key in hass.data[DATA_DECLARED_DEPENDENCIES] for a service-declared dependency set."""
    if entry_id and consumer:
        return f"{entry_id}:{consumer}"
    return entry_id or consumer or None


def valid_declared_reference(raw: str, *, allow_unprefixed_id: bool = False) -> bool:
    """Check whether a declared source or consumer reference has a valid syntax."""
    value = raw.strip()
    if not value:
        return False
    if ":" in value:
        prefix, _, identifier = value.partition(":")
        if prefix == "entity":
            return valid_entity_id(identifier)
        return prefix in {"device", "area", "integration"} and bool(identifier)
    return True if allow_unprefixed_id else valid_entity_id(value)


def async_set_declared_dependencies(
    hass: HomeAssistant,
    *,
    entry_id: str | None = None,
    consumer: str | None = None,
    items: list[Any] | None = None,
) -> None:
    """Store, replace, or clear dependencies declared by an integration."""
    key = declared_dependency_key(entry_id, consumer)
    if key is None:
        return
    store = hass.data.setdefault(DATA_DECLARED_DEPENDENCIES, {})
    if not items:
        store.pop(key, None)
        return
    payload: dict[str, Any] = {"dependencies": list(items)}
    if entry_id is not None:
        payload["entry_id"] = entry_id
    if consumer is not None:
        payload["consumer"] = consumer
    store[key] = payload


def _resolve_declared_node(raw: Any, nodes: dict[str, Any]) -> str | None:
    """Resolve an entity ID or prefixed node key (`entity:`, `device:`, `area:`, `integration:`)."""
    if not isinstance(raw, str):
        return None
    value = raw.strip()
    if not value:
        return None
    if ":" in value:
        prefix, _, identifier = value.partition(":")
        if prefix == "entity":
            return value if valid_entity_id(identifier) else None
        if prefix in {"device", "area", "integration"} and identifier:
            return value if value in nodes else None
        return None
    if valid_entity_id(value):
        return f"entity:{value}"
    for prefix in ("device", "integration", "area"):
        candidate = f"{prefix}:{value}"
        if candidate in nodes:
            return candidate
    return None


def _declared_relation(mode: Any) -> str | None:
    """Normalize an optional dependency mode into its graph edge relation."""
    if mode is None or mode == "":
        return "declared"
    if not isinstance(mode, str):
        return None
    normalized = mode.strip().lower()
    if not normalized:
        return "declared"
    if normalized in DECLARED_MODES:
        return f"declared_{normalized}"
    return None


def _declared_item(item: Any, default_consumer: Any, nodes: dict[str, Any]) -> tuple[str, str, str] | None:
    """Parse one declared dependency entry into a `(source, consumer, relation)` edge."""
    if isinstance(item, str):
        source_raw, consumer_raw, mode_raw = item, default_consumer, None
    elif isinstance(item, dict):
        source_raw = item.get("entity_id") if "entity_id" in item else item.get("source")
        consumer_raw = item.get("consumer") if "consumer" in item else item.get("target")
        if consumer_raw is None:
            consumer_raw = default_consumer
        mode_raw = item.get("mode") if "mode" in item else item.get("impact", item.get("kind"))
    else:
        return None
    source = _resolve_declared_node(source_raw, nodes)
    consumer = _resolve_declared_node(consumer_raw, nodes)
    relation = _declared_relation(mode_raw)
    if source is None or consumer is None or relation is None:
        return None
    return (source, consumer, relation)


def _declared_links(
    hass: HomeAssistant,
    entries: dict[str, Any],
    nodes: dict[str, Any],
    edges: set[tuple[str, str, str]],
) -> bool:
    """Collect dependencies declared by integrations via hass.data or system_hub.declare_dependencies."""
    store = hass.data.get(DATA_DECLARED_DEPENDENCIES)
    if store is None:
        return False
    if not isinstance(store, dict):
        return True
    incomplete = False
    for key, raw in store.items():
        if isinstance(raw, list):
            entry_id = key if isinstance(key, str) and key in entries else None
            default_consumer = None
            items: Any = raw
        elif isinstance(raw, dict):
            entry_id = raw.get("entry_id")
            if entry_id is not None and not isinstance(entry_id, str):
                incomplete = True
                continue
            default_consumer = raw.get("consumer") if "consumer" in raw else raw.get("target")
            items = raw.get("dependencies")
            if items is None:
                items = raw.get("sources")
            if items is None:
                items = raw.get("entities")
            if items is None:
                items = []
        else:
            incomplete = True
            continue
        if entry_id is not None:
            entry = entries.get(entry_id)
            if entry is None or entry.disabled_by is not None:
                continue
        if default_consumer is None and entry_id is not None:
            default_consumer = f"integration:{entry_id}"
        if not isinstance(items, list):
            incomplete = True
            continue
        for item in items:
            edge = _declared_item(item, default_consumer, nodes)
            if edge is None:
                incomplete = True
            else:
                edges.add(edge)
    return incomplete


async def async_dependencies(hass: HomeAssistant) -> dict[str, Any]:
    """Build one snapshot on request, including registered entities without live states."""
    dashboard_errors: list[str] = []
    dashboards = await async_dashboards(hass, errors=dashboard_errors)
    errors: set[str] = {"dashboard"} if dashboard_errors else set()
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
    device_registry = dr.async_get(hass)
    devices = {d.id: d for d in all_devices(device_registry)}
    for child in getattr(device_registry, "child_devices", ()):
        devices[child.id] = child
    device_areas = {}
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
        parent_id = getattr(device, "parent_device_id", None)
        upstream = parent_id or device.via_device_id
        if upstream:
            edges.add((f"device:{upstream}", key, "registered"))
        area_id = device.area_id or getattr(devices.get(parent_id), "area_id", None)
        if area_id:
            device_areas[device_id] = area_id
            edges.add((f"area:{area_id}", key, "registered"))

    registry = er.async_get(hass)
    templates: list[tuple[str, list[str]]] = []
    services = {
        f"script.{e.unique_id}": e.entity_id
        for e in registry.entities.values()
        if e.domain == "script" and e.platform == "script"
    }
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
                if entry.domain in HELPER_SOURCES:
                    for source in helper_sources(entry):
                        edges.add((f"entity:{source}", key, "direct"))
                    templates.append((key, helper_templates(entry)))
            if item.device_id:
                edges.add((f"device:{item.device_id}", key, "registered"))
            area_id = item.area_id or device_areas.get(item.device_id)
            if area_id:
                edges.add((f"area:{area_id}", key, "registered"))
        if state and (domain in {"scene", "group"} or (item and item.platform == "group")):
            for member in _entity_ids(state.attributes.get("entity_id")):
                edges.add((f"entity:{member}", key, "direct"))
        if state and domain in _INPUTS:
            try:
                for service in _script_calls(hass, domain, entity_id):
                    if not service:
                        errors.add(domain)
                        continue
                    target = services.get(service, service)
                    edges.add((f"entity:{target}", key, "service"))
            except (AttributeError, KeyError, TypeError, ValueError):
                errors.add(domain)
            for prefix, finder in zip(("entity", "device", "area"), _INPUTS[domain], strict=True):
                try:
                    for source in finder(hass, entity_id):
                        edges.add((f"{prefix}:{source}", key, "direct"))
                except Exception:  # noqa: BLE001 - preserve other relationships if a component fails
                    errors.add(domain)
    # Entity IDs written in a template: possible references, kept only for entities that exist (as in cards).
    for consumer, texts in templates:
        for text in texts:
            for match in _ENTITY.findall(text):
                if f"entity:{match}" in nodes and match != consumer.partition(":")[2]:
                    edges.add((f"entity:{match}", consumer, "possible"))
    for dashboard in dashboards:
        try:
            _cards(dashboard, nodes, edges)
        except (ValueError, TypeError, RecursionError):
            errors.add("dashboard")
    if _declared_links(hass, entries, nodes, edges):
        errors.add("integration")
    for source, _, relation in edges:
        if source in nodes:
            continue
        category, _, identifier = source.partition(":")
        if (
            category == "entity"
            and relation in {"direct", "service", *DECLARED_RELATIONS}
            and valid_entity_id(identifier)
        ):
            nodes[source] = {"kind": "entity", "name": identifier, "status": "missing", "path": None}
        else:
            errors.add(category)
    edges.difference_update({(a, b, "service") for a, b, how in edges if how == "direct"})
    edges.difference_update({(a, b, "possible") for a, b, how in edges if how in {"direct", "service"}})
    best_declared: dict[tuple[str, str], str] = {}
    for a, b, how in edges:
        if how in _DECLARED_PRIORITY:
            prev = best_declared.get((a, b))
            if prev is None or _DECLARED_PRIORITY[how] > _DECLARED_PRIORITY[prev]:
                best_declared[(a, b)] = how
    edges.difference_update(
        {(a, b, how) for a, b, how in edges if how in _DECLARED_PRIORITY and best_declared.get((a, b)) != how}
    )
    links = sorted((a, b, how) for a, b, how in edges if a != b and a in nodes and b in nodes)
    return {"nodes": nodes, "links": links, "incomplete": bool(errors), "incomplete_kinds": sorted(errors)}

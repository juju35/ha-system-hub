"""Without observed use (Cleanup tab): the helpers, scripts, scenes and groups nothing is seen to use, each with a
verdict that holds only on what was read.

Built on the House dependency snapshot (automations and scripts loaded, scenes, groups, helper sources and the
dashboards, UI and YAML): an item with a direct consumer there is used and left out. The others are judged:

- **Unused** only when every source was read in full and nothing hints at a use.
- **To check** when something may still use it: a template names it (a possible reference), an automation or a
  script targets its area, a YAML file of the configuration names it (a package not loaded, a customization), a
  source could not be read in full (a dashboard in error, an automation or a script whose actions are not readable,
  the YAML files past the scan limit), or it was created less than a week ago.
- **Used indirectly** when only the Energy settings or the settings of an integration name it.

**Mark as checked** keeps a to-check item as unused until what made it uncertain changes. Read only: nothing is
removed here, each item links to its own editor. Kept a few minutes; the reading of the files runs in the executor.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import re
import time
from collections.abc import Awaitable, Callable
from datetime import timedelta
from pathlib import Path
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from ..dependencies import async_dependencies
from .leftovers import _yaml_text_by_file

CACHE_KEY: Final = "system_hub_usage"
CACHE_SECONDS: Final = 300
STORAGE_KEY: Final = f"{DOMAIN}.usage_checked"
STORAGE_VERSION: Final = 1
KINDS: Final = ("helper", "script", "scene", "group")
# A consumer seen through one of these is a use
USES: Final = frozenset(
    {"direct", "service", "declared", "declared_blocking", "declared_degraded", "declared_fallback"}
)
CONSUMERS: Final = ("automation", "script")
RECENT: Final = timedelta(days=7)
REVIEW: Final = ("dynamic", "area", "yaml", "inventory", "recent")


def _named(entity_id: str, text: str) -> bool:
    return re.search(rf"(?<![\w.]){re.escape(entity_id)}(?![\w])", text) is not None


def _read_settings(config_dir: Path) -> tuple[dict[str, str], str]:
    """The settings of the integrations by entry (title · domain → text) and the Energy settings (executor)."""
    storage = config_dir / ".storage"
    entries: dict[str, str] = {}
    energy = ""
    try:
        raw = json.loads((storage / "core.config_entries").read_text(encoding="utf-8"))
        for item in raw.get("data", {}).get("entries", []):
            text = json.dumps([item.get("data"), item.get("options")], ensure_ascii=False)
            entries[item.get("entry_id", "")] = f"{item.get('title') or item.get('domain')}\x00{text}"
    except (OSError, ValueError, AttributeError):
        pass
    with contextlib.suppress(OSError):
        energy = (storage / "energy").read_text(encoding="utf-8")
    return entries, energy


class Checked:
    """Items marked as checked, with what made them uncertain then."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.data: dict[str, str] | None = None

    async def load(self) -> dict[str, str]:
        if self.data is None:
            self.data = ((await self.store.async_load()) or {}).get("items", {})
        return self.data

    async def set(self, entity_id: str, signature: str | None) -> None:
        data = await self.load()
        if signature is None:
            data.pop(entity_id, None)
        else:
            data[entity_id] = signature
        self.store.async_delay_save(lambda: {"items": data}, 1)


def _checked(hass: HomeAssistant) -> Checked:
    key = f"{CACHE_KEY}_checked"
    if key not in hass.data:
        hass.data[key] = Checked(hass)
    return hass.data[key]


def signature(reasons: list[dict[str, str]]) -> str:
    text = "|".join(sorted(f"{r['code']}:{r.get('detail', '')}" for r in reasons))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


async def _scan(hass: HomeAssistant) -> dict[str, Any]:
    graph = await async_dependencies(hass)
    nodes, links = graph["nodes"], graph["links"]
    incomplete = set(graph["incomplete_kinds"])
    config_dir = Path(hass.config.path())

    def _files() -> tuple[dict[str, str], bool, dict[str, str], str]:
        try:
            yaml, complete = _yaml_text_by_file(config_dir), True
        except OSError:
            yaml, complete = {}, False
        return (yaml, complete, *_read_settings(config_dir))

    yaml_files, yaml_complete, entries, energy = await hass.async_add_executor_job(_files)
    if not yaml_complete:
        incomplete.add("yaml")
    out_links: dict[str, list[tuple[str, str]]] = {}
    for source, target, how in links:
        out_links.setdefault(source, []).append((target, how))
    # The areas automations and scripts target, with who
    area_users: dict[str, list[str]] = {}
    for source, target, how in links:
        if source.startswith("area:") and how == "direct" and nodes.get(target, {}).get("kind") in CONSUMERS:
            area_users.setdefault(source, []).append(nodes[target]["name"])
    areas = {
        target: source
        for source, target, how in links
        if source.startswith("area:") and how == "registered" and target.startswith("entity:")
    }
    registry = er.async_get(hass)
    now = dt_util.utcnow()
    counts = {
        "automation": sum(n["kind"] == "automation" for n in nodes.values()),
        "script": sum(n["kind"] == "script" for n in nodes.values()),
        "dashboard": len({k.split("/", 1)[0] for k in nodes if k.startswith("dashboard:")}),
        "yaml": len(yaml_files),
    }
    items = []
    for key, node in nodes.items():
        if node["kind"] not in KINDS or not key.startswith("entity:") or node.get("status") == "missing":
            continue
        uses = out_links.get(key, [])
        if any(how in USES for _, how in uses):
            continue
        entity_id = key.partition(":")[2]
        entry = registry.async_get(entity_id)
        reasons: list[dict[str, str]] = []
        for target, how in uses:
            if how == "possible":
                reasons.append({"code": "dynamic", "detail": nodes.get(target, {}).get("name", target)})
        if (area := areas.get(key)) and area in area_users:
            reasons.append({"code": "area", "detail": f"{nodes[area]['name']} · {', '.join(sorted(area_users[area]))}"})
        reasons.extend(
            {"code": "yaml", "detail": name} for name, text in sorted(yaml_files.items()) if _named(entity_id, text)
        )
        if incomplete:
            reasons.append({"code": "inventory", "detail": ", ".join(sorted(incomplete))})
        created = getattr(entry, "created_at", None)
        if created and now - created < RECENT:
            reasons.append({"code": "recent", "detail": created.isoformat()})
        if energy and _named(entity_id, energy):
            reasons.append({"code": "energy", "detail": ""})
        own = entry.config_entry_id if entry else None
        for entry_id, text in entries.items():
            title, _, settings = text.partition("\x00")
            if entry_id != own and _named(entity_id, settings):
                reasons.append({"code": "integration", "detail": title})
        verdict = "review" if any(r["code"] in REVIEW for r in reasons) else "indirect" if reasons else "unused"
        items.append(
            {
                "id": entity_id,
                "name": node["name"],
                "kind": node["kind"],
                "path": node.get("path"),
                "status": node.get("status"),
                "verdict": verdict,
                "reasons": reasons,
                "signature": signature(reasons),
            }
        )
    return {"items": items, "incomplete": sorted(incomplete), "counts": counts, "checked": time.time()}


async def async_cached(
    hass: HomeAssistant, key: str, scan: Callable[[HomeAssistant], Awaitable[dict[str, Any]]], force: bool
) -> dict[str, Any]:
    """A scan kept CACHE_SECONDS under hass.data[key], run again when forced or stale."""
    cache = hass.data.get(key)
    if force or cache is None or cache[0] < time.monotonic():
        cache = (time.monotonic() + CACHE_SECONDS, await scan(hass))
        hass.data[key] = cache
    return cache[1]


async def async_usage(hass: HomeAssistant, force: bool = False) -> dict[str, Any]:
    """What nothing is seen to use, with the verdicts and the sources read."""
    found = await async_cached(hass, CACHE_KEY, _scan, force)
    marks = await _checked(hass).load()
    items = []
    for found_item in found["items"]:
        item = dict(found_item)
        mark = marks.get(item["id"])
        item["marked"] = mark is not None and mark == item["signature"]
        if item["marked"] and item["verdict"] == "review":
            item["verdict"] = "unused"
        items.append(item)
    order = ("unused", "review", "indirect")
    items.sort(key=lambda i: (order.index(i["verdict"]), i["name"].lower()))
    totals = {v: sum(i["verdict"] == v for i in items) for v in order}
    return {**found, "items": items, "totals": totals}


async def async_mark(hass: HomeAssistant, entity_id: str, checked: bool) -> bool:
    """Mark an item as checked (its current reasons kept), or no longer."""
    found = (await async_usage(hass))["items"]
    item = next((i for i in found if i["id"] == entity_id), None)
    if item is None:
        return False
    await _checked(hass).set(entity_id, item["signature"] if checked else None)
    return True

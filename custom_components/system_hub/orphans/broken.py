"""Broken references (Cleanup tab): automations, scripts, scenes and dashboards that point at an entity or a device
that no longer exists.

An entity is gone when it has no state and is not in the entity registry (a disabled entity is still there); a device
when it is not in the device registry. Home Assistant tells which entities and devices each automation and script
uses; a scene lists its entities; a dashboard's cards (storage mode) are walked for their `entity` / `entities`
fields. For a gone entity, an entity of the same domain with a close name is suggested (a rename). Read when the tab
asks, kept a few minutes; the references ignored are left out.
"""

from __future__ import annotations

import difflib
import json
import logging
import re
import time
from typing import Any, Final

from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .references import async_dashboards

_LOGGER = logging.getLogger(__name__)

CACHE_KEY: Final = "system_hub_references"
CACHE_SECONDS: Final = 300
# The fields of a dashboard card that hold entity ids
CARD_FIELDS: Final = ("entity", "entities", "camera_image", "entity_id")
# Not entities, though written like one in a card or an action
NOT_ENTITIES: Final = re.compile(r"^(all|none)$")


def _entity_ids(value: Any) -> list[str]:
    """The entity ids of a card field: a string, a list of strings, or a list of rows with an `entity`."""
    if isinstance(value, str):
        return [value]
    found: list[str] = []
    if isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                found.append(item)
            elif isinstance(item, dict) and isinstance(item.get("entity"), str):
                found.append(item["entity"])
    return found


def card_entities(config: Any) -> set[str]:
    """Every entity id a dashboard's configuration names in its cards' entity fields (walked whole)."""
    found: set[str] = set()
    stack = [config]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                if key in CARD_FIELDS:
                    found.update(e for e in _entity_ids(value) if valid_entity_id(e))
                if isinstance(value, (dict, list)):
                    stack.append(value)
        elif isinstance(node, list):
            stack.extend(node)
    return found


class Checker:
    """Whether an entity or a device still exists, and the entity a gone one was probably renamed to."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.entities = er.async_get(hass)
        self.devices = dr.async_get(hass)
        by_domain: dict[str, set[str]] = {}
        for entity_id in [*hass.states.async_entity_ids(), *self.entities.entities]:
            domain, object_id = entity_id.split(".", 1)
            by_domain.setdefault(domain, set()).add(object_id)
        # Sorted once: a suggestion is looked for in them for every entity gone
        self._by_domain: dict[str, list[str]] = {domain: sorted(ids) for domain, ids in by_domain.items()}

    def entity_gone(self, entity_id: str) -> bool:
        if not valid_entity_id(entity_id) or NOT_ENTITIES.match(entity_id.split(".", 1)[1]):
            return False
        return self.hass.states.get(entity_id) is None and self.entities.async_get(entity_id) is None

    def device_gone(self, device_id: str) -> bool:
        return self.devices.async_get(device_id) is None

    def suggestion(self, entity_id: str) -> str | None:
        domain, object_id = entity_id.split(".", 1)
        close = difflib.get_close_matches(object_id, self._by_domain.get(domain, []), n=1, cutoff=0.6)
        return f"{domain}.{close[0]}" if close else None

    def refs(self, entities: set[str], devices: set[str]) -> list[dict[str, Any]]:
        found = [
            {"type": "entity", "id": e, "suggestion": self.suggestion(e)}
            for e in sorted(entities)
            if self.entity_gone(e)
        ]
        found += [{"type": "device", "id": d, "suggestion": None} for d in sorted(devices) if self.device_gone(d)]
        return found


def _items(hass: HomeAssistant, checker: Checker) -> list[dict[str, Any]]:
    """Automations, scripts and scenes with a reference to something gone."""
    from homeassistant.components import automation, script  # noqa: PLC0415 - optional integrations

    items = []
    for state in hass.states.async_all(("automation", "script", "scene")):
        domain = state.domain
        try:
            if domain == "automation":
                refs = checker.refs(
                    set(automation.entities_in_automation(hass, state.entity_id)),
                    set(automation.devices_in_automation(hass, state.entity_id)),
                )
            elif domain == "script":
                refs = checker.refs(
                    set(script.entities_in_script(hass, state.entity_id)),
                    set(script.devices_in_script(hass, state.entity_id)),
                )
            else:
                refs = checker.refs(set(state.attributes.get("entity_id") or []), set())
        except Exception:  # noqa: BLE001 - one item that can't be read must not stop the others
            _LOGGER.debug("Could not read the references of %s", state.entity_id, exc_info=True)
            continue
        if refs:
            object_id = state.entity_id.split(".", 1)[1]
            config_id = state.attributes.get("id")
            edit = {
                "automation": f"/config/automation/edit/{config_id}" if config_id else None,
                "script": f"/config/script/edit/{object_id}",
                "scene": f"/config/scene/edit/{config_id}" if config_id else None,
            }[domain]
            items.append(
                {
                    "kind": domain,
                    "id": state.entity_id,
                    "name": state.name,
                    "edit": edit,
                    "last_triggered": state.attributes.get("last_triggered") if domain != "scene" else None,
                    "refs": refs,
                }
            )
    return items


async def _dashboards(hass: HomeAssistant, checker: Checker) -> list[dict[str, Any]]:
    """The dashboards (storage mode, as for the orphans) whose cards name an entity that is gone."""
    items = []
    for dashboard in await async_dashboards(hass):
        try:
            config = json.loads(dashboard["text"])
        except ValueError:
            continue
        refs = checker.refs(card_entities(config), set())
        if refs:
            items.append(
                {
                    "kind": "dashboard",
                    "id": dashboard["id"],
                    "name": dashboard["name"],
                    "edit": dashboard["path"],
                    "refs": refs,
                }
            )
    return items


def _ignored(item: dict[str, Any], ref: dict[str, Any], ignored: set[str]) -> bool:
    return f"{item['id']}|{ref['id']}" in ignored


async def async_broken_references(hass: HomeAssistant, ignored: list[str], force: bool = False) -> dict[str, Any]:
    """The items with a reference to something gone (ignored ones left out), the most recent first."""
    cache = hass.data.get(CACHE_KEY)
    if force or cache is None or cache[0] < time.monotonic():
        checker = Checker(hass)
        found = _items(hass, checker) + await _dashboards(hass, checker)
        cache = (time.monotonic() + CACHE_SECONDS, found, time.time())
        hass.data[CACHE_KEY] = cache
    skip = set(ignored)
    items = []
    for item in cache[1]:
        refs = [r for r in item["refs"] if not _ignored(item, r, skip)]
        if refs:
            items.append({**item, "refs": refs})
    items.sort(key=lambda i: str(i.get("last_triggered") or ""), reverse=True)
    counts = {
        kind: sum(1 for i in items if i["kind"] == kind) for kind in ("automation", "script", "scene", "dashboard")
    }
    return {
        "items": items,
        "count": sum(len(i["refs"]) for i in items),
        "counts": counts,
        "checked": cache[2],
        "ignored": len(skip),
    }


def cached_count(hass: HomeAssistant, ignored: list[str]) -> int | None:
    """The references broken at the last read (None before the first read): for the Status tab."""
    cache = hass.data.get(CACHE_KEY)
    if cache is None:
        return None
    skip = set(ignored)
    return sum(1 for item in cache[1] for r in item["refs"] if not _ignored(item, r, skip))

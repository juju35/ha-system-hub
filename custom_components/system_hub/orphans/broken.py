"""Broken references (Cleanup tab): automations, scripts, scenes, dashboards, helpers and groups that point at
something that no longer exists.

An entity is gone when it has no state and is not in the entity registry (a disabled entity is still there); a device
when it is not in the device registry; an area, a floor or a label when its registry no longer has it; an action when
no integration offers it (a `notify.*` one is told apart); a zone when its entity is gone; a trigger ID when no trigger
of the automation carries it. Home Assistant tells which entities, devices, areas, floors and labels each automation
and script uses; their configuration is walked for the actions, zones and trigger IDs (a template is never guessed at);
a scene lists its entities; a dashboard's cards (storage and YAML mode) are walked for their `entity` / `entities`
fields; a helper (UI) its source entities (a Bayesian sensor's observations included); a YAML group its members. For a
gone entity or action, one of the same domain with a close name is suggested (a rename). The options of the other
integrations are read for the entities the registry remembers as deleted only (options.py). Read when the tab asks,
kept a few minutes; the references ignored are left out.

The old ID of a device Home Assistant split (one device per integration) is not gone: what names it is listed apart,
with the devices that took over, and never counts as broken. An event trigger that waits for it is a configuration
check (checks.py): it never comes again.
"""

from __future__ import annotations

import difflib
import json
import logging
import re
import time
from typing import Any, Final

from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr

from ..registry_compat import device_entry_ids, split_devices
from .issues import sync_checks
from .lifecycle import Matcher, async_follow, fingerprint, label_names, rules
from .references import async_dashboards

_LOGGER = logging.getLogger(__name__)

CACHE_KEY: Final = "system_hub_references"
CACHE_SECONDS: Final = 300
# The state of each finding followed (new, times back), from the last scan
STATE_KEY: Final = "system_hub_cleanup_state"
# The type of a reference to the old ID of a split device
SPLIT: Final = "split_device"
# The fields of a dashboard card that hold entity ids
CARD_FIELDS: Final = ("entity", "entities", "camera_image", "entity_id")
# Not entities, though written like one in a card or an action
NOT_ENTITIES: Final = re.compile(r"^(all|none)$")
# An action written out (`light.turn_on`), not a template
ACTION: Final = re.compile(r"^[a-z0-9_]+\.[a-z0-9_]+$")
# The kinds of items counted, in the order of the tiles
KINDS: Final = ("automation", "script", "scene", "helper", "group", "integration", "dashboard")
# The helpers set up in the UI and the options holding their source entities
HELPER_SOURCES: Final = {
    "derivative": ("source",),
    "filter": ("entity_id",),
    "group": ("entities",),
    "history_stats": ("entity_id",),
    "integration": ("source",),
    "min_max": ("entity_ids",),
    "statistics": ("entity_id",),
    "switch_as_x": ("entity_id",),
    "threshold": ("entity_id",),
    "trend": ("entity_id",),
    "utility_meter": ("source",),
    "generic_hygrostat": ("humidifier", "target_sensor"),
    "generic_thermostat": ("heater", "target_sensor"),
    "mold_indicator": ("indoor_temp_sensor", "indoor_humidity_sensor", "outdoor_temp_sensor"),
    # Sources in subentries (observations) or in templates: read by helper_sources / helper_templates.
    "bayesian": (),
    "template": (),
}
# Options of a template helper that are not templates
_NOT_TEMPLATES: Final = frozenset(
    {"name", "template_type", "device_class", "unit_of_measurement", "state_class", "device_id", "code_format"}
)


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


def helper_sources(entry: Any) -> set[str]:
    """The source entities a UI helper names in its fields, and a Bayesian sensor in its observations."""
    found: set[str] = set()
    for key in HELPER_SOURCES.get(entry.domain, ()):
        found.update(_entity_ids(entry.options.get(key, entry.data.get(key))))
    if entry.domain == "bayesian":
        for subentry in (getattr(entry, "subentries", None) or {}).values():
            found.update(_entity_ids(subentry.data.get("entity_id")))
    return {source for source in found if isinstance(source, str) and source}


def helper_templates(entry: Any) -> list[str]:
    """The text of a template helper's templates and actions, and of a Bayesian sensor's template observations.

    Never rendered: an entity ID read from it is a possible reference, not a certain one.
    """
    texts: list[str] = []

    def walk(value: Any, key: str = "") -> None:
        if isinstance(value, str):
            if key not in _NOT_TEMPLATES:
                texts.append(value)
        elif isinstance(value, dict):
            for child_key, child in value.items():
                walk(child, str(child_key))
        elif isinstance(value, list):
            for child in value:
                walk(child, key)

    if entry.domain == "template":
        walk(dict(entry.options))
    elif entry.domain == "bayesian":
        for subentry in (getattr(entry, "subentries", None) or {}).values():
            walk(subentry.data.get("value_template"), "value_template")
    return texts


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

    def split_into(self, device_id: str) -> list[dict[str, Any]]:
        """The devices a split one became: id, name, integration."""
        rows = []
        for device in split_devices(self.devices, device_id):
            entries = (self.hass.config_entries.async_get_entry(e) for e in device_entry_ids(device))
            rows.append(
                {
                    "id": device.id,
                    "name": device.name_by_user or device.name or device.id,
                    "integration": next((e.domain for e in entries if e is not None), None),
                }
            )
        return sorted(rows, key=lambda r: (r["name"].casefold(), r["integration"] or ""))

    def split_refs(self, devices: set[str], config: Any) -> list[dict[str, Any]]:
        """The old IDs of split devices among `devices`; one named in an event trigger only is left to the checks."""
        events, elsewhere = _device_uses(config)
        return [
            {"type": SPLIT, "id": d, "suggestion": None, "devices": into}
            for d in sorted(devices)
            if (d not in events or d in elsewhere) and (into := self.split_into(d))
        ]

    def suggestion(self, entity_id: str) -> str | None:
        domain, object_id = entity_id.split(".", 1)
        close = difflib.get_close_matches(object_id, self._by_domain.get(domain, []), n=1, cutoff=0.6)
        return f"{domain}.{close[0]}" if close else None

    def action_gone(self, action: str) -> bool:
        """No integration offers it: a typo or a renamed action of a loaded integration, or a removed one. An
        integration that is set up but not loaded (retrying, disabled) may offer it once back: not gone."""
        domain, service = action.split(".", 1)
        if self.hass.services.has_service(domain, service):
            return False
        return domain in self.hass.config.components or not self.hass.config_entries.async_entries(domain)

    def action_suggestion(self, action: str) -> str | None:
        domain, service = action.split(".", 1)
        close = difflib.get_close_matches(service, sorted(self.hass.services.async_services().get(domain, {})), n=1)
        return f"{domain}.{close[0]}" if close else None

    def refs(
        self,
        entities: set[str],
        devices: set[str],
        places: dict[str, set[str]] | None = None,
        config: Any = None,
    ) -> list[dict[str, Any]]:
        """What is gone among what an item uses: entities, devices, its places ({"area": ids, …}) and, read in its
        configuration, its actions, zones and trigger IDs."""
        # A zone is told apart from the other entities (Home Assistant lists a zone trigger's zone with them)
        zones = (_zones(config) if config is not None else set()) | {e for e in entities if e.startswith("zone.")}
        entities = entities - zones
        found = [
            {"type": "entity", "id": e, "suggestion": self.suggestion(e)}
            for e in sorted(entities)
            if self.entity_gone(e)
        ]
        found += [{"type": "device", "id": d, "suggestion": None} for d in sorted(devices) if self.device_gone(d)]
        gone = {
            "area": lambda i: ar.async_get(self.hass).async_get_area(i) is None,
            "floor": lambda i: fr.async_get(self.hass).async_get_floor(i) is None,
            "label": lambda i: lr.async_get(self.hass).async_get_label(i) is None,
        }
        for kind, ids in (places or {}).items():
            found += [{"type": kind, "id": i, "suggestion": None} for i in sorted(ids) if gone[kind](i)]
        found += [{"type": "zone", "id": z, "suggestion": None} for z in sorted(zones) if self.entity_gone(z)]
        if config is not None:
            for action in sorted(_actions(config)):
                if self.action_gone(action):
                    kind = "notify" if action.startswith("notify.") else "action"
                    found.append({"type": kind, "id": action, "suggestion": self.action_suggestion(action)})
            ids = _trigger_ids(config)
            found += [
                {"type": "trigger_id", "id": t, "suggestion": None, "known": sorted(ids)}
                for t in sorted(_trigger_id_conditions(config) - ids)
            ]
        return found


def _walk(node: Any):
    """Every dictionary in a configuration, walked whole."""
    stack = [node]
    seen: set[int] = set()
    while stack:
        item = stack.pop()
        if id(item) in seen:
            continue
        seen.add(id(item))
        if isinstance(item, dict):
            yield item
            stack.extend(v for v in item.values() if isinstance(v, (dict, list)))
        elif isinstance(item, list):
            stack.extend(v for v in item if isinstance(v, (dict, list)))


def _device_uses(config: Any) -> tuple[set[str], set[str]]:
    """The device IDs a configuration names: those its event triggers wait for, and those named anywhere else."""
    nodes = list(_walk(config)) if config is not None else []
    waited = [
        data
        for node in nodes
        if "event" in (node.get("trigger"), node.get("platform")) and isinstance(data := node.get("event_data"), dict)
    ]
    skip = {id(data) for data in waited}

    def named(items: list[dict[str, Any]]) -> set[str]:
        values = (item.get("device_id") for item in items)
        return {v for value in values for v in (value if isinstance(value, list) else [value]) if isinstance(v, str)}

    return named(waited), named([node for node in nodes if id(node) not in skip])


def _actions(config: Any) -> set[str]:
    """The actions a configuration calls by name (`action:` or the former `service:`), templates left out."""
    found: set[str] = set()
    for item in _walk(config):
        for key in ("action", "service"):
            value = item.get(key)
            if isinstance(value, str) and ACTION.match(value):
                found.add(value)
    return found


def _zones(config: Any) -> set[str]:
    """The zones a configuration names (zone triggers and conditions)."""
    found: set[str] = set()
    for item in _walk(config):
        value = item.get("zone")
        for zone in value if isinstance(value, list) else [value]:
            if isinstance(zone, str) and zone.startswith("zone.") and valid_entity_id(zone):
                found.add(zone)
    return found


def _trigger_ids(config: Any) -> set[str]:
    """The IDs the triggers of an automation carry (`triggers:` or the former `trigger:`)."""
    if not isinstance(config, dict):
        return set()
    triggers = config.get("triggers", config.get("trigger")) or []
    if isinstance(triggers, dict):
        triggers = [triggers]

    def flatten(items: Any):
        for item in items if isinstance(items, list) else [items]:
            if isinstance(item, dict):
                if "triggers" in item:
                    yield from flatten(item["triggers"])
                else:
                    yield item

    return {str(item.get("id", position)) for position, item in enumerate(flatten(triggers))}


def _trigger_id_conditions(config: Any) -> set[str]:
    """The trigger IDs its `trigger` conditions test (an automation without trigger IDs tests none)."""
    if not isinstance(config, dict) or ("triggers" not in config and "trigger" not in config):
        return set()
    found: set[str] = set()
    for item in _walk({k: v for k, v in config.items() if k not in ("triggers", "trigger")}):
        if item.get("condition") == "trigger":
            ids = item.get("id")
            for one in ids if isinstance(ids, list) else [ids]:
                if one is not None and not (isinstance(one, str) and "{{" in one):
                    found.add(str(one))
    return found


def _raw_config(hass: HomeAssistant, domain: str, entity_id: str) -> Any:
    """The configuration of an automation or a script as written, or None."""
    component = hass.data.get(domain)
    entity = component.get_entity(entity_id) if component is not None and hasattr(component, "get_entity") else None
    return getattr(entity, "raw_config", None)


def _items(hass: HomeAssistant, checker: Checker) -> list[dict[str, Any]]:
    """Automations, scripts and scenes with a reference to something gone."""
    from homeassistant.components import automation, script  # noqa: PLC0415 - optional integrations

    items = []
    for state in hass.states.async_all(("automation", "script", "scene")):
        domain = state.domain
        try:
            raw = _raw_config(hass, domain, state.entity_id) if domain != "scene" else None
            if domain == "automation":
                devices = set(automation.devices_in_automation(hass, state.entity_id))
                refs = checker.refs(
                    set(automation.entities_in_automation(hass, state.entity_id)),
                    devices,
                    {
                        "area": set(automation.areas_in_automation(hass, state.entity_id)),
                        "floor": set(automation.floors_in_automation(hass, state.entity_id)),
                        "label": set(automation.labels_in_automation(hass, state.entity_id)),
                    },
                    raw,
                ) + checker.split_refs(devices, raw)
            elif domain == "script":
                devices = set(script.devices_in_script(hass, state.entity_id))
                refs = checker.refs(
                    set(script.entities_in_script(hass, state.entity_id)),
                    devices,
                    {
                        "area": set(script.areas_in_script(hass, state.entity_id)),
                        "floor": set(script.floors_in_script(hass, state.entity_id)),
                        "label": set(script.labels_in_script(hass, state.entity_id)),
                    },
                    raw,
                ) + checker.split_refs(devices, raw)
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
                    # Written by Home Assistant's editors (automations.yaml, scripts.yaml, scenes.yaml): a guided repair
                    "fixable": bool(edit),
                    "last_triggered": state.attributes.get("last_triggered") if domain != "scene" else None,
                    "refs": refs,
                }
            )
    return items


def _helpers(hass: HomeAssistant, checker: Checker) -> list[dict[str, Any]]:
    """The helpers set up in the UI whose source entity is gone, and the YAML groups with a member gone."""
    items = []
    for domain in HELPER_SOURCES:
        for entry in hass.config_entries.async_entries(domain):
            sources = helper_sources(entry)
            refs = [{**r, "type": "source"} for r in checker.refs(sources, set())]
            if refs:
                items.append(
                    {
                        "kind": "helper",
                        "id": entry.entry_id,
                        "name": entry.title,
                        "domain": domain,
                        "edit": f"/config/integrations/integration/{domain}",
                        "refs": refs,
                    }
                )
    registry = er.async_get(hass)
    for state in hass.states.async_all("group"):
        entry = registry.async_get(state.entity_id)
        if entry is not None and entry.config_entry_id:
            continue  # a group helper of the UI: read above
        members = {m for m in state.attributes.get("entity_id") or [] if isinstance(m, str)}
        refs = [{**r, "type": "member"} for r in checker.refs(members, set())]
        if refs:
            items.append({"kind": "group", "id": state.entity_id, "name": state.name, "edit": None, "refs": refs})
    return items


def _dashboards(dashboards: list[dict[str, Any]], checker: Checker) -> list[dict[str, Any]]:
    """The dashboards (storage mode, as for the orphans) whose cards name an entity that is gone."""
    items = []
    for dashboard in dashboards:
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
                    "fixable": dashboard.get("mode") == "storage",
                    "refs": refs,
                }
            )
    return items


def _options(hass: HomeAssistant) -> dict[str, Any]:
    """The Cleanup module's settings (snoozes, exclusion rules), read at each call: a change needs no reload."""
    from ..const import DOMAIN, MODULE_ORPHANS  # noqa: PLC0415

    entries = hass.config_entries.async_entries(DOMAIN)
    value = entries[0].options.get(MODULE_ORPHANS) if entries else None
    return value if isinstance(value, dict) else {}


def _sorted_out(
    hass: HomeAssistant, cache: tuple, ignored: list[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """The items with their shown references, the shown checks, and what is hidden (and why)."""
    matcher = Matcher(hass, ignored, _options(hass))
    items: list[dict[str, Any]] = []
    hidden: list[dict[str, Any]] = []
    for item in cache[1]:
        refs = []
        for ref in item["refs"]:
            key, print_ = f"{item['id']}|{ref['id']}", fingerprint(ref)
            why = matcher.why(key, item["id"], item["name"], ref["type"], print_)
            row = {**ref, "key": key, "fp": print_}
            if why is None:
                refs.append(row)
            else:
                hidden.append(
                    {
                        "kind": "ref",
                        "key": key,
                        "fp": print_,
                        "name": item["name"],
                        "what": ref["type"],
                        "id": ref["id"],
                        **why,
                    }
                )
        if refs:
            items.append({**item, "refs": refs, "labels": label_names(hass, item["id"])})
    checks = []
    for row in cache[3]:
        key, print_ = f"{row['source']}|{row['code']}|{row['id']}", fingerprint(row)
        why = (
            None if row["code"] == "incomplete" else matcher.why(key, row["source"], row["source"], row["code"], print_)
        )
        if why is None:
            checks.append({**row, "key": key, "fp": print_, "labels": label_names(hass, row["source"])})
        else:
            hidden.append(
                {
                    "kind": "check",
                    "key": key,
                    "fp": print_,
                    "name": row["source"],
                    "what": row["code"],
                    "id": row["id"],
                    **why,
                }
            )
    return items, checks, hidden


def _parted(items: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The items with what is broken, and those that name the old ID of a split device."""

    def only(split: bool) -> list[dict[str, Any]]:
        rows = [{**i, "refs": [r for r in i["refs"] if (r["type"] == SPLIT) is split]} for i in items]
        return [row for row in rows if row["refs"]]

    return only(False), only(True)


async def async_broken_references(hass: HomeAssistant, ignored: list[str], force: bool = False) -> dict[str, Any]:
    """The items with a reference to something gone (ignored, snoozed and excluded ones left out), the most recent
    first, and what is hidden with why."""
    cache = hass.data.get(CACHE_KEY)
    fresh = False
    if force or cache is None or cache[0] < time.monotonic():
        from .checks import async_checks  # noqa: PLC0415
        from .options import deleted_in_options  # noqa: PLC0415

        checker = Checker(hass)

        errors: list[str] = []
        dashboards = await async_dashboards(hass, errors=errors)
        found = _items(hass, checker) + _helpers(hass, checker) + deleted_in_options(hass, checker)
        found += _dashboards(dashboards, checker)
        checks = await async_checks(hass, checker, dashboards)
        checks.extend(
            {"source": name, "id": "Lovelace", "code": "incomplete", "confidence": "incomplete", "edit": None}
            for name in errors
        )
        cache = (time.monotonic() + CACHE_SECONDS, found, time.time(), checks)
        hass.data[CACHE_KEY] = cache
        fresh = True
    items, checks, hidden = _sorted_out(hass, cache, ignored)
    items, split = _parted(items)
    if fresh:
        # Followed: the broken references and the confirmed checks; what was hidden on purpose is not "cleared"
        followed = {r["key"]: f"{i['name']} · {r['id']}" for i in items for r in i["refs"]}
        followed |= {c["key"]: f"{c['source']} · {c['id']}" for c in checks if c["confidence"] == "confirmed"}
        hass.data[STATE_KEY] = await async_follow(hass, followed, {h["key"] for h in hidden})
    states = hass.data.get(STATE_KEY) or {}
    for item in items:
        item["refs"] = [{**r, **({"state": states[r["key"]]} if r["key"] in states else {})} for r in item["refs"]]
    checks = [{**c, **({"state": states[c["key"]]} if c["key"] in states else {})} for c in checks]
    items.sort(key=lambda i: str(i.get("last_triggered") or ""), reverse=True)
    counts = {kind: sum(1 for i in items if i["kind"] == kind) for kind in KINDS}
    types: dict[str, int] = {}
    for item in items:
        for ref in item["refs"]:
            types[ref["type"]] = types.get(ref["type"], 0) + 1
    sync_checks(hass, checks)
    return {
        "checks": checks,
        "items": items,
        "split": split,
        "count": sum(len(i["refs"]) for i in items),
        "counts": counts,
        "types": types,
        "checked": cache[2],
        "ignored": sum(1 for h in hidden if h["reason"] == "ignored"),
        "hidden": hidden,
        "rules": rules(_options(hass)),
    }


def cached_count(hass: HomeAssistant, ignored: list[str]) -> int | None:
    """The references broken at the last read, those hidden left out (None before the first read): for the Status
    tab."""
    cache = hass.data.get(CACHE_KEY)
    if cache is None:
        return None
    items, _checks, _hidden = _sorted_out(hass, cache, ignored)
    return sum(len(item["refs"]) for item in _parted(items)[0])

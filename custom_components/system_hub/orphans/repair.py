"""Guided repairs (Cleanup → Broken references): a gone entity or action replaced, or removed, where it is written.

Only what Home Assistant's own editors write is changed: the automations of `automations.yaml`, the scripts of
`scripts.yaml`, the scenes of `scenes.yaml` and the dashboards in storage mode. A YAML dashboard, a package, a helper or
a group is only pointed at (its file or editor). A template is never rewritten.

Before writing, the item is read again and compared with what the preview showed (its hash): if it changed meanwhile,
nothing is written. A copy of the item as it was is kept in `.storage/system_hub.repair_backup` (the last repairs),
so a repair can be undone while the item is still as the repair left it. The item is then reloaded and the
references scanned again.
"""

from __future__ import annotations

import asyncio
import copy
import difflib
import hashlib
import json
import logging
import time
import uuid
from typing import Any, Final

from homeassistant.config import AUTOMATION_CONFIG_PATH, SCENE_CONFIG_PATH, SCRIPT_CONFIG_PATH
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util.file import write_utf8_file_atomic
from homeassistant.util.yaml import dump, load_yaml

from .broken import ACTION, CACHE_KEY, async_broken_references

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY: Final = "system_hub.repair_backup"
STORAGE_VERSION: Final = 1
# Repairs kept for an undo
KEEP: Final = 20
# Lines of a diff sent to the panel (per item)
DIFF_LINES: Final = 60
LOCK_KEY: Final = "system_hub_repair_lock"
# The reference types a repair can rewrite: an entity, or an action written out
ENTITY_TYPES: Final = frozenset({"entity"})
ACTION_TYPES: Final = frozenset({"action", "notify"})
FILES: Final = {"automation": AUTOMATION_CONFIG_PATH, "script": SCRIPT_CONFIG_PATH, "scene": SCENE_CONFIG_PATH}

# Why an item can't be repaired here (the panel words them)
NOT_IN_FILE: Final = "not_in_file"
YAML_DASHBOARD: Final = "yaml_dashboard"
UNREADABLE: Final = "unreadable"
NOT_SUPPORTED: Final = "not_supported"


class RepairError(HomeAssistantError):
    """A repair refused: `code` tells why."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _hash(config: Any) -> str:
    return hashlib.sha256(json.dumps(config, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _dynamic(value: str) -> bool:
    return "{{" in value or "{%" in value


def rewrite(config: Any, old: str, new: str | None, kind: str) -> tuple[Any, list[str], bool]:
    """The configuration with `old` replaced by `new` (removed when None), where it was changed, and whether removing
    is possible (every place is a list item: a field holding only it can't be emptied).

    An entity is matched as a whole value, in a list or in a comma-separated field; an action only under `action:` or
    `service:`. Templates and keys are left alone.
    """
    paths: list[str] = []
    removable = True

    def walk(node: Any, where: str, key: str) -> Any:
        nonlocal removable
        if isinstance(node, dict):
            return {k: walk(v, f"{where}.{k}" if where else str(k), str(k)) for k, v in node.items()}
        if isinstance(node, list):
            out = []
            for i, item in enumerate(node):
                if isinstance(item, str) and _matches(item, key):
                    paths.append(f"{where}[{i}]")
                    if new is not None:
                        out.append(new)
                    continue
                out.append(walk(item, f"{where}[{i}]", key))
            return out
        if isinstance(node, str) and not _dynamic(node):
            if _matches(node, key):
                paths.append(where)
                removable = False
                return new if new is not None else node
            if kind == "entity" and "," in node and old in [p.strip() for p in node.split(",")]:
                paths.append(where)
                parts = [p.strip() for p in node.split(",")]
                kept = [new if p == old else p for p in parts if p != old or new is not None]
                if not kept:
                    removable = False
                    return node
                return ", ".join(kept)
        return node

    def _matches(value: str, key: str) -> bool:
        if value != old:
            return False
        return kind == "entity" or key in ("action", "service")

    result = walk(config, "", "")
    return result, paths, removable and bool(paths)


def _diff(before: Any, after: Any) -> list[list[str]]:
    """The changed lines of the item's YAML, with two lines around each: [["-", text] | ["+", …] | [" ", …] | ["…"]]."""
    lines = difflib.unified_diff(dump(before).splitlines(), dump(after).splitlines(), lineterm="", n=2)
    out: list[list[str]] = []
    for line in list(lines)[2:]:
        if line.startswith("@@"):
            if out:
                out.append(["…", ""])
            continue
        out.append([line[0], line[1:]])
    return out[:DIFF_LINES]


def _lock(hass: HomeAssistant) -> asyncio.Lock:
    lock = hass.data.get(LOCK_KEY)
    if lock is None:
        lock = hass.data[LOCK_KEY] = asyncio.Lock()
    return lock


def _dashboard(hass: HomeAssistant, dashboard_id: str) -> Any:
    lovelace = hass.data.get("lovelace")
    dashboards = lovelace.get("dashboards") if isinstance(lovelace, dict) else getattr(lovelace, "dashboards", None)
    dashboards = dashboards or {}
    if dashboard_id in dashboards:
        return dashboards[dashboard_id]
    # The default dashboard: under None (the "lovelace" key, when there is one, comes first, as in the scan)
    return dashboards.get(None) if dashboard_id == "lovelace" else None


class Target:
    """One item to repair: where its configuration is read and written."""

    def __init__(self, hass: HomeAssistant, kind: str, item_id: str) -> None:
        self.hass = hass
        self.kind = kind
        self.item_id = item_id
        state = hass.states.get(item_id) if kind in FILES else None
        self.name = (state.name if state else None) or item_id
        self.key: str | None = None
        if kind == "script":
            self.key = item_id.split(".", 1)[1] if item_id.startswith("script.") else None
        elif kind in ("automation", "scene"):
            self.key = state.attributes.get("id") if state else None

    async def read(self) -> Any:
        """The item's configuration as written (raises RepairError when it can't be repaired here)."""
        if self.kind == "dashboard":
            dashboard = _dashboard(self.hass, self.item_id)
            if dashboard is None:
                raise RepairError(NOT_SUPPORTED)
            if getattr(dashboard, "mode", None) != "storage":
                raise RepairError(YAML_DASHBOARD)
            try:
                return await dashboard.async_load(False)
            except Exception as err:  # noqa: BLE001 - an auto-generated dashboard has nothing stored
                raise RepairError(UNREADABLE) from err
        if self.kind not in FILES:
            raise RepairError(NOT_SUPPORTED)
        if not self.key:
            raise RepairError(NOT_IN_FILE)
        data = await self._file()
        if self.kind == "script":
            value = data.get(self.key) if isinstance(data, dict) else None
        else:
            value = (
                next((v for v in data if isinstance(v, dict) and v.get("id") == self.key), None)
                if isinstance(data, list)
                else None
            )
        if not isinstance(value, dict):
            raise RepairError(NOT_IN_FILE)
        return value

    async def _file(self) -> Any:
        path = self.hass.config.path(FILES[self.kind])

        def read() -> Any:
            try:
                return load_yaml(path)
            except FileNotFoundError:
                return None

        try:
            return await self.hass.async_add_executor_job(read)
        except HomeAssistantError as err:  # a !secret, or a file that isn't YAML
            raise RepairError(UNREADABLE) from err

    async def write(self, config: Any) -> None:
        """The item written back in its place; the rest of the file untouched (as Home Assistant's editors do)."""
        if self.kind == "dashboard":
            await _dashboard(self.hass, self.item_id).async_save(config)
            return
        data = await self._file()
        if self.kind == "script":
            data[self.key] = config
        else:
            for index, value in enumerate(data):
                if isinstance(value, dict) and value.get("id") == self.key:
                    data[index] = config
        path = self.hass.config.path(FILES[self.kind])
        await self.hass.async_add_executor_job(lambda: write_utf8_file_atomic(path, dump(data)))

    async def reload(self) -> None:
        if self.kind == "automation":
            await self.hass.services.async_call("automation", "reload", {"id": self.key}, blocking=True)
        elif self.kind in ("script", "scene"):
            await self.hass.services.async_call(self.kind, "reload", blocking=True)


def _check_new(hass: HomeAssistant, kind: str, old: str, new: str | None) -> None:
    """A replacement must exist and be of the same kind: an entity of the same domain, an action offered."""
    if new is None:
        return
    if kind == "entity":
        exists = hass.states.get(new) is not None or er.async_get(hass).async_get(new) is not None
        if not valid_entity_id(new) or not exists or new.split(".", 1)[0] != old.split(".", 1)[0]:
            raise RepairError("bad_replacement")
    elif not ACTION.match(new) or not hass.services.has_service(*new.split(".", 1)):
        raise RepairError("bad_replacement")


def _family(ref_type: str) -> str:
    if ref_type in ENTITY_TYPES:
        return "entity"
    if ref_type in ACTION_TYPES:
        return "action"
    raise RepairError(NOT_SUPPORTED)


def _places(hass: HomeAssistant, old: str) -> list[tuple[str, str]]:
    """The items of the last scan with `old` among their broken references (kind, id)."""
    cache = hass.data.get(CACHE_KEY)
    if cache is None:
        return []
    return [(item["kind"], item["id"]) for item in cache[1] if any(ref["id"] == old for ref in item["refs"])]


async def async_preview(
    hass: HomeAssistant, kind: str, item_id: str, ref_type: str, old: str, new: str | None, everywhere: bool
) -> dict[str, Any]:
    """What a repair would write: per item its diff and hash, and the items it can't change here (and why)."""
    family = _family(ref_type)
    _check_new(hass, family, old, new)
    places = [(kind, item_id)]
    others = [p for p in _places(hass, old) if p != (kind, item_id)]
    if everywhere:
        places += others
    targets: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    for place_kind, place_id in places:
        target = Target(hass, place_kind, place_id)
        try:
            before = await target.read()
        except RepairError as err:
            blocked.append({"kind": place_kind, "id": place_id, "name": target.name, "reason": err.code})
            continue
        after, paths, removable = rewrite(before, old, new, family)
        if not paths:
            blocked.append({"kind": place_kind, "id": place_id, "name": target.name, "reason": "not_found"})
            continue
        if new is None and not removable:
            blocked.append({"kind": place_kind, "id": place_id, "name": target.name, "reason": "not_removable"})
            continue
        targets.append(
            {
                "kind": place_kind,
                "id": place_id,
                "name": target.name,
                "hash": _hash(before),
                "paths": paths,
                "diff": _diff(before, after),
                "removable": removable,
            }
        )
    return {"old": old, "new": new, "targets": targets, "blocked": blocked, "others": len(others)}


async def _store(hass: HomeAssistant) -> tuple[Store, list[dict[str, Any]]]:
    store: Store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    data = await store.async_load() or {}
    return store, list(data.get("repairs") or [])


async def _rescan(hass: HomeAssistant, entry: Any, places: list[tuple[str, str]], old: str) -> int:
    """The broken references read again; how many of `old` are left in the items repaired."""
    hass.data.pop(CACHE_KEY, None)
    result = await async_broken_references(hass, entry.runtime_data.ignored_references(), True)
    wanted = set(places)
    return sum(
        1 for item in result["items"] if (item["kind"], item["id"]) in wanted for r in item["refs"] if r["id"] == old
    )


async def async_apply(
    hass: HomeAssistant, entry: Any, ref_type: str, old: str, new: str | None, targets: list[dict[str, str]]
) -> dict[str, Any]:
    """The repair written item by item, each one only if it is still as the preview showed it."""
    family = _family(ref_type)
    _check_new(hass, family, old, new)
    done: list[dict[str, Any]] = []
    changed: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    backup: list[dict[str, Any]] = []
    async with _lock(hass):
        for wanted in targets:
            target = Target(hass, wanted["kind"], wanted["id"])
            row = {"kind": target.kind, "id": target.item_id, "name": target.name}
            try:
                before = await target.read()
                if _hash(before) != wanted["hash"]:
                    changed.append(row)
                    continue
                after, paths, removable = rewrite(before, old, new, family)
                if not paths or (new is None and not removable):
                    changed.append(row)
                    continue
                await target.write(after)
            except RepairError as err:
                failed.append({**row, "reason": err.code})
                continue
            except Exception as err:  # noqa: BLE001 - one item that can't be written must not stop the others
                _LOGGER.warning("Could not repair %s: %s", target.item_id, err)
                failed.append({**row, "reason": "write_failed"})
                continue
            backup.append({**row, "before": copy.deepcopy(before), "after": _hash(after)})
            done.append(row)
        repair_id = None
        if backup:
            repair_id = uuid.uuid4().hex
            store, repairs = await _store(hass)
            repairs = [{"id": repair_id, "at": time.time(), "old": old, "new": new, "items": backup}, *repairs][:KEEP]
            await store.async_save({"repairs": repairs})
    for row in done:
        try:
            await Target(hass, row["kind"], row["id"]).reload()
        except Exception as err:  # noqa: BLE001 - written: the reload is told, not undone
            _LOGGER.warning("Could not reload %s after a repair: %s", row["id"], err)
            failed.append({**row, "reason": "reload_failed"})
    left = await _rescan(hass, entry, [(r["kind"], r["id"]) for r in done], old) if done else 0
    return {"done": done, "changed": changed, "failed": failed, "repair": repair_id, "left": left}


async def async_undo(hass: HomeAssistant, entry: Any, repair_id: str) -> dict[str, Any]:
    """A repair taken back: each item restored only if it is still as the repair left it."""
    done: list[dict[str, Any]] = []
    changed: list[dict[str, Any]] = []
    async with _lock(hass):
        store, repairs = await _store(hass)
        repair = next((r for r in repairs if r["id"] == repair_id), None)
        if repair is None:
            raise RepairError("unknown_repair")
        for item in repair["items"]:
            target = Target(hass, item["kind"], item["id"])
            row = {"kind": target.kind, "id": target.item_id, "name": item.get("name") or target.name}
            try:
                current = await target.read()
                if _hash(current) != item["after"]:
                    changed.append(row)
                    continue
                await target.write(item["before"])
            except RepairError:
                changed.append(row)
                continue
            done.append(row)
        await store.async_save({"repairs": [r for r in repairs if r["id"] != repair_id]})
    for row in done:
        try:
            await Target(hass, row["kind"], row["id"]).reload()
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not reload %s after an undo: %s", row["id"], err)
    if done:
        await _rescan(hass, entry, [], repair["old"])
    return {"done": done, "changed": changed}


async def async_restore_points(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The repairs that can still be taken back, newest first: when, what was replaced, and which items."""
    _, repairs = await _store(hass)
    return [
        {
            "id": r["id"],
            "at": r.get("at"),
            "old": r.get("old"),
            "new": r.get("new"),
            "items": [{"kind": i.get("kind"), "id": i.get("id"), "name": i.get("name")} for i in r.get("items", [])],
        }
        for r in repairs
    ]

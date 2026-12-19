"""Leftovers (Cleanup tab): what stays behind once nothing uses it.

- Dashboard resources (storage mode) whose file is gone (`/local/…` under `www/`, `/hacsfiles/…` under
  `www/community/`), and resources loaded twice (different URLs for the same local file).
- Files of `www/` that nothing names: not a dashboard, a resource, a theme, an automation nor a script, nor any YAML
  file of the configuration. A card folder of `www/community/` counts as one item, used when a resource loads it.
- Blueprints that no automation or script uses.
- Custom integrations installed that nothing sets up (no entry, not loaded), and those Home Assistant refuses to load
  (a manifest without a version).
- Labels nothing carries, areas with no device nor entity, floors with no area.

Read when the view asks, in an executor for the files, kept a few minutes. Removing asks first in the panel; files are
only ever removed under `www/` and `blueprints/`, the resolved path checked again.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any, Final
from urllib.parse import unquote

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr

from ..batteries.const import CONF_INCLUDED_LABELS
from ..const import DOMAIN, MODULE_BATTERIES
from ..registry_compat import all_devices, loaded_domains
from .issues import sync_resources
from .references import async_dashboards

_LOGGER = logging.getLogger(__name__)

CACHE_KEY: Final = "system_hub_leftovers"
CACHE_SECONDS: Final = 300
# The files of www/ looked at, at most: a folder of photos must not take minutes
MAX_FILES: Final = 5000
# The YAML files of the configuration read for names, and how much of each
MAX_YAML: Final = 400
MAX_YAML_BYTES: Final = 2_000_000
KINDS: Final = ("resource", "file", "blueprint", "integration", "label", "area", "floor")
# What Home Assistant keeps in .storage (persons' pictures, UI-made helpers, integrations' options) is read too, the
# biggest files left out; and the text files of www/ (a page of www/ loading a script next to it)
MAX_STORAGE_FILE: Final = 5_000_000
MAX_STORAGE_BYTES: Final = 30_000_000
WWW_TEXT: Final = frozenset({".html", ".htm", ".js", ".mjs", ".css", ".json", ".svg", ".txt", ".yaml", ".yml"})
MAX_WWW_TEXT: Final = 1_000_000
SKIP_DIRS: Final = {".storage", ".cloud", "custom_components", "deps", "tts", "www", "node_modules", ".git", "backups"}


def _resource_file(config_dir: Path, url: str) -> Path | None:
    """The file a resource address points at, when it is one of the configuration's (else None: not checked)."""
    path = unquote(url.split("?", 1)[0].split("#", 1)[0])
    if ".." in path.split("/") or "//" in path or "\x00" in path:
        return None
    if path.startswith("/local/"):
        return config_dir / "www" / path.removeprefix("/local/")
    if path.startswith("/hacsfiles/"):
        return config_dir / "www" / "community" / path.removeprefix("/hacsfiles/")
    return None


def _card_folder(url: str) -> str | None:
    """The folder of www/community/ a resource loads, or None."""
    path = unquote(url.split("?", 1)[0].split("#", 1)[0])
    for prefix in ("/hacsfiles/", "/local/community/"):
        if path.startswith(prefix):
            return path.removeprefix(prefix).split("/", 1)[0] or None
    return None


def _yaml_text(config_dir: Path) -> str:
    """The YAML files of the configuration, read for the names they hold (bounded)."""
    return "\n".join(_yaml_text_by_file(config_dir, secrets=True).values())


def _yaml_text_by_file(config_dir: Path, *, secrets: bool = False) -> dict[str, str]:
    """The same, by file (its path from the configuration folder); the secrets only when asked."""
    parts: dict[str, str] = {}
    total = 0
    count = 0
    stack = [config_dir]
    while stack:
        folder = stack.pop()
        children = sorted(folder.iterdir())
        for child in children:
            if child.is_dir():
                if not child.is_symlink() and child.name not in SKIP_DIRS and not child.name.startswith("."):
                    stack.append(child)
            elif child.suffix in (".yaml", ".yml"):
                if count >= MAX_YAML or total + child.stat().st_size > MAX_YAML_BYTES:
                    raise OSError("YAML scan limit reached")
                text = child.read_text(encoding="utf-8", errors="replace")
                if secrets or child.name != "secrets.yaml":
                    parts[str(child.relative_to(config_dir))] = text
                total += len(text)
                count += 1
    return parts


def _storage_text(config_dir: Path) -> str:
    """Read storage references within bounds. A partial scan cannot authorise removal."""
    parts: list[str] = []
    total = 0
    storage = config_dir / ".storage"
    try:
        files = sorted(f for f in storage.iterdir() if f.is_file())
    except FileNotFoundError:
        return ""
    for file in files:
        size = file.stat().st_size
        if size > MAX_STORAGE_FILE or total + size > MAX_STORAGE_BYTES:
            raise OSError("Storage scan limit reached")
        parts.append(file.read_text(encoding="utf-8", errors="replace"))
        total += size
    return "\n".join(parts)


def _www_texts(www: Path, community: Path) -> dict[Path, str]:
    """The text files of www/ (outside the card folders), for the files they name."""
    texts: dict[Path, str] = {}
    for file in www.rglob("*"):
        if file.suffix.lower() not in WWW_TEXT or community in file.parents or not file.is_file():
            continue
        if file.stat().st_size > MAX_WWW_TEXT:
            raise OSError("Web file scan limit reached")
        texts[file] = file.read_text(encoding="utf-8", errors="replace")
    return texts


def _references(text: str) -> str:
    """Keep both literal names and URL-encoded references to them."""
    return text if "%" not in text else text + "\n" + unquote(text)


def _scan_files(config_dir: Path, corpus: str, folders_used: set[str]) -> tuple[list[dict[str, Any]], bool]:
    """The files of www/ nothing names, and the card folders of www/community/ no resource loads."""
    www = config_dir / "www"
    found: list[dict[str, Any]] = []
    seen = 0
    community = www / "community"
    corpus = _references(corpus)
    texts = {path: _references(text) for path, text in _www_texts(www, community).items()}
    references = "\n".join([corpus, *texts.values()])
    if community.is_dir():
        for folder in sorted(community.iterdir()):
            if not folder.is_dir() or folder.name in folders_used:
                continue
            if f"community/{folder.name}/" in references or f"/hacsfiles/{folder.name}/" in references:
                continue
            size, newest = 0, 0.0
            for file in folder.rglob("*"):
                if file.is_file():
                    stat = file.stat()
                    size += stat.st_size
                    newest = max(newest, stat.st_mtime)
            found.append({"id": f"community/{folder.name}", "size": size, "modified": newest, "folder": True})
    if not www.is_dir():
        return found, False
    # A file named by another file of www/ is used (a page loading its script); naming itself does not count
    for file in sorted(www.rglob("*")):
        if not file.is_file() or community in file.parents or file.name.startswith("."):
            continue
        seen += 1
        if seen > MAX_FILES:
            return found, True
        relative = file.relative_to(www).as_posix()
        if f"/local/{relative}" in corpus or f"www/{relative}" in corpus or file.name in corpus:
            continue
        if any(file.name in text for other, text in texts.items() if other != file):
            continue
        stat = file.stat()
        found.append({"id": relative, "size": stat.st_size, "modified": stat.st_mtime, "folder": False})
    return found, False


def _blueprints(hass: HomeAssistant, config_dir: Path) -> list[dict[str, Any]]:
    from homeassistant.components import automation, script  # noqa: PLC0415 - optional integrations

    found = []
    for kind, used in (
        ("automation", automation.automations_with_blueprint),
        ("script", script.scripts_with_blueprint),
    ):
        root = config_dir / "blueprints" / kind
        if not root.is_dir():
            continue
        for file in sorted(root.rglob("*.yaml")):
            path = file.relative_to(root).as_posix()
            try:
                users = used(hass, path)
            except Exception:  # noqa: BLE001 - an unreadable reference list cannot prove disuse
                continue
            if not users:
                found.append({"id": f"{kind}/{path}", "kind_of": kind, "size": file.stat().st_size})
    return found


def _integrations(hass: HomeAssistant, config_dir: Path) -> list[dict[str, Any]]:
    found = []
    root = config_dir / "custom_components"
    if not root.is_dir():
        return found
    loaded = loaded_domains(hass)
    for folder in sorted(root.iterdir()):
        manifest_file = folder / "manifest.json"
        if not folder.is_dir() or folder.name == DOMAIN or not manifest_file.is_file():
            continue
        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = {}
        domain = folder.name
        name = manifest.get("name") or domain
        size = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
        if not manifest.get("version"):
            found.append({"id": domain, "name": name, "size": size, "broken": True})
        elif domain not in loaded and not hass.config_entries.async_entries(domain):
            found.append({"id": domain, "name": name, "size": size, "broken": False})
    return found


def _registries(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Labels nothing carries, areas with no device nor entity, floors with no area."""
    from homeassistant.components import automation, script  # noqa: PLC0415 - optional integrations

    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    areas = ar.async_get(hass)
    carried: set[str] = set()
    for entry in hass.config_entries.async_entries(DOMAIN):
        options = entry.options.get(MODULE_BATTERIES)
        if isinstance(options, dict):
            carried.update(options.get(CONF_INCLUDED_LABELS, []))
    used_areas: set[str] = set()
    floors_used: set[str] = set()
    for entity in entities.entities.values():
        carried.update(entity.labels)
        if entity.area_id:
            used_areas.add(entity.area_id)
    for device in all_devices(devices):
        carried.update(device.labels)
        if device.area_id:
            used_areas.add(device.area_id)
    for area in areas.async_list_areas():
        carried.update(area.labels)
    for state in hass.states.async_all(("automation", "script")):
        try:
            if state.domain == "automation":
                carried.update(automation.labels_in_automation(hass, state.entity_id))
                used_areas.update(automation.areas_in_automation(hass, state.entity_id))
                floors_used.update(automation.floors_in_automation(hass, state.entity_id))
            else:
                carried.update(script.labels_in_script(hass, state.entity_id))
                used_areas.update(script.areas_in_script(hass, state.entity_id))
                floors_used.update(script.floors_in_script(hass, state.entity_id))
        except Exception:  # noqa: BLE001 - keep places when a reference cannot be checked
            return []
    found: list[dict[str, Any]] = [
        {"kind": "label", "id": label.label_id, "name": label.name}
        for label in sorted(lr.async_get(hass).async_list_labels(), key=lambda la: la.name.casefold())
        if label.label_id not in carried
    ]
    floors_used.update(area.floor_id for area in areas.async_list_areas() if area.floor_id)
    found += [
        {"kind": "area", "id": area.id, "name": area.name}
        for area in sorted(areas.async_list_areas(), key=lambda a: a.name.casefold())
        if area.id not in used_areas
    ]
    found += [
        {"kind": "floor", "id": floor.floor_id, "name": floor.name}
        for floor in fr.async_get(hass).async_list_floors()
        if floor.floor_id not in floors_used
    ]
    return found


def _resources_collection(hass: HomeAssistant) -> Any:
    lovelace = hass.data.get("lovelace")
    return lovelace.get("resources") if isinstance(lovelace, dict) else getattr(lovelace, "resources", None)


async def _resources(hass: HomeAssistant, config_dir: Path) -> tuple[list[dict[str, Any]] | None, list[dict[str, Any]]]:
    """All the dashboard resources, and those missing or loaded twice (storage mode only: YAML is the user's file)."""
    collection = _resources_collection(hass)
    if collection is None:
        return None, []
    try:
        await collection.async_get_info()
        items = list(collection.async_items())
    except Exception:  # noqa: BLE001 - resources not set up
        return None, []
    removable = type(collection).__name__ == "ResourceStorageCollection"
    found: list[dict[str, Any]] = []
    groups: dict[tuple[str, Path], list[dict[str, Any]]] = {}
    local = [(item, _resource_file(config_dir, str(item.get("url") or ""))) for item in items]
    existing = await hass.async_add_executor_job(lambda: {path for _, path in local if path and path.is_file()})
    for item, path in local:
        if path is None:
            continue
        if path not in existing:
            found.append({"id": item.get("id"), "url": item["url"], "problem": "missing", "removable": removable})
            continue
        groups.setdefault((item.get("type", "module"), path), []).append(item)
    for group in groups.values():
        # Keep the first Marketplace URL even if a legacy alias was registered earlier.
        keep = next((r for r in group if r["url"].startswith("/local/community/")), group[0])
        found.extend(
            {
                "id": item.get("id"),
                "url": item["url"],
                "problem": "duplicate",
                "of": keep["url"],
                "removable": removable,
            }
            for item in group
            if item["url"] != keep["url"]
        )
    return items, found


async def async_leftovers(
    hass: HomeAssistant, ignored: list[str], force: bool = False, *, publish: bool = True
) -> dict[str, Any]:
    """Everything left behind, by kind (ignored ones left out)."""
    cache = hass.data.get(CACHE_KEY)
    if force or cache is None or cache[0] < time.monotonic():
        config_dir = Path(hass.config.path())
        resources, bad_resources = await _resources(hass, config_dir)
        complete = resources is not None
        resources = resources or []
        errors: list[str] = []
        dashboards = await async_dashboards(hass, errors=errors)
        complete = complete and not errors
        texts = [d["text"] for d in dashboards] + [str(r.get("url") or "") for r in resources]
        folders_used = {f for r in resources if (f := _card_folder(str(r.get("url") or "")))}

        def _read() -> tuple[list[dict[str, Any]], bool, list[dict[str, Any]], list[dict[str, Any]]]:
            try:
                corpus = "\n".join([*texts, _yaml_text(config_dir), _storage_text(config_dir)])
                files, truncated = _scan_files(config_dir, corpus, folders_used) if complete else ([], True)
                blueprints = [bp for bp in _blueprints(hass, config_dir) if bp["id"].partition("/")[2] not in corpus]
            except OSError:
                _LOGGER.debug("Incomplete reference scan, skipping file cleanup", exc_info=True)
                files, truncated, blueprints = [], True, []
            return files, truncated, blueprints, _integrations(hass, config_dir)

        files, truncated, blueprints, integrations = await hass.async_add_executor_job(_read)
        found = {
            "resource": bad_resources,
            "file": files,
            "blueprint": blueprints,
            "integration": integrations,
            "places": [
                place
                for place in _registries(hass)
                if not any(place["id"] in dashboard["text"] for dashboard in dashboards)
            ]
            if complete
            else [],
            "truncated": truncated,
        }
        cache = (time.monotonic() + CACHE_SECONDS, found, time.time())
        hass.data[CACHE_KEY] = cache
    skip = set(ignored)
    found = cache[1]
    result: dict[str, Any] = {kind: [i for i in found[kind] if f"{kind}|{i['id']}" not in skip] for kind in KINDS[:4]}
    places = [i for i in found["places"] if f"{i['kind']}|{i['id']}" not in skip]
    for kind in ("label", "area", "floor"):
        result[kind] = [i for i in places if i["kind"] == kind]
    if publish:
        sync_resources(hass, result["resource"])
    result["counts"] = {kind: len(result[kind]) for kind in KINDS}
    result["size"] = sum(i["size"] for i in result["file"])
    result["truncated"] = found["truncated"]
    result["checked"] = cache[2]
    result["ignored"] = len(skip)
    return result


def cached_count(hass: HomeAssistant, ignored: list[str]) -> int | None:
    """How many leftovers the last read found (None before the first read): for the Status tab."""
    cache = hass.data.get(CACHE_KEY)
    if cache is None:
        return None
    skip = set(ignored)
    found = cache[1]
    count = sum(1 for kind in KINDS[:4] for i in found[kind] if f"{kind}|{i['id']}" not in skip)
    return count + sum(1 for i in found["places"] if f"{i['kind']}|{i['id']}" not in skip)


def _inside(root: Path, relative: str) -> Path:
    """The path asked for, refused unless it (and what it points at) is under `root`; a link stays a link, so
    removing it never removes what it points at."""
    path = root / relative
    base = root.resolve()
    if base not in path.parent.resolve().parents and path.parent.resolve() != base:
        raise HomeAssistantError(f"Not under {root.name}/: {relative}")
    if not path.is_symlink() and base not in path.resolve().parents:
        raise HomeAssistantError(f"Not under {root.name}/: {relative}")
    return path


async def async_remove_leftovers(hass: HomeAssistant, kind: str, ids: list[str]) -> list[str]:
    """Remove leftovers of one kind; returns what was removed. Checked again first: one used since is kept."""
    current = await async_leftovers(hass, [], force=True, publish=False)
    listed = {str(i["id"]): i for i in current[kind]}
    wanted = [i for i in dict.fromkeys(ids) if i in listed]
    removed: list[str] = []
    config_dir = Path(hass.config.path())
    if kind == "resource":
        collection = _resources_collection(hass)
        for item_id in wanted:
            if listed[item_id].get("removable") and collection is not None:
                await collection.async_delete_item(item_id)
                removed.append(item_id)
    elif kind in ("file", "blueprint"):
        root = config_dir / ("www" if kind == "file" else "blueprints")

        def _delete() -> list[str]:
            import shutil  # noqa: PLC0415

            done = []
            for relative in wanted:
                target = _inside(root, relative)
                if target.is_symlink() or target.is_file():
                    target.unlink()
                elif target.is_dir():
                    shutil.rmtree(target)
                else:
                    continue
                done.append(relative)
            return done

        removed = await hass.async_add_executor_job(_delete)
    elif kind == "label":
        for label_id in wanted:
            lr.async_get(hass).async_delete(label_id)
            removed.append(label_id)
    elif kind == "area":
        for area_id in wanted:
            ar.async_get(hass).async_delete(area_id)
            removed.append(area_id)
    elif kind == "floor":
        for floor_id in wanted:
            fr.async_get(hass).async_delete(floor_id)
            removed.append(floor_id)
    if removed:
        _LOGGER.info("Removed %d leftover %s: %s", len(removed), kind, ", ".join(removed))
        hass.data.pop(CACHE_KEY, None)
    return removed

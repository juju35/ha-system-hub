"""The versions really running: what the Marketplace says is installed, against what Home Assistant has loaded.

An integration runs the version of the manifest Home Assistant read at its start, kept until it restarts: compared with
the manifest on disk, both written the same way (a release's tag may not be). A card runs in the browser: the panel
compares the address of its dashboard resource, which changes with each version, with the one the page has loaded.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import Integration, IntegrationNotLoaded, async_get_loaded_integration

from ..cards import _storage_resources


def _loaded(hass: HomeAssistant, domain: Any) -> Integration | None:
    """The integration as Home Assistant runs it, None when it does not."""
    if not isinstance(domain, str) or domain not in hass.config.components:
        return None
    try:
        return async_get_loaded_integration(hass, domain)
    except IntegrationNotLoaded:
        return None


def _on_disk(folders: dict[str, Path]) -> dict[str, str | None]:
    """The version in each manifest now (blocking); None when it can't be read."""
    versions: dict[str, str | None] = {}
    for uid, folder in folders.items():
        try:
            version = json.loads((folder / "manifest.json").read_text(encoding="utf-8")).get("version")
        except (OSError, ValueError, AttributeError):
            version = None
        versions[uid] = str(version) if version else None
    return versions


async def _resources(hass: HomeAssistant) -> list[str]:
    """The addresses of the dashboard resources, [] when they are written in YAML."""
    resources = _storage_resources(hass)
    if resources is None:
        return []
    await resources.async_get_info()  # loads the collection from storage
    return [url for item in resources.async_items() if isinstance(url := item.get("url"), str)]


async def async_versions(hass: HomeAssistant, repositories: dict[str, Any]) -> list[dict[str, Any]]:
    """Each integration that runs and each card with a resource, installed from the Marketplace (`repositories`, by id).

    `loaded` is the version an integration runs and `restart` whether another one waits on disk; a card has the `urls`
    of its resources instead, for the browser to compare.
    """
    registry = er.async_get(hass)
    resources = await _resources(hass)
    rows: dict[str, dict[str, Any]] = {}
    folders: dict[str, Path] = {}
    for uid, repo in repositories.items():
        data = repo.data
        name = str(getattr(data, "full_name", uid))
        row: dict[str, Any] = {"kind": getattr(data, "category", None)}
        if row["kind"] == "integration":
            if (integration := _loaded(hass, getattr(data, "domain", None))) is None:
                continue
            row |= {"integration": integration.domain, "loaded": str(integration.version or "") or None}
            folders[uid] = integration.file_path
        elif row["kind"] == "plugin":
            folder = f"/{name.rsplit('/', 1)[-1]}/".lower()
            if not (urls := [url for url in resources if folder in url.lower()]):
                continue
            row["urls"] = urls
        else:
            continue
        entity_id = registry.async_get_entity_id("update", "marketplace", uid)
        state = hass.states.get(entity_id) if entity_id else None
        attrs = state.attributes if state is not None else {}
        row |= {
            "entity_id": entity_id if state is not None else None,
            "name": attrs.get("title") or name,
            "available": attrs.get("latest_version"),
            "installed": attrs.get("installed_version") or getattr(data, "installed_version", None),
        }
        rows[uid] = row
    disk = await hass.async_add_executor_job(_on_disk, folders)
    for uid, version in disk.items():
        loaded = rows[uid]["loaded"]
        rows[uid]["restart"] = bool(version and loaded and version != loaded)
    return sorted(rows.values(), key=lambda r: str(r["name"]).lower())

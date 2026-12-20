"""Dashboards and resources (Cleanup tab, 5.0.0): who uses what, and what is served to anyone.

- **Resources**: each dashboard resource with the cards that use it (a card type `custom:<name>` matching its file
  name), per dashboard. A card resource no card uses is *unused* and can be removed (checked again first); another
  resource (a module acting without a card of its own) is only *to check*.
- **Local pictures and icons**: a `/local/…` picture or icon a dashboard names whose file is gone.
- **Public files**: the files of `www/` of a kind that holds data (documents, exports, archives, keys): anything
  there is served at `/local/…` without signing in.
- **Restore points**: the repairs that can still be taken back (Broken references → Fix keeps a copy).

Read only, except the removal of an unused card resource. Dashboards in YAML mode are read, never written.
"""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Final

from homeassistant.core import HomeAssistant

from .leftovers import _resource_file, _resources_collection
from .references import async_dashboards
from .repair import async_restore_points

PICTURE: Final = re.compile(r"/local/[^\s\"'<>()?#]+\.(?:svg|png|jpe?g|webp|gif)", re.IGNORECASE)
DATA_SUFFIXES: Final = frozenset(
    {
        ".pdf",
        ".csv",
        ".json",
        ".yaml",
        ".yml",
        ".txt",
        ".db",
        ".sqlite",
        ".zip",
        ".tar",
        ".gz",
        ".7z",
        ".log",
        ".key",
        ".pem",
        ".env",
        ".conf",
        ".ini",
        ".xml",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".ods",
        ".odt",
        ".bak",
    }
)
MAX_PUBLIC: Final = 200
MAX_WALK: Final = 20000


class DashboardsError(Exception):
    """A removal refused: its code is sent as the websocket error code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _card_name(url: str) -> str:
    """The card a resource's file brings: its name without extension or query (`button-card.js` → button-card)."""
    name = url.split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]
    name = re.sub(r"\.m?js$", "", name, flags=re.IGNORECASE)
    # Builds named after their card: mini-graph-card-bundle.js, card.min.js
    return re.sub(r"[.-](?:bundle|min|umd|esm)$", "", name, flags=re.IGNORECASE)


def _uses(name: str, dashboards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    pattern = re.compile(rf"custom:{re.escape(name)}(?:-[\w-]*)?(?![\w-])")
    found = []
    for d in dashboards:
        count = len(pattern.findall(d["text"]))
        if count:
            found.append({"dashboard": d["name"], "path": d["path"], "cards": count})
    return found


def _walk_public(www: Path, served: set[Path]) -> tuple[list[dict[str, Any]], bool]:
    """The data-holding files of www/ (blocking), the Marketplace folder left out; whether the walk was complete."""
    found: list[dict[str, Any]] = []
    seen = 0
    if not www.is_dir():
        return found, True
    for path in sorted(www.rglob("*")):
        seen += 1
        if seen > MAX_WALK:
            return found, False
        rel = path.relative_to(www)
        if rel.parts[0] == "community" or not path.is_file() or path in served:
            continue
        if path.suffix.lower() in DATA_SUFFIXES:
            found.append({"path": rel.as_posix(), "url": f"/local/{rel.as_posix()}", "size": path.stat().st_size})
            if len(found) >= MAX_PUBLIC:
                return found, False
    return found, True


async def async_review(hass: HomeAssistant) -> dict[str, Any]:
    config_dir = Path(hass.config.path())
    errors: list[str] = []
    dashboards = await async_dashboards(hass, errors=errors)
    collection = _resources_collection(hass)
    resources: list[dict[str, Any]] = []
    items: list[dict[str, Any]] = []
    if collection is not None:
        try:
            await collection.async_get_info()
            items = list(collection.async_items())
        except Exception:  # noqa: BLE001 - resources not set up
            items = []
    removable = collection is not None and type(collection).__name__ == "ResourceStorageCollection"
    for item in items:
        url = str(item.get("url") or "")
        name = _card_name(url)
        uses = _uses(name, dashboards)
        card = name.endswith("card") or "-card" in name
        verdict = "used" if uses else ("unused" if card and not errors else "review")
        resources.append(
            {
                "id": item.get("id"),
                "url": url,
                "name": name,
                "uses": uses,
                "cards": sum(u["cards"] for u in uses),
                "verdict": verdict,
                "removable": removable and verdict == "unused",
            }
        )
    resources.sort(key=lambda r: (r["verdict"] != "unused", r["verdict"] != "review", -r["cards"], r["name"]))
    served = {p for item in items if (p := _resource_file(config_dir, str(item.get("url") or "")))}

    def _files() -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
        missing = []
        for d in dashboards:
            for url in sorted(set(PICTURE.findall(d["text"]))):
                path = _resource_file(config_dir, url)
                if path is not None and not path.is_file():
                    missing.append({"url": url, "dashboard": d["name"], "path": d["path"]})
        public, complete = _walk_public(config_dir / "www", served)
        return missing, public, complete

    missing, public, complete = await hass.async_add_executor_job(_files)
    points = [p for p in await async_restore_points(hass) if any(i["kind"] == "dashboard" for i in p["items"])]
    return {
        "resources": resources,
        "missing": missing,
        "public": public,
        "public_complete": complete,
        "restore_points": points,
        "unreadable": errors,
        "checked": time.time(),
    }


async def async_remove_resource(hass: HomeAssistant, resource_id: str) -> dict[str, Any]:
    """An unused card resource removed, after a fresh review says it is still unused."""
    found = await async_review(hass)
    item = next((r for r in found["resources"] if r["id"] == resource_id), None)
    if item is None or not item["removable"]:
        raise DashboardsError("in_use")
    await _resources_collection(hass).async_delete_item(resource_id)
    return await async_review(hass)

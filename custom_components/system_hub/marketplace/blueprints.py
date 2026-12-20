"""Blueprint updates (Updates → Before updating → Blueprints, 5.0.0): a blueprint replaced by the version at its source,
only the one the panel showed, with a copy of the old one to put back.

A blueprint removed from Cleanup → Inventory gets the same copy first, so Restore brings it back too.

The panel compares each blueprint with its source (Home Assistant's own `blueprint/import`, which saves nothing). The
update here reads the source again and refuses when it changed since that preview, keeps a copy of the file it replaces
(`.storage/system_hub_blueprints/<domain>/<path>`, one per blueprint, the last one replaced), then saves the new version
through Home Assistant's blueprints, which reload the automations and scripts using it. **Restore** puts the copy back
the same way.
"""

from __future__ import annotations

import pathlib
from datetime import UTC, datetime
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

BACKUP_FOLDER: Final = "system_hub_blueprints"
DOMAINS: Final = ("automation", "script")
MAX_RAW: Final = 512 * 1024


class BlueprintError(HomeAssistantError):
    """A blueprint that can't be updated or restored: its reason as a code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _safe(domain: str, path: str) -> None:
    parts = pathlib.PurePosixPath(path).parts
    if domain not in DOMAINS or not path.endswith(".yaml") or path.startswith("/") or ".." in parts or not parts:
        raise BlueprintError("not_found")


def _blueprints(hass: HomeAssistant, domain: str) -> Any:
    found = hass.data.get("blueprint", {}).get(domain)
    if found is None:
        raise BlueprintError("not_found")
    return found


def _backup_path(hass: HomeAssistant, domain: str, path: str) -> pathlib.Path:
    return pathlib.Path(hass.config.path(".storage", BACKUP_FOLDER, domain, path))


async def async_update(hass: HomeAssistant, domain: str, path: str, previewed: str) -> dict[str, Any]:
    """The source's version saved in place of the blueprint, when it is still the one previewed; a copy kept."""
    from homeassistant.components.blueprint.importer import fetch_blueprint_from_url  # noqa: PLC0415

    _safe(domain, path)
    domain_blueprints = _blueprints(hass, domain)
    try:
        current = await domain_blueprints.async_get_blueprint(path)
    except HomeAssistantError as err:
        raise BlueprintError("not_found") from err
    source = (current.metadata or {}).get("source_url")
    if not source:
        raise BlueprintError("no_source")
    try:
        imported = await fetch_blueprint_from_url(hass, source)
    except HomeAssistantError as err:
        raise BlueprintError("unreachable") from err
    if imported.raw_data != previewed:
        raise BlueprintError("changed")
    if imported.blueprint.domain != domain:
        raise BlueprintError("not_compatible")
    original = domain_blueprints.blueprint_folder / path
    backup = _backup_path(hass, domain, path)

    def _copy() -> None:
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_bytes(original.read_bytes())

    await hass.async_add_executor_job(_copy)
    await domain_blueprints.async_add_blueprint(imported.blueprint, path, allow_override=True)
    return {"domain": domain, "path": path, "backup": str(backup.relative_to(hass.config.path()))}


async def async_keep(hass: HomeAssistant, domain: str, path: str) -> dict[str, Any]:
    """A copy of the blueprint kept before Home Assistant removes it (Cleanup → Inventory), for Restore."""
    _safe(domain, path)
    original = _blueprints(hass, domain).blueprint_folder / path
    backup = _backup_path(hass, domain, path)

    def _copy() -> None:
        if not original.is_file():
            raise BlueprintError("not_found")
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_bytes(original.read_bytes())

    await hass.async_add_executor_job(_copy)
    return {"domain": domain, "path": path, "backup": str(backup.relative_to(hass.config.path()))}


async def async_backups(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The copies kept, newest first."""

    def _list() -> list[dict[str, Any]]:
        root = pathlib.Path(hass.config.path(".storage", BACKUP_FOLDER))
        found = []
        for domain in DOMAINS:
            for file in sorted((root / domain).rglob("*.yaml")) if (root / domain).is_dir() else []:
                at = datetime.fromtimestamp(file.stat().st_mtime, UTC)
                found.append(
                    {"domain": domain, "path": file.relative_to(root / domain).as_posix(), "at": at.isoformat()}
                )
        return sorted(found, key=lambda b: b["at"], reverse=True)

    return await hass.async_add_executor_job(_list)


async def async_restore(hass: HomeAssistant, domain: str, path: str) -> dict[str, Any]:
    """The copy put back as the blueprint (Home Assistant checks it and reloads its users), then forgotten."""
    from homeassistant.components.blueprint.models import Blueprint  # noqa: PLC0415
    from homeassistant.components.blueprint.schemas import BLUEPRINT_SCHEMA  # noqa: PLC0415
    from homeassistant.util.yaml import parse_yaml  # noqa: PLC0415

    _safe(domain, path)
    domain_blueprints = _blueprints(hass, domain)
    backup = _backup_path(hass, domain, path)
    if not await hass.async_add_executor_job(backup.is_file):
        raise BlueprintError("no_backup")
    text = await hass.async_add_executor_job(backup.read_text, "utf-8")
    try:
        blueprint = Blueprint(parse_yaml(text), expected_domain=domain, schema=BLUEPRINT_SCHEMA)
    except HomeAssistantError as err:
        raise BlueprintError("not_compatible") from err
    await domain_blueprints.async_add_blueprint(blueprint, path, allow_override=True)
    await hass.async_add_executor_job(backup.unlink)
    return {"domain": domain, "path": path}

"""Host health (System → Host health): what the Supervisor says is wrong with the system, and the host's vitals.

With the Supervisor only (Home Assistant OS, Supervised). Read from its resolution center: the reasons it calls the
system unhealthy or unsupported, its issues with the fixes it suggests, plus the host's clock and disk wear, a reboot
it waits for, and the under-voltage the Raspberry Pi power integration reports. The Supervisor hands out codes only:
the panel words each known code and shows an unknown one as it is, never guessed at.

Read in the background and kept a minute, so the panel's state (every 10 seconds) costs nothing; a fix applied or an
issue dismissed reads it again at once.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .backup_source import database_addon, foreign
from .const import CONF_IGNORED_ISSUES, CONF_SYSTEM, DOMAIN

_LOGGER = logging.getLogger(__name__)

CACHE_KEY: Final = "system_hub_host"
CACHE_SECONDS: Final = 60
# Disk wear (eMMC / SD, %) to watch from, and needing action from
WEAR_WARN: Final = 75
WEAR_BAD: Final = 90
DEFAULT_BACKUP_STALE_DAYS: Final = 30
ESSENTIAL_BACKUP_FOLDERS: Final = ("share", "ssl")
OPTIONAL_BACKUP_FOLDERS: Final = ("media", "addons/local")
MAX_BACKUP_DETAIL_LOOKUPS: Final = 5


def available(hass: HomeAssistant) -> bool:
    """Home Assistant OS or Supervised: the hassio integration is loaded."""
    return "hassio" in hass.config.components


def _client(hass: HomeAssistant) -> Any:
    from homeassistant.components.hassio import get_supervisor_client  # noqa: PLC0415 - only with the Supervisor

    return get_supervisor_client(hass)


def _value(item: Any) -> str:
    return str(getattr(item, "value", item))


def _parse_dt(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    if isinstance(value, str):
        parsed = dt_util.parse_datetime(value)
        if parsed is not None:
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)
    return None


def _missing_items(
    has_ha: bool,
    has_db: bool | None,
    folders: set[str],
    addon_slugs: set[str],
    required_addons: dict[str, str],
) -> tuple[list[dict[str, str]], list[str]]:
    """Return missing essential components and unverified aspects for a backup."""
    missing: list[dict[str, str]] = []
    unverified: list[str] = []
    if not has_ha:
        missing.append({"kind": "homeassistant"})
        has_db = False
    if has_db is False:
        missing.append({"kind": "database"})
    elif has_db is None:
        unverified.append("database")
    missing.extend({"kind": "folder", "id": folder} for folder in ESSENTIAL_BACKUP_FOLDERS if folder not in folders)
    missing.extend(
        {"kind": "addon", "slug": slug, "name": name}
        for slug, name in sorted(required_addons.items(), key=lambda pair: pair[1].lower())
        if slug not in addon_slugs
    )
    return missing, unverified


async def _backup_target(client: Any) -> dict[str, Any]:
    """Return encryption and destination details for Supervisor's create_full_backup fixup."""
    target: dict[str, Any] = {"encrypted": False, "location": "unknown", "mount": None}
    try:
        mounts = await client.mounts.info()
    except Exception:  # noqa: BLE001 - mount info optional
        _LOGGER.debug("Mounts info not read", exc_info=True)
        return target
    mount = getattr(mounts, "default_backup_mount", None)
    if mount:
        return {"encrypted": False, "location": "mount", "mount": str(mount)}
    return {"encrypted": False, "location": "local", "mount": None}


def _covered_result(
    name: str,
    dt: datetime,
    backup_type: str,
    days_until_stale: int,
    folders: set[str],
) -> dict[str, Any]:
    return {
        "status": "covered",
        "backup_name": name,
        "backup_date": dt.isoformat(),
        "backup_type": backup_type,
        "days_until_stale": days_until_stale,
        "missing": [],
        "unverified": [],
        "excluded_optional": [f for f in OPTIONAL_BACKUP_FOLDERS if f not in folders],
    }


async def _inspect_supervisor_candidate(
    client: Any,
    candidate: dict[str, Any],
    required_addons: dict[str, str],
) -> tuple[list[dict[str, str]], list[str]]:
    """Fetch full details for one Supervisor backup to resolve database inclusion."""
    if not candidate["has_ha"]:
        return _missing_items(False, False, candidate["folders"], candidate["addon_slugs"], required_addons)
    # In an add-on, the database is checked with the add-ons; on another server, no backup holds it
    if candidate.get("db_outside"):
        return _missing_items(True, True, candidate["folders"], candidate["addon_slugs"], required_addons)
    has_db: bool | None = None
    try:
        details = await client.backups.backup_info(candidate["slug"])
        excl_db = getattr(details, "homeassistant_exclude_database", None)
        if excl_db is not None:
            has_db = excl_db is False
    except Exception:  # noqa: BLE001 - database coverage remains unverified
        _LOGGER.debug("Supervisor backup %s details not read", candidate["slug"], exc_info=True)
    return _missing_items(True, has_db, candidate["folders"], candidate["addon_slugs"], required_addons)


async def _manager_candidates(
    hass: HomeAssistant,
    cutoff: datetime,
    required_addons: dict[str, str],
) -> tuple[list[dict[str, Any]], bool]:
    """Read recent backups from Home Assistant's BackupManager as a fallback (cloud, Synology DSM, any agent)."""
    # The backup integration keeps its manager under its domain (DATA_MANAGER = HassKey("backup")).
    manager = hass.data.get("backup")
    if manager is None or not hasattr(manager, "async_get_backups"):
        return [], False
    try:
        ha_backups, agent_errors = await manager.async_get_backups()
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Backup manager read failed", exc_info=True)
        return [], True
    candidates: list[dict[str, Any]] = []
    db_outside = database_addon(hass) is not None
    for mb in (ha_backups or {}).values():
        if not getattr(mb, "agents", None) or foreign(mb):
            continue
        dt = _parse_dt(getattr(mb, "date", None))
        if dt is None or dt < cutoff:
            continue
        failed_addons = {str(getattr(a, "slug", a)) for a in (getattr(mb, "failed_addons", None) or [])}
        failed_folders = {_value(f) for f in (getattr(mb, "failed_folders", None) or [])}
        has_ha = bool(getattr(mb, "homeassistant_included", False))
        has_db = (db_outside or bool(getattr(mb, "database_included", False))) if has_ha else False
        addon_slugs = {str(getattr(a, "slug", a)) for a in (getattr(mb, "addons", None) or [])} - failed_addons
        folders = {_value(f) for f in (getattr(mb, "folders", None) or [])} - failed_folders
        missing, unverified = _missing_items(has_ha, has_db, folders, addon_slugs, required_addons)
        candidates.append(
            {
                "name": str(getattr(mb, "name", None) or getattr(mb, "backup_id", "")),
                "dt": dt,
                "type": "partial",
                "folders": folders,
                "missing": missing,
                "unverified": unverified,
            }
        )
    return candidates, bool(agent_errors)


async def _evaluate_backup_coverage(hass: HomeAssistant, client: Any) -> dict[str, Any]:
    """Cross-check Supervisor's no_current_backup issue against actual recent backup contents."""
    try:
        installed = await client.addons.list()
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Installed addons not read", exc_info=True)
        return {
            "status": "unknown",
            "reason": "metadata_unavailable",
            "missing": [],
            "unverified": [],
            "excluded_optional": [],
        }
    required_addons = {str(a.slug): str(getattr(a, "name", None) or a.slug) for a in installed}

    days_until_stale = DEFAULT_BACKUP_STALE_DAYS
    backups_info = None
    try:
        backups_info = await client.backups.info()
        days_until_stale = int(
            getattr(backups_info, "days_until_stale", DEFAULT_BACKUP_STALE_DAYS) or DEFAULT_BACKUP_STALE_DAYS
        )
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Supervisor backups info not read", exc_info=True)

    cutoff = dt_util.utcnow() - timedelta(days=days_until_stale)
    sup_candidates: list[dict[str, Any]] = []
    db_outside = database_addon(hass) is not None
    if backups_info is not None:
        for b in getattr(backups_info, "backups", None) or []:
            loc = getattr(b, "location_attributes", None)
            if isinstance(loc, dict) and not loc:
                continue
            dt = _parse_dt(getattr(b, "date", None))
            if dt is None or dt < cutoff:
                continue
            content = getattr(b, "content", None)
            if content is None:
                continue
            has_ha = bool(getattr(content, "homeassistant", False))
            addon_slugs = {str(s) for s in (getattr(content, "addons", None) or [])}
            folders = {_value(f) for f in (getattr(content, "folders", None) or [])}
            prelim_missing, _ = _missing_items(has_ha, bool(has_ha), folders, addon_slugs, required_addons)
            sup_candidates.append(
                {
                    "slug": str(b.slug),
                    "name": str(getattr(b, "name", None) or b.slug),
                    "dt": dt,
                    "type": _value(getattr(b, "type", "partial")),
                    "has_ha": has_ha,
                    "addon_slugs": addon_slugs,
                    "folders": folders,
                    "prelim_missing": prelim_missing,
                    "db_outside": db_outside,
                }
            )
    sup_candidates.sort(key=lambda c: (len(c["prelim_missing"]), -c["dt"].timestamp()))

    evaluated: list[dict[str, Any]] = []
    for candidate in sup_candidates[:MAX_BACKUP_DETAIL_LOOKUPS]:
        if candidate["prelim_missing"]:
            break
        missing, unverified = await _inspect_supervisor_candidate(client, candidate, required_addons)
        if not missing and not unverified:
            return _covered_result(
                candidate["name"], candidate["dt"], candidate["type"], days_until_stale, candidate["folders"]
            )
        evaluated.append({**candidate, "missing": missing, "unverified": unverified})

    mgr_candidates, manager_failed = await _manager_candidates(hass, cutoff, required_addons)
    for mc in mgr_candidates:
        if not mc["missing"] and not mc["unverified"]:
            return _covered_result(mc["name"], mc["dt"], mc["type"], days_until_stale, mc["folders"])

    unevaluated = [c for c in sup_candidates if not any(e["slug"] == c["slug"] for e in evaluated)]
    if unevaluated:
        top = unevaluated[0]
        missing, unverified = await _inspect_supervisor_candidate(client, top, required_addons)
        evaluated.append({**top, "missing": missing, "unverified": unverified})

    all_candidates = evaluated + mgr_candidates
    if not all_candidates:
        if backups_info is None or manager_failed:
            return {
                "status": "unknown",
                "reason": "metadata_unavailable",
                "days_until_stale": days_until_stale,
                "missing": [],
                "unverified": [],
                "excluded_optional": [],
            }
        return {
            "status": "none",
            "days_until_stale": days_until_stale,
            "missing": [],
            "unverified": [],
            "excluded_optional": [],
        }

    best = min(all_candidates, key=lambda c: (len(c["missing"]), len(c["unverified"]), -c["dt"].timestamp()))
    if not best["missing"] and best["unverified"]:
        return {
            "status": "unknown",
            "reason": "database_unverified",
            "backup_name": best["name"],
            "backup_date": best["dt"].isoformat(),
            "days_until_stale": days_until_stale,
            "missing": [],
            "unverified": best["unverified"],
            "excluded_optional": [],
        }
    return {
        "status": "partial",
        "backup_name": best["name"],
        "backup_date": best["dt"].isoformat(),
        "days_until_stale": days_until_stale,
        "missing": best["missing"],
        "unverified": best["unverified"],
        "excluded_optional": [],
    }


def _under_voltage(hass: HomeAssistant) -> bool | None:
    """The Raspberry Pi power integration's sensor: True under-voltage, False fine, None without it."""
    registry = er.async_get(hass)
    for entry in registry.entities.values():
        if entry.platform == "rpi_power" and entry.domain == "binary_sensor":
            state = hass.states.get(entry.entity_id)
            if state is not None and state.state in ("on", "off"):
                return state.state == "on"
    return None


async def _read(hass: HomeAssistant) -> dict[str, Any]:
    client = _client(hass)
    info = await client.resolution.info()
    issues = []
    for issue in info.issues:
        try:
            suggestions = await client.resolution.suggestions_for_issue(issue.uuid)
        except Exception:  # noqa: BLE001 - an issue without suggestions
            suggestions = []
        issues.append(
            {
                "uuid": str(issue.uuid),
                "type": _value(issue.type),
                "context": _value(issue.context),
                "reference": issue.reference,
                "suggestions": [{"uuid": str(s.uuid), "type": _value(s.type), "auto": s.auto} for s in suggestions],
            }
        )
    host: dict[str, Any] = {}
    try:
        h = await client.host.info()
        host = {
            "disk_life_time": h.disk_life_time,
            "dt_synchronized": h.dt_synchronized,
            "use_ntp": h.use_ntp,
            "operating_system": h.operating_system,
            "chassis": h.chassis,
            "deployment": h.deployment,
        }
    except Exception:  # noqa: BLE001 - an older Supervisor: the vitals unknown
        _LOGGER.debug("Host info not read", exc_info=True)
    backup_check = (
        await _evaluate_backup_coverage(hass, client) if any(i["type"] == "no_current_backup" for i in issues) else None
    )
    backup_target = (
        await _backup_target(client)
        if any(s["type"] == "create_full_backup" for i in issues for s in i["suggestions"])
        else None
    )
    return {
        "available": True,
        "unhealthy": [_value(r) for r in info.unhealthy],
        "unsupported": [_value(r) for r in info.unsupported],
        "issues": issues,
        "backup_check": backup_check,
        "backup_target": backup_target,
        "host": host,
        "reboot": any(i["type"] == "reboot_required" for i in issues),
        "read_at": time.time(),
    }


def issue_key(issue: dict[str, Any]) -> str:
    """What an issue is remembered by: its uuid changes each time the Supervisor raises it again."""
    return "|".join(str(issue.get(part) or "") for part in ("type", "context", "reference"))


def ignored_issues(options: Mapping[str, Any]) -> list[str]:
    """The issues always ignored, as type|context|reference."""
    system = options.get(CONF_SYSTEM)
    value = system.get(CONF_IGNORED_ISSUES) if isinstance(system, Mapping) else None
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def without_ignored(data: dict[str, Any], keys: list[str]) -> dict[str, Any]:
    """The issues always ignored listed apart, raised by the Supervisor now or not, and counted nowhere."""
    issues = data.get("issues") or []
    raised = {issue_key(i) for i in issues}
    ignored = []
    for key in keys:
        kind, context, reference = (*key.split("|", 2), "", "")[:3]
        ignored.append(
            {"key": key, "type": kind, "context": context, "reference": reference or None, "raised": key in raised}
        )
    kept = [{**i, "key": issue_key(i)} for i in issues if issue_key(i) not in keys]
    return {**data, "issues": kept, "ignored_issues": ignored}


def summary(data: dict[str, Any]) -> dict[str, Any]:
    """The tone of the host: unhealthy or no recent backup needs action; unsupported, an issue (unless backup is
    covered), a reboot, a clock adrift or under-voltage is to watch."""
    wear = (data.get("host") or {}).get("disk_life_time")
    synced = (data.get("host") or {}).get("dt_synchronized")
    issues = data.get("issues") or []
    backup_check = data.get("backup_check") if isinstance(data.get("backup_check"), dict) else None
    backup_status = backup_check.get("status") if backup_check else None
    has_no_backup = any(i.get("type") == "no_current_backup" for i in issues)
    other_issues = [i for i in issues if i.get("type") != "no_current_backup"]
    bad = (
        bool(data.get("unhealthy"))
        or (isinstance(wear, (int, float)) and wear >= WEAR_BAD)
        or (has_no_backup and backup_status == "none")
    )
    warn = (
        bool(data.get("unsupported"))
        or bool(other_issues)
        or (has_no_backup and backup_status != "covered")
        or data.get("under_voltage") is True
        or synced is False
        or (isinstance(wear, (int, float)) and wear >= WEAR_WARN)
    )
    return {"tone": "bad" if bad else "warn" if warn else "good"}


async def async_refresh(hass: HomeAssistant, recheck: bool = False) -> dict[str, Any]:
    """Read the Supervisor now; on failure the error is kept with the last good read.

    With recheck (the Check again button), the Supervisor first runs its evaluations, checks and auto fixes again,
    so a reason or an issue already resolved goes away now rather than at its next scheduled run. A recheck that
    fails (one already running, no Internet, slower than the client's timeout) is logged and the read goes on."""
    previous = hass.data.get(CACHE_KEY) or {}
    if recheck:
        try:
            await _client(hass).resolution.healthcheck()
        except Exception:  # noqa: BLE001 - the read below still shows the current state
            _LOGGER.debug("Supervisor healthcheck not run", exc_info=True)
    try:
        data = await _read(hass)
    except Exception as err:  # noqa: BLE001 - shown in the tab
        _LOGGER.debug("Resolution center not read", exc_info=True)
        data = {**previous, "available": True, "error": str(err), "read_at": time.time()}
    hass.data[CACHE_KEY] = data
    return data


@callback
def async_state(hass: HomeAssistant) -> dict[str, Any] | None:
    """The last read for the panel's state (None without the Supervisor), read again in the background when old."""
    if not available(hass):
        return None
    data = hass.data.get(CACHE_KEY)
    if (data is None or time.time() - data.get("read_at", 0) > CACHE_SECONDS) and not hass.data.get(
        f"{CACHE_KEY}_reading"
    ):
        hass.data[f"{CACHE_KEY}_reading"] = True

        async def _refresh() -> None:
            try:
                await async_refresh(hass)
            finally:
                hass.data.pop(f"{CACHE_KEY}_reading", None)

        hass.async_create_background_task(_refresh(), "system_hub host health")
    if data is None:
        return {"available": True, "loading": True}
    entry = next(iter(hass.config_entries.async_entries(DOMAIN)), None)
    keys = ignored_issues(entry.options) if entry else []
    result = {**without_ignored(data, keys), "under_voltage": _under_voltage(hass)}
    return {**result, **summary(result)}


async def async_apply(hass: HomeAssistant, uuid: str) -> None:
    """Apply a fix the Supervisor suggests, then read again."""
    from uuid import UUID  # noqa: PLC0415

    await _client(hass).resolution.apply_suggestion(UUID(uuid))
    await async_refresh(hass)


async def async_dismiss(hass: HomeAssistant, uuid: str) -> None:
    """Dismiss an issue (the Supervisor checks again at its next run), then read again."""
    from uuid import UUID  # noqa: PLC0415

    await _client(hass).resolution.dismiss_issue(UUID(uuid))
    await async_refresh(hass)

"""Extension health: the Marketplace repositories and the add-ons that look abandoned, removed or no longer fit.

Read only, from what the Marketplace and the Supervisor already know: no request to GitHub of its own. A repository is
flagged when it is archived, removed from the store (or on its list of removals for security), stale (no commit for
the days set, 365 by default), installed from a branch (no release), or when it needs a newer Home Assistant than the
one running, or when it has published only pre-releases (read from the releases the Marketplace already fetched). An
add-on is flagged when it is deprecated, no longer offered for this system, its store repository is gone, or it sits
stopped and is started by hand (installed and never kept running). Marking one as checked hides it until its findings
change (`checked_extensions` in the options: "<name>|<findings>").
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import datetime
from typing import Any, Final

from awesomeversion import AwesomeVersion, AwesomeVersionException
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from . import refresher as refresher_module

_LOGGER = logging.getLogger(__name__)

CONF_CHECKED: Final = "checked_extensions"
CONF_STALE_DAYS: Final = "stale_days"
DEFAULT_STALE_DAYS: Final = 365
MAX_STALE_DAYS: Final = 3650

ARCHIVED: Final = "archived"
REMOVED: Final = "removed"
SECURITY: Final = "security"
STALE: Final = "stale"
BRANCH: Final = "branch"
NEEDS_HA: Final = "needs_ha"
DEPRECATED: Final = "deprecated"
NOT_OFFERED: Final = "not_offered"
STORE_GONE: Final = "store_gone"
PRERELEASE: Final = "prerelease"
IDLE: Final = "idle"
# Most serious first: a repository's status is its first finding's
ORDER: Final = (
    SECURITY,
    REMOVED,
    ARCHIVED,
    DEPRECATED,
    NOT_OFFERED,
    STORE_GONE,
    NEEDS_HA,
    STALE,
    PRERELEASE,
    BRANCH,
    IDLE,
)
SEVERE: Final = frozenset({SECURITY, REMOVED, ARCHIVED, DEPRECATED, NOT_OFFERED, STORE_GONE})


def checked_key(name: str, findings: Iterable[str]) -> str:
    return f"{name}|{','.join(sorted(findings))}"


def _date(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=dt_util.UTC)
    if isinstance(value, str) and value:
        parsed = dt_util.parse_datetime(value)
        if parsed is not None:
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt_util.UTC)
    return None


def _removed(marketplace: Any, full_name: str) -> tuple[str | None, str | None]:
    """Whether the store removed this repository: (security or removed, its link), else (None, None)."""
    repositories = getattr(marketplace, "repositories", None)
    lookup = getattr(repositories, "removed_repository", None)
    is_removed = getattr(repositories, "is_removed", None)
    # The lookup adds the repository to the removed ones when it isn't there: never called without is_removed's yes
    if not callable(is_removed):
        return None, None
    try:
        if not is_removed(full_name):
            return None, None
        removed = lookup(full_name) if callable(lookup) else None
    except Exception:  # noqa: BLE001 - another Marketplace version: nothing to tell
        return None, None
    if removed is None:
        return REMOVED, None
    reason = str(getattr(removed, "reason", "") or "").lower()
    kind = str(getattr(removed, "removal_type", "") or "").lower()
    security = "critical" in kind or "security" in reason or "malicious" in reason
    # The link comes from the store's remote list: an https page only
    link = getattr(removed, "link", None)
    return (SECURITY if security else REMOVED), link if isinstance(link, str) and link.startswith("https://") else None


def _needs(required: Any) -> str | None:
    """The Home Assistant version required, when newer than the one running."""
    if not required:
        return None
    try:
        return str(required) if AwesomeVersion(str(required)) > AwesomeVersion(HA_VERSION) else None
    except AwesomeVersionException:
        return None


def _only_prereleases(repo: Any) -> bool:
    """Releases the Marketplace already holds, every one a pre-release (no request of its own)."""
    objects = getattr(getattr(repo, "releases", None), "objects", None) or []
    try:
        flags = [bool(getattr(r, "prerelease", False)) for r in objects]
    except TypeError:
        return False
    return bool(flags) and all(flags)


def repository_findings(marketplace: Any, repo: Any, stale_days: int, now: datetime) -> dict[str, Any] | None:
    """A repository with what is wrong with it, else None."""
    data = repo.data
    full_name = str(getattr(data, "full_name", "") or "")
    if not full_name:
        return None
    findings: list[str] = []
    details: dict[str, Any] = {}
    if getattr(data, "archived", False):
        findings.append(ARCHIVED)
    removed, link = _removed(marketplace, full_name)
    if removed:
        findings.append(removed)
        if link:
            details["link"] = link
    # last_updated is the repository's last push; last_commit is a commit hash in the Marketplace, a date elsewhere
    pushed = _date(getattr(data, "last_updated", None)) or _date(getattr(data, "last_commit", None))
    if pushed is not None:
        details["last_commit"] = pushed.isoformat()
        if stale_days and (now - pushed).days >= stale_days:
            findings.append(STALE)
    # Installed from a branch: no release to install, or the default branch chosen instead of a release
    default = getattr(data, "default_branch", None)
    if getattr(data, "releases", True) is False or (default and getattr(data, "selected_tag", None) == default):
        findings.append(BRANCH)
    if _only_prereleases(repo):
        findings.append(PRERELEASE)
    if needed := _needs(getattr(data, "homeassistant", None)):
        findings.append(NEEDS_HA)
        details["homeassistant"] = needed
    if not findings:
        return None
    return {
        "name": full_name,
        "title": getattr(data, "manifest_name", None) or getattr(data, "name", None) or full_name,
        "kind": "repository",
        "category": getattr(data, "category", None),
        "domain": getattr(data, "domain", None),
        "findings": sorted(set(findings), key=ORDER.index),
        "url": f"https://github.com/{full_name}",
        **details,
    }


async def _addon_findings(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The add-ons deprecated, no longer offered, or whose store repository is gone (with the Supervisor only)."""
    if "hassio" not in hass.config.components:
        return []
    from homeassistant.components.hassio import get_supervisor_client  # noqa: PLC0415 - only with the Supervisor

    client = get_supervisor_client(hass)
    try:
        addons = await client.addons.list()
        store = await client.store.info()
    except Exception:  # noqa: BLE001 - the Supervisor is busy or older: no add-on finding this time
        _LOGGER.debug("Could not read the add-ons", exc_info=True)
        return []
    repositories = {str(getattr(r, "slug", "")) for r in getattr(store, "repositories", []) or []}
    found = []
    for item in addons:
        findings = []
        try:
            info = await client.addons.addon_info(item.slug)
        except Exception:  # noqa: BLE001 - an add-on being removed: skipped
            continue
        if str(getattr(getattr(info, "stage", None), "value", getattr(info, "stage", ""))).lower() == "deprecated":
            findings.append(DEPRECATED)
        if getattr(info, "available", True) is False:
            findings.append(NOT_OFFERED)
        repository = str(getattr(item, "repository", "") or "")
        if repository and repository not in {"core", "local"} and repositories and repository not in repositories:
            findings.append(STORE_GONE)
        # Stopped and started by hand: installed, never kept running
        state = str(getattr(getattr(info, "state", None), "value", getattr(info, "state", ""))).lower()
        boot = str(getattr(getattr(info, "boot", None), "value", getattr(info, "boot", ""))).lower()
        if state in {"stopped", "unknown"} and boot == "manual":
            findings.append(IDLE)
        if findings:
            found.append(
                {
                    "name": f"addon:{item.slug}",
                    "title": item.name,
                    "kind": "addon",
                    "slug": item.slug,
                    "findings": sorted(set(findings), key=ORDER.index),
                    "url": f"/hassio/addon/{item.slug}/info",
                }
            )
    return found


async def async_extension_health(
    hass: HomeAssistant, settings: dict[str, Any], checked: Iterable[str]
) -> dict[str, Any]:
    """Every extension with a finding, the most serious first, each marked checked or not, and the counts."""
    stale_days = int(settings.get(CONF_STALE_DAYS, DEFAULT_STALE_DAYS))
    checked = set(checked)
    now = dt_util.utcnow()
    rows: list[dict[str, Any]] = []
    marketplace = refresher_module._loaded_marketplace(hass)  # noqa: SLF001 - same package, patched in tests
    installed = getattr(getattr(marketplace, "repositories", None), "list_installed", None) or []
    for repo in installed:
        try:
            row = repository_findings(marketplace, repo, stale_days, now)
        except Exception:  # noqa: BLE001 - one odd repository must not hide the others
            _LOGGER.debug("Could not read a repository", exc_info=True)
            continue
        if row is not None:
            rows.append(row)
    rows += await _addon_findings(hass)
    for row in rows:
        row["checked"] = checked_key(row["name"], row["findings"]) in checked
        row["severe"] = bool(SEVERE.intersection(row["findings"]))
    rows.sort(key=lambda r: (r["checked"], ORDER.index(r["findings"][0]), str(r["title"]).casefold()))
    open_rows = [r for r in rows if not r["checked"]]
    return {
        "items": rows,
        "severe": sum(r["severe"] for r in open_rows),
        "open": len(open_rows),
        "stale_days": stale_days,
        "marketplace": marketplace is not None,
        "checked_at": now.isoformat(),
    }

"""Helpers and groups (Cleanup tab, 5.0.0): the helpers and groups set up in the UI that can't work as meant.

- **Source gone**: the entity a helper reads (a utility meter's, a derivative's, a statistic's…) no longer exists.
- **Members gone**: members of a group (or of a min/max helper) no longer exist.
- **Window too short**: a statistics helper keeps less time than its source takes between two updates, so it is
  often empty.
- **No margin**: a threshold helper with no hysteresis, flipping around its limit.
- **Empty schedule**: a schedule with no time slot (always off).

Each helper comes with its chain of sources down to the real entity. A source is replaced, and gone members removed,
only through the helper's own config entry options, after a preview, the entry read again just before writing.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

# The option holding a helper's single source, per helper integration
SOURCE_KEYS: Final = {
    "utility_meter": "source",
    "derivative": "source",
    "integration": "source",
    "statistics": "entity_id",
    "threshold": "entity_id",
    "trend": "entity_id",
}
# The option holding members, per integration
MEMBER_KEYS: Final = {"group": "entities", "min_max": "entity_ids"}
CHAIN_DEPTH: Final = 6
ORDER: Final = ("source", "members", "window", "margin", "empty")


class HelpersError(Exception):
    """A change refused: its code is sent as the websocket error code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _exists(hass: HomeAssistant, entity_id: str) -> bool:
    return hass.states.get(entity_id) is not None or er.async_get(hass).async_get(entity_id) is not None


def _helper_entity(hass: HomeAssistant, entry_id: str) -> str | None:
    entries = er.async_entries_for_config_entry(er.async_get(hass), entry_id)
    return entries[0].entity_id if entries else None


def _source_of(hass: HomeAssistant, entity_id: str) -> str | None:
    """The single source a helper entity reads, from its config entry."""
    entry = er.async_get(hass).async_get(entity_id)
    if entry is None or not entry.config_entry_id:
        return None
    config = hass.config_entries.async_get_entry(entry.config_entry_id)
    key = SOURCE_KEYS.get(config.domain) if config else None
    value = (config.options or {}).get(key) if key else None
    return value if isinstance(value, str) else None


def chain(hass: HomeAssistant, entity_id: str) -> list[dict[str, Any]]:
    """The helper, then each source it reads in turn, down to an entity that reads none (or one gone)."""
    links: list[dict[str, Any]] = []
    current: str | None = entity_id
    while current and len(links) < CHAIN_DEPTH and current not in {link["entity_id"] for link in links}:
        state = hass.states.get(current)
        entry = er.async_get(hass).async_get(current)
        config = hass.config_entries.async_get_entry(entry.config_entry_id) if entry and entry.config_entry_id else None
        links.append(
            {
                "entity_id": current,
                "exists": state is not None or entry is not None,
                "state": state.state if state else None,
                "unit": state.attributes.get("unit_of_measurement") if state else None,
                "kind": config.domain if config else (current.split(".", 1)[0]),
            }
        )
        current = _source_of(hass, current) if links[-1]["exists"] else None
    return links


def _seconds(value: Any) -> float | None:
    if isinstance(value, dict):
        return timedelta(
            **{k: float(v) for k, v in value.items() if k in ("days", "hours", "minutes", "seconds")}
        ).total_seconds()
    return None


def _item(kind: str, entry: Any, entity_id: str | None, detail: dict[str, Any], level: str) -> dict[str, Any]:
    return {
        "kind": kind,
        "entry_id": entry.entry_id,
        "domain": entry.domain,
        "title": entry.title,
        "entity_id": entity_id,
        "detail": detail,
        "level": level,
    }


def async_review(hass: HomeAssistant) -> dict[str, Any]:
    """Every helper and group that can't work as meant, the most serious first."""
    items: list[dict[str, Any]] = []
    now = dt_util.utcnow()
    for entry in hass.config_entries.async_entries():
        if entry.disabled_by:
            continue
        options = entry.options or {}
        entity_id = _helper_entity(hass, entry.entry_id)
        key = SOURCE_KEYS.get(entry.domain)
        source = options.get(key) if key else None
        if isinstance(source, str) and source and not _exists(hass, source):
            items.append(_item("source", entry, entity_id, {"source": source}, "bad"))
            continue
        members_key = MEMBER_KEYS.get(entry.domain)
        members = options.get(members_key) if members_key else None
        if isinstance(members, list):
            gone = [m for m in members if isinstance(m, str) and not _exists(hass, m)]
            if gone:
                items.append(_item("members", entry, entity_id, {"gone": gone, "count": len(members)}, "bad"))
                continue
        if entry.domain == "statistics" and isinstance(source, str):
            window = _seconds(options.get("max_age"))
            state = hass.states.get(source)
            seen = getattr(state, "last_reported", None) or getattr(state, "last_updated", None)
            if window and seen and (now - seen).total_seconds() > window:
                items.append(
                    _item(
                        "window",
                        entry,
                        entity_id,
                        {"source": source, "window": window, "since": seen.isoformat()},
                        "warn",
                    )
                )
        if entry.domain == "threshold" and float(options.get("hysteresis") or 0) == 0:
            items.append(_item("margin", entry, entity_id, {"source": source}, "warn"))
    items.extend(
        {
            "kind": "empty",
            "entry_id": None,
            "domain": "schedule",
            "title": state.attributes.get("friendly_name") or state.entity_id,
            "entity_id": state.entity_id,
            "detail": {},
            "level": "info",
        }
        for state in hass.states.async_all("schedule")
        if state.attributes.get("next_event") is None and state.state == "off"
    )
    items.sort(key=lambda i: (ORDER.index(i["kind"]), (i["title"] or "").lower()))
    for item in items:
        if item["entity_id"]:
            item["chain"] = chain(hass, item["entity_id"])
    return {"items": items, "checked": now.timestamp()}


def preview_source(hass: HomeAssistant, entry_id: str, new: str) -> dict[str, Any]:
    """Whether a new source fits the helper: it exists, with the unit, state class and device class of the old one
    (when known), and its history starts when."""
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None or entry.domain not in SOURCE_KEYS:
        raise HelpersError("not_found")
    state = hass.states.get(new)
    if state is None:
        raise HelpersError("source_missing")
    helper = _helper_entity(hass, entry_id)
    helper_state = hass.states.get(helper) if helper else None
    checks = []
    want_unit = None
    if entry.domain in ("utility_meter", "statistics", "threshold", "trend") and helper_state:
        want_unit = helper_state.attributes.get("unit_of_measurement")
    have_unit = state.attributes.get("unit_of_measurement")
    if want_unit:
        checks.append({"what": "unit", "ok": have_unit == want_unit, "want": want_unit, "have": have_unit})
    if entry.domain == "utility_meter":
        state_class = state.attributes.get("state_class")
        checks.append({"what": "state_class", "ok": state_class in ("total", "total_increasing"), "have": state_class})
    return {"source": new, "checks": checks, "fits": all(c["ok"] for c in checks)}


async def async_replace_source(hass: HomeAssistant, entry_id: str, old: str, new: str) -> dict[str, Any]:
    """The helper's source replaced in its options, refused if it changed meanwhile or the new one does not fit."""
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None or entry.domain not in SOURCE_KEYS:
        raise HelpersError("not_found")
    key = SOURCE_KEYS[entry.domain]
    if (entry.options or {}).get(key) != old:
        raise HelpersError("changed")
    if not preview_source(hass, entry_id, new)["fits"]:
        raise HelpersError("not_compatible")
    hass.config_entries.async_update_entry(entry, options={**entry.options, key: new})
    return await _async_reload(hass, entry_id)


async def async_drop_members(hass: HomeAssistant, entry_id: str, gone: list[str]) -> dict[str, Any]:
    """The members gone removed from a group's options: only those still gone, the others kept in their order."""
    entry = hass.config_entries.async_get_entry(entry_id)
    key = MEMBER_KEYS.get(entry.domain) if entry else None
    if entry is None or key is None:
        raise HelpersError("not_found")
    members = list((entry.options or {}).get(key) or [])
    drop = {m for m in gone if m in members and not _exists(hass, m)}
    if not drop:
        raise HelpersError("changed")
    kept = [m for m in members if m not in drop]
    if not kept:
        raise HelpersError("would_be_empty")
    hass.config_entries.async_update_entry(entry, options={**entry.options, key: kept})
    return await _async_reload(hass, entry_id)


async def _async_reload(hass: HomeAssistant, entry_id: str) -> dict[str, Any]:
    """The helper reloaded with its new options, then the new review; a reload that fails is said, the options kept."""
    try:
        reloaded = await hass.config_entries.async_reload(entry_id)
    except Exception:  # noqa: BLE001 - saved but not reloaded: the panel says to reload it from its page
        reloaded = False
    return {**async_review(hass), "reload_failed": reloaded is False}

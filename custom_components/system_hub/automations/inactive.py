"""Inactive automations (Automations tab): those that have not run for a while, without Automation Monitor.

Read from the automations' own state: `last_triggered` older than the days set (or never), turned on or off. An
automation turned off is listed apart (it may be off on purpose, until it is ignored). Ignored ones are left out.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Final

from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

CONF_INACTIVE_DAYS: Final = "inactive_days"
CONF_IGNORED_INACTIVE: Final = "ignored_inactive"
DEFAULT_INACTIVE_DAYS: Final = 60


def inactive_days(options: dict[str, Any] | None) -> int:
    try:
        return max(1, int((options or {}).get(CONF_INACTIVE_DAYS) or DEFAULT_INACTIVE_DAYS))
    except (TypeError, ValueError):
        return DEFAULT_INACTIVE_DAYS


def ignored(options: dict[str, Any] | None) -> list[str]:
    value = (options or {}).get(CONF_IGNORED_INACTIVE)
    return [str(v) for v in value] if isinstance(value, list) else []


def inactive(hass: HomeAssistant, options: dict[str, Any] | None = None) -> dict[str, Any]:
    """The automations that have not run for `inactive_days` (or never), the oldest run first."""
    days = inactive_days(options)
    skip = set(ignored(options))
    cutoff = dt_util.utcnow() - timedelta(days=days)
    registry = er.async_get(hass)
    found = []
    for state in hass.states.async_all("automation"):
        if state.entity_id in skip or state.state not in (STATE_ON, STATE_OFF):
            continue
        last = state.attributes.get("last_triggered")
        when = dt_util.parse_datetime(last) if isinstance(last, str) else last
        if when is not None and when >= cutoff:
            continue
        # A new automation has not had the time to run yet
        created = getattr(registry.async_get(state.entity_id), "created_at", None)
        if created is not None and created >= cutoff:
            continue
        config_id = state.attributes.get("id")
        found.append(
            {
                "entity_id": state.entity_id,
                "name": state.name,
                "last_triggered": when.isoformat() if when else None,
                "enabled": state.state == STATE_ON,
                "edit": f"/config/automation/edit/{config_id}" if config_id else None,
                "trace": f"/config/automation/trace/{config_id}" if config_id else None,
            }
        )
    found.sort(key=lambda a: (not a["enabled"], a["last_triggered"] or ""))
    return {"days": days, "list": found, "ignored": len(skip)}

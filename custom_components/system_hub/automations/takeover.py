"""The settings of the integration the Automations module used to read, taken over once; and the Repairs issue that
says it is no longer needed while it is still set up.

Taken over only for what the module doesn't set yet. Its ignored entities join the module's ignored entities; its
per-automation exclusions ({automation: [lists]}) become the two lists of automations left out.
"""

from __future__ import annotations

from typing import Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir

from ..const import DOMAIN
from . import CONF_EXCLUDE_ENTITIES, _values
from .settings import (
    CONF_CONDITIONAL,
    CONF_EXCLUDED_LABELS,
    CONF_GRACE,
    CONF_IGNORED_ERRORS,
    CONF_NOT_FAILURES,
    CONF_NOT_SOURCES,
    CONF_REPAIRS_FAILED,
    CONF_REPAIRS_LINKED,
    CONF_SKIP_OFF,
    CONF_STREAK,
    CONF_STREAK_OVERRIDES,
    CONF_UNAVAILABLE_MINUTES,
)

FORMER_DOMAIN: Final = "automation_monitor"
ISSUE_REPLACED: Final = "automations_replaced"
# Its option → the module's, for those kept as they are
_SAME: Final = (
    CONF_UNAVAILABLE_MINUTES,
    CONF_SKIP_OFF,
    CONF_EXCLUDED_LABELS,
    CONF_STREAK,
    CONF_STREAK_OVERRIDES,
    CONF_IGNORED_ERRORS,
    CONF_CONDITIONAL,
    CONF_GRACE,
)
_RENAMED: Final = {
    "notify_failed_automations": CONF_REPAIRS_FAILED,
    "notify_linked_entities_unavailable": CONF_REPAIRS_LINKED,
}
_SCOPES: Final = {"failed_automations": CONF_NOT_FAILURES, "linked_entities_unavailable": CONF_NOT_SOURCES}


def _former(hass: HomeAssistant) -> list[Any]:
    return [e for e in hass.config_entries.async_entries(FORMER_DOMAIN) if not e.disabled_by]


def mapped(former: dict[str, Any]) -> dict[str, Any]:
    """Its options under the module's keys."""
    found: dict[str, Any] = {key: former[key] for key in _SAME if key in former}
    found |= {new: bool(former[old]) for old, new in _RENAMED.items() if old in former}
    if ignored := _values(former.get("ignored_entities")):
        found[CONF_EXCLUDE_ENTITIES] = ignored
    exclusions = former.get("excluded_automations")
    if isinstance(exclusions, dict):
        for scope, key in _SCOPES.items():
            listed = sorted(str(e) for e, scopes in exclusions.items() if isinstance(scopes, list) and scope in scopes)
            if listed:
                found[key] = listed
    return found


@callback
def async_take_over(hass: HomeAssistant, current: dict[str, Any]) -> dict[str, Any] | None:
    """The module's settings with those it doesn't set yet taken over; None when there is nothing to take."""
    entries = _former(hass)
    if not entries:
        return None
    taken = mapped({**entries[0].data, **entries[0].options})
    merged = dict(current)
    for key, value in taken.items():
        if key == CONF_EXCLUDE_ENTITIES:
            ids = _values(merged.get(key))
            merged[key] = ids + [v for v in value if v not in ids]
        elif key not in merged:
            merged[key] = value
    return merged if merged != current else None


@callback
def async_check_replaced(hass: HomeAssistant, module_on: bool) -> None:
    """While the module is on and the former integration is still set up, say it can be removed."""
    entries = _former(hass) if module_on else []
    if not entries:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_REPLACED)
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_REPLACED,
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_REPLACED,
        translation_placeholders={"title": entries[0].title or FORMER_DOMAIN},
    )

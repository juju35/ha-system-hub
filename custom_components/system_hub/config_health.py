"""Configuration (Reliability → Configuration): what Home Assistant could not load or set up.

- Automations and scripts it could not load: their configuration is invalid (Home Assistant keeps them as unavailable
  entities with the validation error), with the error and a link to edit them.
- Integrations that need to be signed in again (a reauthentication flow waits), that keep retrying to set up, that
  failed to set up, to migrate or to unload, and those set up but not loaded once Home Assistant runs (their code is
  missing, or failed to import).

Read with the panel's state, from what Home Assistant keeps in memory: nothing is fetched. The Sentinel still reloads
the integrations whose entities are all unavailable; this tab shows what a reload does not fix.
"""

from __future__ import annotations

from typing import Any, Final

from homeassistant.config_entries import SOURCE_IGNORE, SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import CoreState, HomeAssistant, callback

from .const import DOMAIN
from .watchdog.core import IntegrationWatchdog

# The states of a config entry that say something went wrong, and what the tab calls them
ENTRY_PROBLEMS: Final = {
    ConfigEntryState.SETUP_RETRY: "retrying",
    ConfigEntryState.SETUP_ERROR: "setup_error",
    ConfigEntryState.MIGRATION_ERROR: "migration_error",
    ConfigEntryState.FAILED_UNLOAD: "failed_unload",
}


def _not_loaded(hass: HomeAssistant, domain: str) -> list[dict[str, Any]]:
    """The automations or scripts Home Assistant could not load (kept as unavailable entities)."""
    component = hass.data.get(domain)
    found = []
    for entity in list(getattr(component, "entities", None) or []):
        error = getattr(entity, "_validation_error", None)
        if not error:
            continue
        object_id = entity.entity_id.split(".", 1)[1]
        unique = getattr(entity, "unique_id", None)
        edit = (
            f"/config/automation/edit/{unique}"
            if domain == "automation" and unique
            else f"/config/script/edit/{object_id}"
            if domain == "script"
            else None
        )
        found.append(
            {"entity_id": entity.entity_id, "name": entity.name or object_id, "error": str(error)[:500], "edit": edit}
        )
    return sorted(found, key=lambda a: str(a["name"]).casefold())


def _integrations(hass: HomeAssistant, watchdog: IntegrationWatchdog | None) -> list[dict[str, Any]]:
    found = []
    running = hass.state is CoreState.running
    for entry in hass.config_entries.async_entries():
        # A discovery ignored is never set up, on purpose
        if entry.domain == DOMAIN or entry.disabled_by is not None or entry.source == SOURCE_IGNORE:
            continue
        problem = None
        if any(entry.async_get_active_flows(hass, {SOURCE_REAUTH})):
            problem = "reauth"
        elif entry.state in ENTRY_PROBLEMS:
            problem = ENTRY_PROBLEMS[entry.state]
        elif running and entry.state is ConfigEntryState.NOT_LOADED and entry.domain not in hass.config.components:
            problem = "not_loaded"
        # Devices intentionally offline may retry indefinitely. Keep actionable errors visible.
        if (
            problem == "retrying"
            and watchdog is not None
            and (entry.domain in watchdog.ignored or entry.entry_id in watchdog.ignored_entries)
        ):
            continue
        if problem is None:
            continue
        found.append(
            {
                "entry_id": entry.entry_id,
                "domain": entry.domain,
                "title": entry.title,
                "problem": problem,
                "reason": str(entry.reason or "")[:300] or None,
            }
        )
    order = ["reauth", "setup_error", "not_loaded", "migration_error", "failed_unload", "retrying"]
    return sorted(found, key=lambda i: (order.index(i["problem"]), str(i["title"]).casefold()))


@callback
def async_state(hass: HomeAssistant, watchdog: IntegrationWatchdog | None = None) -> dict[str, Any]:
    """What could not be loaded or set up, for the panel's state."""
    automations = _not_loaded(hass, "automation")
    scripts = _not_loaded(hass, "script")
    integrations = _integrations(hass, watchdog)
    bad = automations or scripts or any(i["problem"] in ("reauth", "setup_error", "not_loaded") for i in integrations)
    return {
        "automations": automations,
        "scripts": scripts,
        "integrations": integrations,
        "tone": "bad" if bad else "warn" if integrations else "good",
    }

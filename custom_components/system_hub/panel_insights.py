"""The panel's commands for the breaking changes, broken references, startup, disk forecast, inactive automations,
firmware and maintenance mode (3.21.0). Administrators only, like the rest of the panel."""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any, Final

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv

from . import alerts as alerts_module
from . import dependencies, house, outages, troubleshoot
from . import health_events as health_events_module
from . import host as host_module
from . import maintenance as maintenance_module
from . import quiet_hours as quiet_hours_module
from . import report as report_module
from .automations import insights as automation_insights
from .automations import opposing_commands
from .automations.inactive import CONF_IGNORED_INACTIVE
from .automations.settings import CONF_IGNORED_LINKED, CONF_NORMAL_CONFLICTS
from .const import (
    CONF_IGNORED_ISSUES,
    CONF_SYSTEM,
    DOMAIN,
    MODULE_AUTOMATIONS,
    MODULE_BATTERIES,
    MODULE_CONTAINERS,
    MODULE_GIT_SYNC,
    MODULE_LOGS,
    MODULE_MARKETPLACE,
    MODULE_ORPHANS,
    MODULE_SECURITY,
    MODULE_SILENT,
    MODULE_STARTUP,
    MODULE_WATCHDOG,
)
from .logs import debug, sources
from .marketplace import blueprints as blueprints_module
from .marketplace.breaking import async_breaking_changes
from .orphans import dashboards_review, helpers_review, lifecycle
from .orphans.broken import async_broken_references
from .orphans.const import CONF_IGNORED_LEFTOVERS, CONF_IGNORED_REFERENCES
from .orphans.inventory import InventoryError, async_inventory, async_remove
from .orphans.leftovers import KINDS as LEFTOVER_KINDS
from .orphans.leftovers import async_leftovers, async_remove_leftovers
from .orphans.repair import RepairError, async_apply, async_preview, async_undo
from .orphans.services import NO_RELOAD_KEY
from .orphans.usage import async_mark, async_usage
from .powered import powered_off, powered_settings
from .silent.esphome import esphome_state
from .silent.firmware import firmware_state

CORE_UPDATE_IDS = ("update.home_assistant_core_update",)


def _entry(hass: HomeAssistant) -> ConfigEntry | None:
    return next((e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED), None)


def _module_on(entry: ConfigEntry, module: str) -> bool:
    from . import enabled_modules  # noqa: PLC0415 - avoids a circular import

    return module in enabled_modules(entry)


def _not_on(connection: websocket_api.ActiveConnection, msg: dict[str, Any], module: str) -> None:
    connection.send_error(msg["id"], "not_enabled", f"The {module} module is not turned on")


def _toggle(hass: HomeAssistant, entry: ConfigEntry, module: str, key: str, value: str, ignore: bool) -> list[str]:
    """A value added to (or taken from) a list of a module's settings, saved without a reload."""
    current = dict(entry.options.get(module) or {})
    values = {str(v) for v in current.get(key) or []}
    values = values | {value} if ignore else values - {value}
    options = {**entry.options, module: {**current, key: sorted(values)}}
    hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
    hass.config_entries.async_update_entry(entry, options=options)
    if module == MODULE_ORPHANS:
        entry.runtime_data.orphans_options = options[module]
    if module == MODULE_AUTOMATIONS:
        entry.runtime_data.automations_options = options[module]
    return sorted(values)


def _month(version: str) -> tuple[int, int] | None:
    """A Home Assistant version's release (year, month): 2026.12.1 → (2026, 12)."""
    try:
        year, month = (int(p) for p in str(version).split(".")[:2])
    except ValueError:
        return None
    return year, month


def _core_update(hass: HomeAssistant) -> tuple[str, str, str] | None:
    """The installed and latest versions and release notes of the Core update available (the Supervisor's entity)."""
    from homeassistant.helpers import entity_registry as er  # noqa: PLC0415

    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id("update", "hassio", "home_assistant_core_version_latest")
    for candidate in (entity_id, *CORE_UPDATE_IDS):
        state = hass.states.get(candidate) if candidate else None
        if state is not None and state.state == "on":
            attrs = state.attributes
            return (
                str(attrs.get("installed_version") or ""),
                str(attrs.get("latest_version") or ""),
                str(attrs.get("release_url") or ""),
            )
    return None


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/breaking_changes"})
@websocket_api.async_response
async def ws_breaking_changes(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The breaking changes of the Core update available that concern this instance (None without an update)."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_MARKETPLACE):
        _not_on(connection, msg, MODULE_MARKETPLACE)
        return
    core = _core_update(hass)
    # A patch release (2026.12.0 → 2026.12.1) brings no new breaking change: nothing to read
    installed, latest = (_month(core[0]), _month(core[1])) if core else (None, None)
    if core is None or (installed is not None and installed == latest):
        connection.send_result(msg["id"], None)
        return
    result = await async_breaking_changes(hass, core[1], core[2])
    # The release notes are the latest release's: releases skipped in between are only pointed at
    if installed is not None and latest is not None:
        result["skipped"] = (latest[0] - installed[0]) * 12 + latest[1] - installed[1] > 1
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/references", vol.Optional("force", default=False): bool}
)
@websocket_api.async_response
async def ws_references(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The automations, scripts, scenes and dashboards that point at something gone."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    result = await async_broken_references(hass, entry.runtime_data.ignored_references(), msg["force"])
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/references_ignore",
        vol.Required("key"): str,
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_references_ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A broken reference ("<item>|<entity or device>") left out of the Cleanup tab, or back in."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    ignored_refs = _toggle(hass, entry, MODULE_ORPHANS, CONF_IGNORED_REFERENCES, msg["key"], msg["ignore"])
    connection.send_result(msg["id"], {"ignored": ignored_refs})


def _save_orphans(hass: HomeAssistant, entry: ConfigEntry, key: str, value: Any) -> None:
    """One setting of the Cleanup module saved without a reload."""
    current = dict(entry.options.get(MODULE_ORPHANS) or {})
    options = {**entry.options, MODULE_ORPHANS: {**current, key: value}}
    hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
    hass.config_entries.async_update_entry(entry, options=options)
    entry.runtime_data.orphans_options = options[MODULE_ORPHANS]


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/references_snooze",
        vol.Required("key"): str,
        vol.Optional("fp"): str,
        # Days, or None: until the finding changes; snooze false wakes it up
        vol.Optional("days"): vol.Any(None, vol.All(int, vol.Range(min=1, max=365))),
        vol.Optional("snooze", default=True): bool,
    }
)
@callback
def ws_references_snooze(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A Cleanup finding hidden for some days or until it changes, or shown again."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    now = time.time()
    current = {
        k: v
        for k, v in lifecycle.snoozed(entry.options.get(MODULE_ORPHANS) or {}).items()
        if v.get("until") is None or v["until"] > now
    }
    if msg["snooze"]:
        days = msg.get("days")
        current[msg["key"]] = {"until": now + days * 86400 if days else None, "print": msg.get("fp")}
    else:
        current.pop(msg["key"], None)
    _save_orphans(hass, entry, lifecycle.CONF_SNOOZED, current)
    connection.send_result(msg["id"], {"snoozed": current})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/references_rule",
        vol.Required("rule"): {
            vol.Required("type"): vol.In(lifecycle.RULE_TYPES),
            vol.Required("value"): vol.All(str, vol.Length(min=1, max=200)),
        },
        vol.Optional("add", default=True): bool,
    }
)
@callback
def ws_references_rule(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """An exclusion rule of the Cleanup findings added, or removed."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    rule = {"type": msg["rule"]["type"], "value": msg["rule"]["value"].strip()}
    current = [r for r in lifecycle.rules(entry.options.get(MODULE_ORPHANS) or {}) if r != rule]
    if msg["add"] and rule["value"]:
        current.append(rule)
    _save_orphans(hass, entry, lifecycle.CONF_RULES, current)
    connection.send_result(msg["id"], {"rules": current})


_REPAIR_REF = {
    vol.Required("ref_type"): vol.In(["entity", "action", "notify"]),
    vol.Required("old"): str,
    vol.Optional("new"): vol.Any(str, None),
}


async def _repair(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    run: Callable[[ConfigEntry], Awaitable[dict[str, Any]]],
) -> None:
    """A guided repair command: the Cleanup module on, a refusal sent as its code."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    try:
        result = await run(entry)
    except RepairError as err:
        connection.send_error(msg["id"], err.code, err.code)
        return
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/repair_preview",
        vol.Required("kind"): str,
        vol.Required("item"): str,
        vol.Optional("everywhere", default=False): bool,
        **_REPAIR_REF,
    }
)
@websocket_api.async_response
async def ws_repair_preview(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """What a guided repair of a broken reference would write (nothing written)."""
    await _repair(
        hass,
        connection,
        msg,
        lambda _entry: async_preview(
            hass, msg["kind"], msg["item"], msg["ref_type"], msg["old"], msg.get("new"), msg["everywhere"]
        ),
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/repair_apply",
        vol.Required("targets"): [{vol.Required("kind"): str, vol.Required("id"): str, vol.Required("hash"): str}],
        **_REPAIR_REF,
    }
)
@websocket_api.async_response
async def ws_repair_apply(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A guided repair written: each item only if it is still as previewed, kept for an undo, reloaded, scanned."""
    await _repair(
        hass,
        connection,
        msg,
        lambda entry: async_apply(hass, entry, msg["ref_type"], msg["old"], msg.get("new"), msg["targets"]),
    )


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/repair_undo", vol.Required("repair"): str})
@websocket_api.async_response
async def ws_repair_undo(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A guided repair taken back, item by item, where nothing changed since."""
    await _repair(hass, connection, msg, lambda entry: async_undo(hass, entry, msg["repair"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/leftovers", vol.Optional("force", default=False): bool}
)
@websocket_api.async_response
async def ws_leftovers(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What is left behind: resources, www files, blueprints, custom integrations, labels, areas and floors."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    result = await async_leftovers(hass, entry.runtime_data.ignored_leftovers(), msg["force"])
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/usage", vol.Optional("force", default=False): bool})
@websocket_api.async_response
async def ws_usage(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The helpers, scripts, scenes and groups nothing is seen to use, each with its verdict and its reasons."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    connection.send_result(msg["id"], await async_usage(hass, msg["force"]))


async def _cleanup_call(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any], run: Any
) -> None:
    """A Cleanup command: refused when the module is off, its refusal code sent as the error."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    try:
        result = run()
        if hasattr(result, "__await__"):
            result = await result
    except (helpers_review.HelpersError, dashboards_review.DashboardsError) as err:
        connection.send_error(msg["id"], err.code, err.code)
        return
    connection.send_result(msg["id"], result)


# The blueprint a command acts on
BLUEPRINT_TARGET: Final = {
    vol.Required("domain"): vol.In(blueprints_module.DOMAINS),
    vol.Required("path"): vol.All(str, vol.Length(min=6, max=255)),
}


async def _blueprint_call(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any], run: Any
) -> None:
    """A blueprint command (Updates or Cleanup tab): refused when both modules are off, its refusal code sent as the
    error."""
    entry = _entry(hass)
    if entry is None or not (_module_on(entry, MODULE_MARKETPLACE) or _module_on(entry, MODULE_ORPHANS)):
        _not_on(connection, msg, MODULE_MARKETPLACE)
        return
    try:
        connection.send_result(msg["id"], await run())
    except blueprints_module.BlueprintError as err:
        connection.send_error(msg["id"], err.code, err.code)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/blueprint_update",
        **BLUEPRINT_TARGET,
        vol.Required("previewed"): vol.All(str, vol.Length(max=blueprints_module.MAX_RAW)),
    }
)
@websocket_api.async_response
async def ws_blueprint_update(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A blueprint replaced by its source's version, only the one previewed, a copy kept."""
    await _blueprint_call(
        hass,
        connection,
        msg,
        lambda: blueprints_module.async_update(hass, msg["domain"], msg["path"], msg["previewed"]),
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/blueprint_keep",
        **BLUEPRINT_TARGET,
    }
)
@websocket_api.async_response
async def ws_blueprint_keep(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A copy of a blueprint kept before its removal."""
    await _blueprint_call(hass, connection, msg, lambda: blueprints_module.async_keep(hass, msg["domain"], msg["path"]))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/blueprint_backups"})
@websocket_api.async_response
async def ws_blueprint_backups(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The copies of the blueprints replaced."""
    await _blueprint_call(hass, connection, msg, lambda: blueprints_module.async_backups(hass))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/blueprint_restore",
        **BLUEPRINT_TARGET,
    }
)
@websocket_api.async_response
async def ws_blueprint_restore(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The copy of a blueprint put back."""
    await _blueprint_call(
        hass, connection, msg, lambda: blueprints_module.async_restore(hass, msg["domain"], msg["path"])
    )


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/dashboards_review"})
@websocket_api.async_response
async def ws_dashboards_review(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The dashboard resources with their cards, missing local pictures, public files of www/, restore points."""
    await _cleanup_call(hass, connection, msg, lambda: dashboards_review.async_review(hass))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/dashboards_resource_remove", vol.Required("resource_id"): str}
)
@websocket_api.async_response
async def ws_dashboards_resource_remove(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A card resource no card uses removed, checked again first."""
    await _cleanup_call(
        hass, connection, msg, lambda: dashboards_review.async_remove_resource(hass, msg["resource_id"])
    )


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/helpers_review"})
@websocket_api.async_response
async def ws_helpers_review(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The helpers and groups that can't work as meant, each with its chain of sources."""
    await _cleanup_call(hass, connection, msg, lambda: helpers_review.async_review(hass))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/helpers_preview", vol.Required("entry_id"): str, vol.Required("source"): str}
)
@websocket_api.async_response
async def ws_helpers_preview(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Whether another source fits a helper (unit, state class), nothing changed."""
    await _cleanup_call(
        hass, connection, msg, lambda: helpers_review.preview_source(hass, msg["entry_id"], msg["source"])
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/helpers_replace",
        vol.Required("entry_id"): str,
        vol.Required("old"): str,
        vol.Required("new"): str,
    }
)
@websocket_api.async_response
async def ws_helpers_replace(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A helper's source replaced, refused if it changed meanwhile or the new one does not fit."""
    await _cleanup_call(
        hass,
        connection,
        msg,
        lambda: helpers_review.async_replace_source(hass, msg["entry_id"], msg["old"], msg["new"]),
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/helpers_drop", vol.Required("entry_id"): str, vol.Required("gone"): [str]}
)
@websocket_api.async_response
async def ws_helpers_drop(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The members gone removed from a group, the others kept."""
    await _cleanup_call(
        hass, connection, msg, lambda: helpers_review.async_drop_members(hass, msg["entry_id"], msg["gone"])
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/inventory", vol.Optional("force", default=False): bool}
)
@websocket_api.async_response
async def ws_inventory(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The inventory review: empty floors and areas, unused labels and blueprints, customizations of entities gone,
    integrations without a device or an entity, areas without sensor — each with where it was looked for."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    connection.send_result(msg["id"], await async_inventory(hass, msg["force"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/inventory_remove",
        vol.Required("kind"): vol.In(("floor", "area", "label")),
        vol.Required("item_id"): str,
    }
)
@websocket_api.async_response
async def ws_inventory_remove(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Removes a floor, an area or a label still unused on a fresh scan, then sends the new review."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    try:
        result = await async_remove(hass, msg["kind"], msg["item_id"])
    except InventoryError as err:
        connection.send_error(msg["id"], err.code, err.code)
        return
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/usage_mark",
        vol.Required("entity_id"): str,
        vol.Optional("checked", default=True): bool,
    }
)
@websocket_api.async_response
async def ws_usage_mark(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """An item marked as checked (it counts as unused until its reasons change), or no longer."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    if not await async_mark(hass, msg["entity_id"], msg["checked"]):
        connection.send_error(msg["id"], "not_found", "Not in the list")
        return
    connection.send_result(msg["id"], await async_usage(hass))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/leftovers_remove",
        vol.Required("kind"): vol.In([k for k in LEFTOVER_KINDS if k != "integration"]),
        vol.Required("ids"): vol.All([str], vol.Length(min=1, max=1000)),
    }
)
@websocket_api.async_response
async def ws_leftovers_remove(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Remove leftovers of one kind (each checked again first); the panel asks before."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    removed = await async_remove_leftovers(hass, msg["kind"], msg["ids"])
    connection.send_result(msg["id"], {"removed": removed})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/leftovers_ignore",
        vol.Required("key"): str,
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_leftovers_ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A leftover ("<kind>|<id>") left out of the Cleanup tab, or back in."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_ORPHANS):
        _not_on(connection, msg, MODULE_ORPHANS)
        return
    ignored = _toggle(hass, entry, MODULE_ORPHANS, CONF_IGNORED_LEFTOVERS, msg["key"], msg["ignore"])
    connection.send_result(msg["id"], {"ignored": ignored})


async def _answer(connection: websocket_api.ActiveConnection, msg: dict[str, Any], call: Awaitable[Any]) -> None:
    """Sends what `call` answers; a ValueError (nothing by that id) as not_found."""
    try:
        result = await call
    except ValueError as err:
        connection.send_error(msg["id"], "not_found", str(err))
        return
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/automation_why",
        vol.Required("entity_id"): str,
        vol.Optional("hours", default=24): vol.All(int, vol.Range(min=1, max=24 * 14)),
    }
)
@websocket_api.async_response
async def ws_automation_why(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """How the runs of an automation ended over a period, and what stopped them."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_AUTOMATIONS):
        _not_on(connection, msg, MODULE_AUTOMATIONS)
        return
    await _answer(connection, msg, automation_insights.async_why(hass, msg["entity_id"], msg["hours"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/automation_dry_run",
        vol.Required("entity_id"): str,
        vol.Optional("trigger"): vol.All(str, vol.Length(max=128)),
        vol.Optional("states"): vol.All({str: vol.All(str, vol.Length(max=255))}, vol.Length(max=50)),
    }
)
@websocket_api.async_response
async def ws_automation_dry_run(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """What an automation or a script would do right now, nothing run."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_AUTOMATIONS):
        _not_on(connection, msg, MODULE_AUTOMATIONS)
        return
    await _answer(
        connection,
        msg,
        automation_insights.async_dry_run(hass, msg["entity_id"], msg.get("trigger"), msg.get("states")),
    )


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/automation_audit"})
@callback
def ws_automation_audit(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The automations and scripts with a written mistake that makes them silently do nothing."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_AUTOMATIONS):
        _not_on(connection, msg, MODULE_AUTOMATIONS)
        return
    tracker = entry.runtime_data.automations
    connection.send_result(
        msg["id"],
        {"items": automation_insights.async_audit(hass), **opposing_commands(hass, tracker)},
    )


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/house"})
@callback
def ws_house(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The home floor by floor, room by room, each device with what it is and how it does (Devices → House)."""
    connection.send_result(msg["id"], house.async_house(hass, connection.refresh_token_id))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/dependencies"})
@websocket_api.async_response
async def ws_dependencies(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Explore registered relationships and known references in House."""
    await _answer(connection, msg, dependencies.async_dependencies(hass))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/house_device", vol.Required("device_id"): str})
@websocket_api.async_response
async def ws_house_device(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A device: how it connects, what uses it and what depends on it."""
    await _answer(connection, msg, house.async_device(hass, msg["device_id"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/outages", vol.Optional("force", default=False): bool}
)
@websocket_api.async_response
async def ws_outages(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Reliability → Outages: the devices that went offline over the last days, grouped when together."""
    await _answer(connection, msg, outages.async_outages(hass, msg["force"]))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/device_history", vol.Required("device_id"): str})
@websocket_api.async_response
async def ws_device_history(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A device's offline spells over the last days and the devices that went offline with it (House dialog)."""
    await _answer(connection, msg, outages.async_device_history(hass, msg["device_id"]))


async def _troubleshoot(connection: websocket_api.ActiveConnection, msg: dict[str, Any], call: Awaitable[Any]) -> None:
    """A troubleshooting command: a refusal sent as its code."""
    try:
        result = await call
    except troubleshoot.TroubleshootError as err:
        connection.send_error(msg["id"], err.code, err.code)
        return
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/troubleshoot", vol.Required("device_id"): str})
@websocket_api.async_response
async def ws_troubleshoot(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The checks offered for one device (House dialog) and what came of the last ones."""
    await _troubleshoot(connection, msg, troubleshoot.async_plan(hass, msg["device_id"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/troubleshoot_run", vol.Required("device_id"): str, vol.Required("step"): str}
)
@websocket_api.async_response
async def ws_troubleshoot_run(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Runs one step on one device, then reads its entities again and keeps the outcome."""
    await _troubleshoot(connection, msg, troubleshoot.async_run(hass, msg["device_id"], msg["step"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/troubleshoot_record",
        vol.Required("device_id"): str,
        vol.Required("step"): str,
        vol.Required("result"): vol.In(troubleshoot.RESULTS),
        vol.Optional("error"): str,
    }
)
@websocket_api.async_response
async def ws_troubleshoot_record(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Keeps the outcome of a step the panel ran through the device's integration."""
    await _troubleshoot(
        connection,
        msg,
        troubleshoot.async_record(hass, msg["device_id"], msg["step"], msg["result"], msg.get("error")),
    )


async def _debug(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any], call: Callable[[], Any]
) -> None:
    """A debug session command: the Logs module on, a refusal sent as its code."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_LOGS):
        _not_on(connection, msg, MODULE_LOGS)
        return
    try:
        result = call()
        if isinstance(result, Awaitable):
            result = await result
    except debug.DebugError as err:
        connection.send_error(msg["id"], err.code, err.code)
        return
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/debug_sessions"})
@websocket_api.async_response
async def ws_debug_sessions(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The debug sessions running and the last ones ended (Logs tab)."""
    await _debug(hass, connection, msg, lambda: debug.sessions(hass).state())


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/debug_start",
        vol.Required("domain"): str,
        vol.Optional("minutes", default=15): vol.Coerce(int),
    }
)
@websocket_api.async_response
async def ws_debug_start(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Debug logging for one integration for a set time, its levels put back after."""
    await _debug(hass, connection, msg, lambda: debug.async_start(hass, msg["domain"], msg["minutes"]))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/debug_stop", vol.Required("domain"): str})
@websocket_api.async_response
async def ws_debug_stop(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Ends a debug session now, its levels put back."""
    await _debug(hass, connection, msg, lambda: debug.async_stop(hass, msg["domain"]))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/debug_report", vol.Required("domain"): str})
@websocket_api.async_response
async def ws_debug_report(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A debug session's lines, redacted, as a file to download."""
    await _debug(hass, connection, msg, lambda: debug.async_report(hass, msg["domain"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/debug_source_start",
        vol.Required("kind"): vol.In(["esphome", "mqtt"]),
        vol.Required("target"): str,
        vol.Optional("minutes", default=15): vol.Coerce(int),
    }
)
@websocket_api.async_response
async def ws_debug_source_start(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A debug session on an ESPHome device's own logs or on an MQTT topic, for a set time."""
    await _debug(hass, connection, msg, lambda: sources.async_start(hass, msg["kind"], msg["target"], msg["minutes"]))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/mqtt_retained", vol.Required("topic"): str})
@websocket_api.async_response
async def ws_mqtt_retained(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The retained messages of a topic filter, read for a few seconds (the preview before clearing)."""
    await _debug(hass, connection, msg, lambda: sources.async_retained(hass, msg["topic"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/mqtt_retained_clear",
        vol.Required("topic"): str,
        vol.Required("topics"): vol.All([str], vol.Length(min=1, max=sources.MAX_RETAINED)),
    }
)
@websocket_api.async_response
async def ws_mqtt_retained_clear(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Clears retained messages, only among those of the last preview of the same filter."""

    async def _clear() -> dict[str, Any]:
        return await sources.async_clear_retained(hass, msg["topic"], msg["topics"])

    await _debug(hass, connection, msg, _clear)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/forecast"})
@websocket_api.async_response
async def ws_forecast(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The disk's pace and what grows the most (System tab)."""
    entry = _entry(hass)
    if entry is None or entry.runtime_data.forecast is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    connection.send_result(msg["id"], await entry.runtime_data.forecast.async_state())


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/automations_ignore",
        vol.Required("entity_id"): str,
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_automations_ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """An inactive automation left out of the Automations tab (or back in)."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_AUTOMATIONS):
        _not_on(connection, msg, MODULE_AUTOMATIONS)
        return
    values = _toggle(hass, entry, MODULE_AUTOMATIONS, CONF_IGNORED_INACTIVE, msg["entity_id"], msg["ignore"])
    connection.send_result(msg["id"], {"ignored": values})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/linked_ignore",
        vol.Required("entity_id"): cv.entity_id,
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_linked_ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """An entity allowed to be unavailable: no longer among the unavailable linked entities (or back in)."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_AUTOMATIONS):
        _not_on(connection, msg, MODULE_AUTOMATIONS)
        return
    values = _toggle(hass, entry, MODULE_AUTOMATIONS, CONF_IGNORED_LINKED, msg["entity_id"], msg["ignore"])
    if (tracker := entry.runtime_data.automations) is not None:
        tracker.async_ignored_changed()
    connection.send_result(msg["id"], {"ignored": values})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/conflict",
        # entity|automation|automation, as conflicts.pair_key writes it
        vol.Required("key"): vol.All(
            str, vol.Length(max=800), vol.Match(r"^[a-z0-9_]+\.[a-z0-9_]+(\|automation\.[a-z0-9_]+){2}$")
        ),
        vol.Required("action"): vol.In(("done", "normal", "watch")),
    }
)
@callback
def ws_conflict(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Opposing commands dealt with (told again if they come back), normal (never told) or watched again."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_AUTOMATIONS):
        _not_on(connection, msg, MODULE_AUTOMATIONS)
        return
    tracker = entry.runtime_data.automations
    if msg["action"] == "done":
        if tracker is not None:
            tracker.conflicts.forget(msg["key"])
    else:
        _toggle(hass, entry, MODULE_AUTOMATIONS, CONF_NORMAL_CONFLICTS, msg["key"], msg["action"] == "normal")
    connection.send_result(msg["id"], opposing_commands(hass, tracker))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/host_ignore",
        # type|context|reference, as host.issue_key writes it
        vol.Required("key"): vol.All(str, vol.Length(max=300), vol.Match(r"^[a-z0-9_]+\|[a-z0-9_]*\|[^\r\n]*$")),
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_host_ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A Supervisor issue always ignored, even raised again under another uuid (or counted again)."""
    entry = _entry(hass)
    if entry is None or not host_module.available(hass):
        connection.send_error(msg["id"], "not_supported", "No Supervisor")
        return
    _toggle(hass, entry, CONF_SYSTEM, CONF_IGNORED_ISSUES, msg["key"], msg["ignore"])
    connection.send_result(msg["id"], host_module.async_state(hass))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/firmware"})
@callback
def ws_firmware(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The coordinators and the device firmware updates of the radio networks (Silent devices tab)."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_SILENT):
        _not_on(connection, msg, MODULE_SILENT)
        return
    connection.send_result(msg["id"], firmware_state(hass))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/esphome"})
@callback
def ws_esphome(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The ESPHome nodes and Device Builder (Silent devices tab)."""
    entry = _entry(hass)
    if entry is None or not _module_on(entry, MODULE_SILENT):
        _not_on(connection, msg, MODULE_SILENT)
        return
    off = powered_off(hass, powered_settings(entry.options))
    connection.send_result(msg["id"], esphome_state(hass, entry.options.get(MODULE_SILENT), off))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/maintenance",
        vol.Required("action"): vol.In(("start", "stop", "extend")),
        vol.Optional("minutes"): vol.Any(
            None, vol.All(vol.Coerce(int), vol.Range(min=1, max=maintenance_module.MAX_MINUTES))
        ),
        vol.Optional("reason", default=""): vol.All(str, vol.Length(max=100)),
        vol.Optional("target"): {
            vol.Optional(key): vol.All([vol.All(str, vol.Length(max=255))], vol.Length(max=200))
            for key in maintenance_module.TARGET_KEYS
        },
    }
)
@websocket_api.async_response
async def ws_maintenance(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Start (for some minutes, or until stopped, pausing some automations), extend or stop the maintenance mode."""
    maintenance = await maintenance_module.async_setup(hass)
    if msg["action"] == "start":
        await maintenance.async_start(msg.get("minutes"), msg["reason"], msg.get("target"))
    elif msg["action"] == "extend":
        await maintenance.async_extend(msg.get("minutes") or 60)
    else:
        await maintenance.async_stop()
    connection.send_result(msg["id"], maintenance.state())


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/health_events"})
@callback
def ws_health_events(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The health events: each kind with its limits, sent and held over 24 h."""
    connection.send_result(msg["id"], health_events_module.async_setup(hass).catalogue())


# The report's settings as the Settings tab sends them, checked again by report.settings()
REPORT_SETTINGS = vol.Schema(
    {
        vol.Required(report_module.CONF_ENABLED): bool,
        vol.Required(report_module.CONF_WEEKDAY): vol.In(report_module.WEEKDAYS),
        vol.Required(report_module.CONF_TIME): vol.Match(r"^([01]\d|2[0-3]):[0-5]\d$"),
        vol.Required(report_module.CONF_NOTIFY_SERVICES): [vol.Match(r"^notify\.\w+$")],
        vol.Required(report_module.CONF_PERSISTENT): bool,
        vol.Required(report_module.CONF_SKIP_OK): bool,
        vol.Required(report_module.CONF_SECTIONS): [vol.In(report_module.SECTIONS)],
    }
)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/report"})
@websocket_api.async_response
async def ws_report(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The weekly report's settings and each of its parts as it reads now (Settings tab)."""
    if (entry := _entry(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    from . import enabled_modules  # noqa: PLC0415 - avoids a circular import

    state = await report_module.async_panel_state(
        hass, entry.runtime_data, entry.options.get(report_module.CONF_REPORT), enabled_modules(entry)
    )
    connection.send_result(msg["id"], state)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/report_save",
        vol.Required("settings"): REPORT_SETTINGS,
        vol.Optional("send", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_report_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save the report's settings and schedule it again, without a reload; with send, a preview sent with them."""
    if (entry := _entry(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    chosen = report_module.settings(msg["settings"])
    data = entry.runtime_data
    if msg["send"]:
        # A preview: what the settings on screen would send, saved or not
        await report_module.async_send(hass, data, chosen, preview=True)
        connection.send_result(msg["id"], chosen)
        return
    options = {**entry.options, report_module.CONF_REPORT: chosen}
    if options != entry.options:
        hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
        hass.config_entries.async_update_entry(entry, options=options)
    if data.report_unsub is not None:
        data.report_unsub()
    data.report_unsub = report_module.async_schedule(hass, data, chosen)
    connection.send_result(msg["id"], chosen)


def notification_targets(entry: ConfigEntry) -> list[dict[str, Any]]:
    """Where each module turned on sends its notifications (Settings → Notifications): on or off, the notify
    actions, and whether a persistent notification is made too."""
    from . import enabled_modules, module_options  # noqa: PLC0415 - avoids a circular import

    modules = enabled_modules(entry)
    found = []
    for module, notify_key, persistent in (
        # A refused login from the Internet, a container down, an integration reloaded, a battery low, a commit
        (MODULE_SECURITY, "notify", True),
        (MODULE_CONTAINERS, "notify", True),
        (MODULE_WATCHDOG, None, True),
        (MODULE_BATTERIES, None, True),
        (MODULE_GIT_SYNC, None, False),
    ):
        if module not in modules:
            continue
        options = module_options(entry, module)
        if module == MODULE_GIT_SYNC:
            service = str(options.get("notify_service") or "").strip()
            services = [service if "." in service else f"notify.{service}"] if service else []
            on = bool(services)
        else:
            services = [str(s) for s in options.get("notify_services") or []]
            on = bool(options.get(notify_key, True)) if notify_key else True
        found.append({"module": module, "on": on, "services": services, "persistent": persistent and on})
    report = report_module.settings(entry.options.get(report_module.CONF_REPORT))
    found.append(
        {
            "module": "report",
            "on": report[report_module.CONF_ENABLED],
            "services": report[report_module.CONF_NOTIFY_SERVICES],
            "persistent": report[report_module.CONF_PERSISTENT] or not report[report_module.CONF_NOTIFY_SERVICES],
        }
    )
    return found


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/notifications"})
@websocket_api.async_response
async def ws_notifications(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Where each module sends its notifications, and whether a maintenance pauses them now."""
    if (entry := _entry(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    connection.send_result(
        msg["id"],
        {
            "modules": notification_targets(entry),
            "alerts": alert_channels(entry),
            "maintenance": maintenance_module.active(hass),
            "quiet": quiet_state(hass, entry),
        },
    )


def alert_channels(entry: ConfigEntry) -> list[dict[str, Any]]:
    """Each kind of alert of the modules turned on, with the channels it is sent on (Settings → Notifications)."""
    from . import enabled_modules  # noqa: PLC0415 - avoids a circular import

    modules = enabled_modules(entry)
    chosen = alerts_module.settings(entry.options.get(alerts_module.CONF_NOTIFICATIONS))
    return [
        {"kind": kind, "module": module, "severity": severity, "channels": chosen[kind]}
        for kind, (module, severity, _channels) in alerts_module.ALERTS.items()
        if module in modules
    ]


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/notifications_save",
        vol.Required("alerts"): {
            vol.In(list(alerts_module.ALERTS)): {
                vol.Optional(alerts_module.PERSISTENT): bool,
                vol.Optional(alerts_module.MOBILE): bool,
            }
        },
    }
)
@websocket_api.async_response
async def ws_notifications_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save the channels of the kinds of alert sent, without a reload: each alert reads them when it is raised."""
    if (entry := _entry(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    current = alerts_module.settings(entry.options.get(alerts_module.CONF_NOTIFICATIONS))
    for kind, channels in msg["alerts"].items():
        current[kind].update({c: v for c, v in channels.items() if c in current[kind]})
    options = {**entry.options, alerts_module.CONF_NOTIFICATIONS: current}
    if options != entry.options:
        hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
        hass.config_entries.async_update_entry(entry, options=options)
    connection.send_result(msg["id"], {"alerts": alert_channels(entry)})


def quiet_state(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """The quiet hours as saved, whether they are on now, and how many alerts wait."""
    quiet = quiet_hours_module.get(hass)
    return {
        **quiet_hours_module.settings(entry.options.get(quiet_hours_module.CONF_QUIET_HOURS)),
        "now": quiet_hours_module.active(hass),
        "held": len(quiet.held) if quiet is not None else 0,
    }


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/quiet_hours_save",
        vol.Optional(quiet_hours_module.CONF_ENABLED): bool,
        vol.Optional(quiet_hours_module.CONF_START): cv.time,
        vol.Optional(quiet_hours_module.CONF_END): cv.time,
        vol.Optional(quiet_hours_module.CONF_ERRORS): bool,
    }
)
@websocket_api.async_response
async def ws_quiet_hours_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save the quiet hours without a reload (read at each alert); turned off, what waited is sent at once."""
    if (entry := _entry(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    current = quiet_hours_module.settings(entry.options.get(quiet_hours_module.CONF_QUIET_HOURS))
    for key in (quiet_hours_module.CONF_ENABLED, quiet_hours_module.CONF_ERRORS):
        if key in msg:
            current[key] = msg[key]
    for key in (quiet_hours_module.CONF_START, quiet_hours_module.CONF_END):
        if key in msg:
            current[key] = msg[key].strftime("%H:%M:%S")
    options = {**entry.options, quiet_hours_module.CONF_QUIET_HOURS: current}
    if options != entry.options:
        hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
        hass.config_entries.async_update_entry(entry, options=options)
    if not quiet_hours_module.active(hass) and (quiet := quiet_hours_module.get(hass)) is not None:
        await quiet.async_flush()
    connection.send_result(msg["id"], quiet_state(hass, entry))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/startup_ack"})
@websocket_api.async_response
async def ws_startup_ack(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The last start's slower integrations acknowledged, until the next start (Startup tab)."""
    entry = _entry(hass)
    if entry is None or entry.runtime_data.startup is None:
        _not_on(connection, msg, MODULE_STARTUP)
        return
    await entry.runtime_data.startup.async_acknowledge()
    connection.send_result(msg["id"], entry.runtime_data.startup.state())


COMMANDS = (
    ws_blueprint_update,
    ws_blueprint_backups,
    ws_blueprint_keep,
    ws_blueprint_restore,
    ws_health_events,
    ws_dashboards_review,
    ws_dashboards_resource_remove,
    ws_helpers_review,
    ws_helpers_preview,
    ws_helpers_replace,
    ws_helpers_drop,
    ws_debug_source_start,
    ws_mqtt_retained,
    ws_mqtt_retained_clear,
    ws_inventory,
    ws_inventory_remove,
    ws_usage,
    ws_usage_mark,
    ws_notifications,
    ws_notifications_save,
    ws_quiet_hours_save,
    ws_startup_ack,
    ws_report,
    ws_report_save,
    ws_breaking_changes,
    ws_references,
    ws_references_ignore,
    ws_references_snooze,
    ws_references_rule,
    ws_repair_preview,
    ws_repair_apply,
    ws_repair_undo,
    ws_leftovers,
    ws_leftovers_remove,
    ws_leftovers_ignore,
    ws_forecast,
    ws_automations_ignore,
    ws_linked_ignore,
    ws_conflict,
    ws_host_ignore,
    ws_automation_why,
    ws_automation_dry_run,
    ws_automation_audit,
    ws_house,
    ws_house_device,
    ws_outages,
    ws_device_history,
    ws_troubleshoot,
    ws_troubleshoot_run,
    ws_troubleshoot_record,
    ws_debug_sessions,
    ws_debug_start,
    ws_debug_stop,
    ws_debug_report,
    ws_dependencies,
    ws_firmware,
    ws_esphome,
    ws_maintenance,
)


def async_register(hass: HomeAssistant) -> None:
    for command in COMMANDS:
        websocket_api.async_register_command(hass, command)

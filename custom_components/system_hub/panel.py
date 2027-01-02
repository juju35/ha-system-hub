"""Sidebar panel (administrators): one tab per module turned on, the System tab and the settings.

The panel draws its own content from the `system_hub/state` WebSocket command, which gathers what every module
holds, and the System Monitor sensors; `system_hub/update_settings` turns modules on or off and orders the tabs.
The actions of the panel are the integration's own actions, called by the panel.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from . import automations, config_health, house_docs, options_yaml, panel_insights
from . import host as host_module
from . import maintenance as maintenance_module
from .backup_source import addon_next, database_addon, selected_backup
from .const import (
    BUTTONS,
    CONF_BACKUP_MAX_AGE,
    CONF_BUTTONS,
    CONF_HIDE_HEADER,
    CONF_HOUSE_BASEMENT,
    CONF_HOUSE_CARS,
    CONF_HOUSE_HIDDEN,
    CONF_HOUSE_ORDER,
    CONF_HOUSE_ROOMS,
    CONF_HOUSE_STYLE,
    CONF_MODULES,
    CONF_PHONE_HEADER,
    CONF_SHORTCUTS,
    CONF_SYSTEM,
    CONF_TABS,
    DEFAULT_BACKUP_MAX_AGE,
    DEFAULT_SHORTCUTS,
    DEFAULT_THRESHOLDS,
    DOMAIN,
    HIDE_HEADER_CHOICES,
    HIDE_HEADER_OFF,
    HOUSE_OUTSIDE,
    HOUSE_ROOM_KINDS,
    HOUSE_STYLES,
    MODULE_AUTOMATIONS,
    MODULE_BACKUPS,
    MODULE_DATABASE,
    MODULE_GIT_SYNC,
    MODULE_LOGS,
    MODULE_MARKETPLACE,
    MODULE_PURGE,
    MODULE_SECURITY,
    MODULE_SILENT,
    MODULES,
    PANEL_PATH,
    PHONE_HEADERS,
    SHORTCUTS,
    SOURCE_PANEL,
    TAB_STATUS,
    TAB_SYSTEM,
    VERSION,
)
from .containers.const import SLUG_CORE, SLUG_SUPERVISOR
from .containers.flow import stoppable_processes
from .database import database_advice, database_state
from .database import settings as database_settings
from .database.statistics import async_all_statistics, async_clear_statistics, async_orphaned_statistics
from .entity import unique_id as entity_unique_id
from .house_rooms import drawn_rooms, picked_cars
from .logs import CONF_IGNORED_MESSAGES
from .logs import settings as logs_settings
from .marketplace import refresher as refresher_module
from .marketplace.health import CONF_CHECKED, async_extension_health, checked_key
from .marketplace.ignored import is_ignored
from .marketplace.loaded import async_versions
from .marketplace.notes import async_pending_notes
from .marketplace.repository_notes import MAX_NOTE_LENGTH
from .orphans import panel as orphans_panel
from .orphans.broken import cached_count as references_count
from .orphans.leftovers import cached_count as leftovers_count
from .orphans.services import NO_RELOAD_KEY
from .powered import (
    CONF_DEVICES,
    CONF_GRACE,
    CONF_POWERED,
    CONF_SWITCH,
    CONF_WHEN_UNAVAILABLE,
    MAX_GRACE,
    PLUG_DOMAINS,
    plug_status,
    powered_off,
    powered_settings,
)
from .purge import CONF_DIRECTORIES
from .purge import flow as purge_flow
from .purge import settings as purge_settings
from .security import (
    CONF_ALLOWED_ADDONS,
    CONF_IGNORED_CLEAR,
    CONF_IGNORED_IPS,
    CONF_IGNORED_MFA,
    security_state,
)
from .security import settings as security_settings
from .silent import CONF_IGNORED_DEVICES, silent_state
from .silent import settings as silent_settings
from .silent.bluetooth import bluetooth_state
from .silent.expected import (
    CONF_ENTITY_ID,
    CONF_EXPECTED,
    CONF_MINUTES,
    MAX_EXPECTED,
    MAX_MINUTES,
    MIN_MINUTES,
    expected_settings,
    expected_state,
)

STATIC_URL = f"/{DOMAIN}_static"
FRONTEND_DIR = Path(__file__).parent / "frontend"
MODULE = "system-hub-panel.js"
ELEMENT = "system-hub-panel"
# The sidebar icon: the Status tab's emblem (frontend/system-hub-icons.js, loaded on every page). Its badge follows
# the Status tab in each browser, drawn there: the panel is never registered again for it, which would rebuild an open
# panel on its first tab.
ICONS_MODULE = "system-hub-icons.js"
SIDEBAR_ICON = "system-hub:status"
TITLE = "System Hub"
TABS = (TAB_STATUS, TAB_SYSTEM, *MODULES)

# System Monitor sensors shown in the System tab, by translation key; per-disk and per-interface ones carry their
# mount point or interface in their name.
SYSTEM_KEYS = (
    "processor_use",
    "processor_temperature",
    "memory_use_percent",
    "memory_use",
    "memory_free",
    "swap_use_percent",
    "swap_use",
    "swap_free",
    "ipv4_address",
    "network_in",
    "network_out",
    "load_1m",
    "load_5m",
    "load_15m",
    "last_boot",
    "disk_use_percent",
    "disk_use",
    "disk_free",
    "throughput_network_in",
    "throughput_network_out",
)


def _version() -> str:
    manifest = json.loads((Path(__file__).parent / "manifest.json").read_text(encoding="utf-8"))
    return str(manifest.get("version", "0"))


async def async_register_panel(hass: HomeAssistant) -> None:
    """Serve the panel's module (once per run), add it to the sidebar for administrators and its commands."""
    if "frontend" not in hass.config.components:
        return
    from homeassistant.components import frontend  # noqa: PLC0415 - the frontend is optional
    from homeassistant.components.http import StaticPathConfig  # noqa: PLC0415

    data = hass.data.setdefault(DOMAIN, {})
    if not data.get("panel_registered"):
        # Cached by the browser: the panel URL carries the version, so a new release is fetched again.
        await hass.http.async_register_static_paths([StaticPathConfig(STATIC_URL, str(FRONTEND_DIR), True)])
        websocket_api.async_register_command(hass, ws_state)
        websocket_api.async_register_command(hass, ws_update_settings)
        websocket_api.async_register_command(hass, ws_options_flow)
        websocket_api.async_register_command(hass, ws_loaded_versions)
        websocket_api.async_register_command(hass, ws_stoppable_processes)
        websocket_api.async_register_command(hass, ws_backup_source)
        websocket_api.async_register_command(hass, orphans_panel.ws_orphans)
        websocket_api.async_register_command(hass, orphans_panel.ws_recycle_bin)
        websocket_api.async_register_command(hass, orphans_panel.ws_recycle_restore)
        websocket_api.async_register_command(hass, orphans_panel.ws_recycle_empty)
        websocket_api.async_register_command(hass, ws_updates_ignore)
        websocket_api.async_register_command(hass, ws_pending_notes)
        websocket_api.async_register_command(hass, ws_marketplace_note)
        websocket_api.async_register_command(hass, ws_silent_ignore)
        websocket_api.async_register_command(hass, ws_powered_save)
        websocket_api.async_register_command(hass, ws_expected_save)
        websocket_api.async_register_command(hass, ws_extension_health)
        websocket_api.async_register_command(hass, ws_extension_check)
        websocket_api.async_register_command(hass, ws_silent_bluetooth)
        websocket_api.async_register_command(hass, ws_logs_ignore)
        websocket_api.async_register_command(hass, ws_database)
        websocket_api.async_register_command(hass, ws_database_advice)
        websocket_api.async_register_command(hass, ws_statistics)
        websocket_api.async_register_command(hass, ws_host)
        websocket_api.async_register_command(hass, ws_host_fix)
        websocket_api.async_register_command(hass, ws_statistics_clear)
        websocket_api.async_register_command(hass, ws_statistics_all)
        websocket_api.async_register_command(hass, ws_purge)
        websocket_api.async_register_command(hass, ws_purge_browse)
        websocket_api.async_register_command(hass, ws_purge_set_folders)
        websocket_api.async_register_command(hass, ws_security)
        websocket_api.async_register_command(hass, ws_access_review)
        websocket_api.async_register_command(hass, ws_access_known)
        websocket_api.async_register_command(hass, ws_security_revoke)
        websocket_api.async_register_command(hass, ws_security_signout)
        websocket_api.async_register_command(hass, ws_security_ignore)
        websocket_api.async_register_command(hass, ws_security_ack)
        websocket_api.async_register_command(hass, ws_security_allow_addon)
        websocket_api.async_register_command(hass, ws_security_ignore_clear)
        websocket_api.async_register_command(hass, ws_security_ignore_mfa)
        websocket_api.async_register_command(hass, ws_security_outbound)
        panel_insights.async_register(hass)
        options_yaml.async_register(hass)
        house_docs.async_register_views(hass)
        data["version"] = await hass.async_add_executor_job(_version)
        frontend.add_extra_js_url(hass, f"{STATIC_URL}/{ICONS_MODULE}?v={data['version']}")
        data["panel_registered"] = True
    if PANEL_PATH in hass.data.get(frontend.DATA_PANELS, {}):
        return
    version = data["version"]
    frontend.async_register_built_in_panel(
        hass,
        component_name="custom",
        sidebar_title=TITLE,
        sidebar_icon=SIDEBAR_ICON,
        frontend_url_path=PANEL_PATH,
        require_admin=True,
        config={
            "_panel_custom": {
                "name": ELEMENT,
                "module_url": f"{STATIC_URL}/{MODULE}?v={version}",
                "embed_iframe": False,
                "trust_external": False,
            }
        },
    )


@callback
def async_remove_panel(hass: HomeAssistant) -> None:
    if "frontend" not in hass.config.components:
        return
    from homeassistant.components import frontend  # noqa: PLC0415

    if PANEL_PATH in hass.data.get(frontend.DATA_PANELS, {}):
        frontend.async_remove_panel(hass, PANEL_PATH)


def hide_header(options: dict[str, Any]) -> str:
    """Who the panel's top bar is hidden for: off (no one, the default), all, or non_admin."""
    value = options.get(CONF_HIDE_HEADER)
    return value if value in HIDE_HEADER_CHOICES else HIDE_HEADER_OFF


def phone_header(options: dict[str, Any]) -> str:
    """The panel's header on phones: normal (the default) or tall."""
    value = options.get(CONF_PHONE_HEADER)
    return value if value in PHONE_HEADERS else PHONE_HEADERS[0]


def house_style(options: dict[str, Any]) -> str:
    """The house drawn by Devices → House: the juju35 house by default."""
    value = options.get(CONF_HOUSE_STYLE)
    return value if value in HOUSE_STYLES else HOUSE_STYLES[0]


def buttons(options: dict[str, Any]) -> list[str]:
    """The System tab's buttons turned on, in their own order; all of them until a choice is saved."""
    chosen = options.get(CONF_BUTTONS)
    if not isinstance(chosen, list):
        return list(BUTTONS)
    return [b for b in BUTTONS if b in chosen]


def shortcuts(options: dict[str, Any]) -> list[str]:
    """The System tab's shortcuts turned on, in their own order; the default ones until a choice is saved."""
    chosen = options.get(CONF_SHORTCUTS)
    if not isinstance(chosen, list):
        return list(DEFAULT_SHORTCUTS)
    return [s for s in SHORTCUTS if s in chosen]


def tab_order(options: dict[str, Any]) -> list[str]:
    """The tabs in the order chosen, every known tab once (new ones at the end, Status first); Settings last."""
    chosen = options.get(CONF_TABS)
    order = [t for t in chosen if t in TABS] if isinstance(chosen, list) else []
    order = list(dict.fromkeys(order))
    # The Status tab, new in an order saved before it: first, as for a new install
    if order and TAB_STATUS not in order:
        order.insert(0, TAB_STATUS)
    return [*order, *(t for t in TABS if t not in order)]


def _entry(hass: HomeAssistant) -> Any | None:
    return next((e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED), None)


# Home Assistant's own backups (the Backup integration's sensors), by translation key.
BACKUP_KEYS = (
    "last_successful_automatic_backup",
    "last_attempted_automatic_backup",
    "next_scheduled_automatic_backup",
    "backup_manager_state",
)


def _key(hass: HomeAssistant, item: er.RegistryEntry) -> str | None:
    """What the System tab shows an entity as: System Monitor sensor or process, backup sensor, database size."""
    if item.platform == "systemmonitor":
        if item.domain == "binary_sensor":
            return "process" if item.translation_key == "process" else None
        # The last boot has no translation key: a timestamp, an uptime since 2026; its unique id is its key
        last_boot = item.unique_id == "last_boot" or item.original_device_class in ("timestamp", "uptime")
        key = item.translation_key or ("last_boot" if last_boot else None)
        key = "last_boot" if key == "uptime" else key
        return key if key in SYSTEM_KEYS else None
    # The Supervisor's estimate of the wear of the host's disk (SSD / eMMC, Home Assistant 2026.12, off by default)
    if item.platform == "hassio" and item.translation_key == "disk_life_time":
        return "disk_wear"
    if item.platform == "backup" and item.translation_key in BACKUP_KEYS:
        return f"backup_{item.translation_key}"
    # The File Size integration on the recorder's database (home-assistant_v2.db)
    if item.platform == "filesize" and item.translation_key == "size" and item.config_entry_id:
        entry = hass.config_entries.async_get_entry(item.config_entry_id)
        if entry and str(entry.data.get("file_path", "")).endswith(".db"):
            return "database_size"
    # The Database module's own size sensor, whatever the engine (MariaDB / MySQL and PostgreSQL included)
    if item.platform == DOMAIN and item.unique_id.endswith(f"_{MODULE_DATABASE}_size"):
        return "database_size"
    return None


def thresholds(options: dict[str, Any]) -> dict[str, list[int]]:
    """The System tab's thresholds (orange, red) chosen, the defaults for the others."""
    chosen = options.get(CONF_SYSTEM) if isinstance(options.get(CONF_SYSTEM), dict) else {}
    result = {}
    for key, (warn, crit) in DEFAULT_THRESHOLDS.items():
        result[key] = [int(chosen.get(f"{key}_warning", warn)), int(chosen.get(f"{key}_critical", crit))]
    return result


# The Supervisor's update entities of Home Assistant Core and OS, by unique id: their entity ids follow the language of
# the instance (update.home_assistant_core_mise_a_jour in French).
UPDATE_ENTITIES = (
    ("core", "home_assistant_core_version_latest", "update.home_assistant_core_update"),
    ("os", "home_assistant_os_version_latest", "update.home_assistant_operating_system_update"),
)


def _updates(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Home Assistant Core and OS: installed and latest versions, whether an update is available. Without the
    Supervisor (a container or a Python install), Core's version running, without an update to tell."""
    registry = er.async_get(hass)
    updates = []
    for key, unique_id, english in UPDATE_ENTITIES:
        entity_id = registry.async_get_entity_id("update", "hassio", unique_id) or english
        if (state := hass.states.get(entity_id)) is None:
            if key == "core":
                updates.append({"key": key, "entity_id": None, "state": "off", "installed": HA_VERSION, "latest": None})
            continue
        updates.append(
            {
                "key": key,
                "entity_id": entity_id,
                "state": state.state,
                "installed": state.attributes.get("installed_version"),
                "latest": state.attributes.get("latest_version"),
            }
        )
    return updates


# The Supervisor's update entities of Home Assistant itself, by unique id; its other ones are the add-ons'.
HASSIO_KINDS = {
    "home_assistant_core_version_latest": "core",
    "home_assistant_supervisor_version_latest": "supervisor",
    "home_assistant_os_version_latest": "os",
}
# The same, by the slug of their container
CONTAINER_UPDATES = {
    SLUG_CORE: "home_assistant_core_version_latest",
    SLUG_SUPERVISOR: "home_assistant_supervisor_version_latest",
}
# Their order in the Updates tab, then the add-ons, then the devices and services
UPDATE_KIND_ORDER = ("core", "supervisor", "os", "addon", "device")
# UpdateEntityFeature.INSTALL: the integration can install the update (Pi-hole's only report one)
UPDATE_FEATURE_INSTALL = 1
# UpdateEntityFeature.BACKUP: the update can make a backup first
UPDATE_FEATURE_BACKUP = 8
# Repositories of the Marketplace or of HACS: the Updates tab lists them with the Marketplace
REPOSITORY_PLATFORMS = ("marketplace", "hacs")


def _update(entity_id: str, state: Any) -> dict[str, Any]:
    """An update entity with an update, as the Updates tab shows it: versions, release, picture, installing."""
    attrs = state.attributes
    return {
        "entity_id": entity_id,
        "title": attrs.get("title") or state.name,
        "installed": attrs.get("installed_version"),
        "latest": attrs.get("latest_version"),
        "release_url": attrs.get("release_url"),
        "release_summary": attrs.get("release_summary"),
        "picture": attrs.get("entity_picture"),
        "installing": bool(attrs.get("in_progress")),
    }


def _update_kind(entry: er.RegistryEntry) -> str:
    """What an update outside the Marketplace is: core, supervisor, os, addon or device."""
    return HASSIO_KINDS.get(entry.unique_id, "addon") if entry.platform == "hassio" else "device"


def _ignored_updates(hass: HomeAssistant, entities: set[str]) -> list[dict[str, Any]]:
    """The updates ignored for good, for the Updates tab's list: the ones gone from Home Assistant included."""
    registry = er.async_get(hass)
    found = []
    for entity_id in entities:
        entry = registry.async_get(entity_id)
        state = hass.states.get(entity_id)
        attrs = state.attributes if state else {}
        found.append(
            {
                "entity_id": entity_id,
                "title": _title(hass, entity_id),
                "installed": attrs.get("installed_version"),
                "latest": attrs.get("latest_version"),
                "kind": "repository"
                if entry and entry.platform in REPOSITORY_PLATFORMS
                else _update_kind(entry)
                if entry
                else None,
                # Updates by itself: Home Assistant can't skip its versions, only System Hub leaves it out
                "auto_update": bool(attrs.get("auto_update")),
            }
        )
    return sorted(found, key=lambda u: str(u["title"]).lower())


def _system_updates(hass: HomeAssistant) -> dict[str, Any]:
    """Every update entity but the Marketplace's: Home Assistant (Core, Supervisor, OS), the add-ons, the devices and
    services (firmware of a Zigbee device, of an ESPHome node…). Those with an update, and how many are up to date."""
    available = []
    up_to_date = {"system": 0, "addon": 0, "device": 0}
    for entry in er.async_get(hass).entities.values():
        if entry.domain != "update" or entry.platform in REPOSITORY_PLATFORMS or entry.disabled_by:
            continue
        if is_ignored(hass, entry.entity_id):
            continue
        state = hass.states.get(entry.entity_id)
        if state is None or state.state not in ("on", "off"):
            continue
        kind = _update_kind(entry)
        if state.state == "off":
            up_to_date[kind if kind in up_to_date else "system"] += 1
            continue
        features = int(state.attributes.get("supported_features") or 0)
        available.append(
            {
                **_update(entry.entity_id, state),
                "kind": kind,
                "backup": bool(features & UPDATE_FEATURE_BACKUP),
                # Without it, update.install fails: no Install button, left out of Update all
                "installable": bool(features & UPDATE_FEATURE_INSTALL),
                # The integration of the update, whose logo stands in for a picture it doesn't have (device firmware)
                "integration": entry.platform,
            }
        )
    available.sort(key=lambda u: (UPDATE_KIND_ORDER.index(u["kind"]), str(u["title"]).lower()))
    return {"available": available, "up_to_date": up_to_date}


def _system(hass: HomeAssistant, stoppable: set[str] | None = None) -> list[dict[str, Any]]:
    """System Monitor sensors and processes, backups, database size: key, entity id, name, state, unit; a process
    that may be stopped says so."""
    registry = er.async_get(hass)
    sensors = []
    wanted = [
        item
        for item in registry.entities.values()
        if item.platform in ("systemmonitor", "backup", "filesize", "hassio", DOMAIN)
        and not (item.disabled_by or item.hidden_by)
    ]
    for item in sorted(wanted, key=lambda e: e.entity_id):
        key = _key(hass, item)
        if key is None or (state := hass.states.get(item.entity_id)) is None:
            continue
        sensor = {
            "key": key,
            "entity_id": item.entity_id,
            "name": state.name,
            "state": state.state,
            "unit": state.attributes.get("unit_of_measurement"),
        }
        if key == "process" and stoppable and item.entity_id in stoppable:
            sensor["stoppable"] = True
        sensors.append(sensor)
    return sensors


def _containers(monitor: Any) -> dict[str, Any]:
    registry = er.async_get(monitor.hass)
    containers = [c.as_dict() for c in monitor.containers.values()]
    for container in containers:
        # An ignored update is not one here either (the Supervisor still says it is available)
        unique_id = CONTAINER_UPDATES.get(container["slug"], f"{container['slug']}_version_latest")
        entity_id = registry.async_get_entity_id("update", "hassio", unique_id)
        if entity_id and is_ignored(monitor.hass, entity_id):
            container["update_available"] = False
    return {
        "last_update": monitor.last_update.isoformat() if monitor.last_update else None,
        "error": monitor.error,
        "containers": containers,
        "history": {slug: list(points) for slug, points in monitor.history.items()},
    }


def _power_cycles(hass: HomeAssistant, watchdog: Any) -> list[dict[str, Any]]:
    """The power cycles set up: the device and its room, the plug and its state, the delays, the current count."""
    unavailable = {cycle.device_id for cycle, _ in watchdog.async_find_unavailable_devices()}
    devices = dr.async_get(hass)
    areas = ar.async_get(hass)
    cycles = []
    for cycle in watchdog.power_cycles:
        device = devices.async_get(cycle.device_id)
        area = areas.async_get_area(device.area_id) if device and device.area_id else None
        plug = hass.states.get(cycle.switch)
        attempts = watchdog.cycle_attempts.get(cycle.device_id)
        cycles.append(
            {
                "device_id": cycle.device_id,
                "device_name": (device.name_by_user or device.name) if device else None,
                "area": area.name if area else None,
                "switch": cycle.switch,
                "switch_name": plug.name if plug else None,
                "switch_state": plug.state if plug else None,
                "delay": int(cycle.delay.total_seconds() // 60),
                "off_time": int(cycle.off_time.total_seconds()),
                "min_devices": cycle.min_devices,
                "affected": len(watchdog.cycle_outage(cycle)),
                "unavailable": cycle.device_id in unavailable,
                "count": attempts.count if attempts else 0,
                "gave_up": attempts.gave_up if attempts else False,
                "last": attempts.last.isoformat() if attempts and attempts.last else None,
            }
        )
    return cycles


def _watchdog(hass: HomeAssistant, watchdog: Any) -> dict[str, Any]:
    return {
        "running": watchdog.running,
        "paused": watchdog.paused,
        "last_check": watchdog.last_check.isoformat() if watchdog.last_check else None,
        "reloads": watchdog.reloads,
        "max_reloads": watchdog.max_reloads,
        "unavailable": [watchdog.as_dict(u) for u in watchdog.unavailable],
        "history": list(watchdog.history),
        "power_cycles": _power_cycles(hass, watchdog),
        "decisions": list(getattr(watchdog, "decisions", {}).values()),
        # The integrations whose entities are all on devices powered off on purpose: not reloaded
        "unpowered": list(watchdog.unpowered),
    }


def _powered(hass: HomeAssistant, plugs: list[dict[str, Any]]) -> dict[str, Any]:
    """Settings → Plugs: each plug with its status and the devices on it, and how many devices are powered off."""
    devices = dr.async_get(hass)
    areas = ar.async_get(hass)
    rows = []
    off = 0
    for plug in plugs:
        status, since = plug_status(hass, plug)
        state = hass.states.get(plug[CONF_SWITCH])
        entity = er.async_get(hass).async_get(plug[CONF_SWITCH])
        device = devices.async_get(entity.device_id) if entity and entity.device_id else None
        area = areas.async_get_area(device.area_id) if device and device.area_id else None
        expected = status in ("off", "starting") or (status == "unavailable" and plug[CONF_WHEN_UNAVAILABLE])
        on_it = []
        for device_id in plug[CONF_DEVICES]:
            powered = devices.async_get(device_id)
            on_it.append(
                {
                    "id": device_id,
                    "name": (powered.name_by_user or powered.name) if powered else None,
                    "missing": powered is None,
                }
            )
        off += len(on_it) if expected else 0
        rows.append(
            {
                CONF_SWITCH: plug[CONF_SWITCH],
                "name": state.name if state else plug[CONF_SWITCH],
                "area": area.name if area else None,
                "status": status,
                "powered_off": expected,
                "since": since.isoformat() if since else None,
                CONF_WHEN_UNAVAILABLE: plug[CONF_WHEN_UNAVAILABLE],
                CONF_GRACE: plug[CONF_GRACE],
                CONF_DEVICES: on_it,
            }
        )
    return {"plugs": rows, "off": off}


def _marketplace_repositories(hass: HomeAssistant) -> dict[str, Any]:
    """The repositories installed from the Marketplace by id (an update entity's unique id), else none."""
    marketplace = refresher_module._loaded_marketplace(hass)  # noqa: SLF001 - same package, patched in tests
    try:
        return {str(repo.data.id): repo for repo in marketplace.repositories.list_installed}
    except AttributeError:
        return {}


def _marketplace_updates(
    hass: HomeAssistant, installing: list[str], notes: Mapping[str, str] | None = None
) -> list[dict[str, Any]]:
    """The Marketplace's update entities with an update: versions, release, picture, and whether it is installing.

    Each carries its repository's category (integration, plugin, theme…): the Updates tab draws a card's or a theme's
    icon when it has no picture, and an integration's logo from Home Assistant's brands (its domain). One whose last
    install waits for a restart says so: Home Assistant gives no release notes until then (ws_pending_notes does).
    `notes`: the administrators' own, by repository id.
    """
    repositories = _marketplace_repositories(hass)
    updates = []
    for entry in er.async_get(hass).entities.values():
        if entry.platform != "marketplace" or entry.domain != "update" or is_ignored(hass, entry.entity_id):
            continue
        state = hass.states.get(entry.entity_id)
        if state is None or state.state != "on":
            continue
        update = _update(entry.entity_id, state)
        update["installing"] = update["installing"] or entry.entity_id in installing
        repo = repositories.get(str(entry.unique_id))
        data = getattr(repo, "data", None)
        update["category"] = getattr(data, "category", None)
        domain = getattr(data, "domain", None)
        if update["category"] == "integration" and isinstance(domain, str) and domain:
            update["integration"] = domain
        if getattr(repo, "pending_restart", False) is True:
            update["restart_pending"] = True
        if note := (notes or {}).get(str(entry.unique_id)):
            update["note"] = note
        updates.append(update)
    return sorted(updates, key=lambda u: str(u["title"]).lower())


def _restart_pending(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The integrations installed or updated from the Marketplace that wait for a restart to run their new version."""
    registry = er.async_get(hass)
    waiting = []
    for uid, repo in _marketplace_repositories(hass).items():
        # Integrations only: a card or a theme never needs a restart
        if getattr(repo, "pending_restart", False) is not True or getattr(repo.data, "category", None) != "integration":
            continue
        entity_id = registry.async_get_entity_id("update", "marketplace", uid)
        named = entity_id is not None and hass.states.get(entity_id) is not None
        name = _title(hass, entity_id) if named else str(getattr(repo.data, "full_name", uid))
        waiting.append({"entity_id": entity_id, "name": name})
    return sorted(waiting, key=lambda r: r["name"].lower())


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/pending_notes", vol.Required("entity_id"): cv.entity_id}
)
@websocket_api.async_response
async def ws_pending_notes(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The release notes of a Marketplace update whose repository waits for a restart (Home Assistant has none)."""
    entry = er.async_get(hass).async_get(msg["entity_id"])
    state = hass.states.get(msg["entity_id"])
    repo = (
        _marketplace_repositories(hass).get(str(entry.unique_id)) if entry and entry.platform == "marketplace" else None
    )
    if repo is None or state is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Not an update of the Marketplace")
        return
    attrs = state.attributes
    notes = await async_pending_notes(repo, attrs.get("installed_version"), attrs.get("latest_version"))
    connection.send_result(msg["id"], {"release_notes": notes})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/marketplace_note",
        vol.Required("entity_id"): cv.entity_domain("update"),
        vol.Required("text"): vol.All(str, vol.Length(max=MAX_NOTE_LENGTH)),
    }
)
@websocket_api.async_response
async def ws_marketplace_note(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save or clear the note of the repository behind a Marketplace update."""
    entry = _entry(hass)
    if entry is None or (refresher := entry.runtime_data.marketplace) is None:
        connection.send_error(msg["id"], "not_enabled", "The Updates module is not turned on")
        return
    update = er.async_get(hass).async_get(msg["entity_id"])
    if update is None or update.platform != "marketplace":
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Not an update of the Marketplace")
        return
    connection.send_result(msg["id"], {"note": await refresher.notes.async_set(str(update.unique_id), msg["text"])})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/loaded_versions"})
@websocket_api.async_response
async def ws_loaded_versions(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """What the Marketplace installed against what runs: asked when the Updates tab is shown."""
    connection.send_result(msg["id"], {"versions": await async_versions(hass, _marketplace_repositories(hass))})


def _title(hass: HomeAssistant, entity_id: str) -> str:
    """The title of an update entity, else its name, else its id."""
    state = hass.states.get(entity_id)
    return (state.attributes.get("title") or state.name) if state is not None else entity_id


def _marketplace(refresher: Any) -> dict[str, Any]:
    return {
        "list": _marketplace_updates(refresher.hass, list(refresher.installing), refresher.notes.notes),
        "restart_pending": _restart_pending(refresher.hass),
        "state": refresher.state,
        "done": refresher.done,
        "total": refresher.total,
        "updates": refresher.updates,
        "pending": list(refresher.pending or []),
        "failed": list(refresher.failed),
        # The updates whose install failed (after its retries), "name: error": started from here or automatically
        "install_failed": list(refresher.install_failed),
        "not_checked": len(refresher.not_checked),
        "started_at": refresher.started_at.isoformat() if refresher.started_at else None,
        "github_connected": refresher.github_connected,
        "rate_limit_remaining": refresher.rate_limit_remaining,
        "retry_after": refresher.retry_after.isoformat() if refresher.retry_after else None,
        "error": refresher.error,
        "installing": list(refresher.installing),
        "installing_updates": refresher.installing_updates,
        # The run's progress: the updates it started with, the ones done, the one installing, the backup first (#109)
        "install_total": refresher.install_total,
        "install_done": refresher.install_total - len(refresher.installing),
        "install_current": _title(refresher.hass, refresher.installing[0]) if refresher.installing else None,
        "backing_up": refresher.backing_up,
        "last_check": refresher.last_check.isoformat() if refresher.last_check else None,
        "last_success": refresher.last_success.isoformat() if refresher.last_success else None,
        "next_due": refresher.next_due.isoformat() if refresher.next_due else None,
        "scan_interval": refresher.scan_interval,
        "backup_before_install": refresher.backup_before_install,
    }


def _batteries(monitor: Any) -> dict[str, Any]:
    return {
        "threshold": monitor.threshold,
        "hide_ok": monitor.hide_ok,
        "low": len(monitor.low),
        "unavailable": len(monitor.unavailable),
        "batteries": [b.as_dict(reported=True) for b in monitor.batteries],
        "spares": monitor.spares(),
        "last_notification": monitor.last_notification.isoformat() if monitor.last_notification else None,
    }


def _git_sync(coordinator: Any) -> dict[str, Any]:
    from .git_sync.git import redact_credentials, redact_url  # noqa: PLC0415

    data = coordinator.data
    if data is None:
        return {"available": False}
    head = data.head
    return {
        "available": coordinator.last_update_success,
        "status": data.status,
        "branch": data.git.branch,
        "ahead": data.git.ahead,
        "behind": data.git.behind,
        "files": list(data.git.files[:50]),
        "changed": len(data.git.files),
        "remote_url": redact_url(data.remote_url),
        "last_error": redact_credentials(data.last_error) if data.last_error else None,
        "last_commit": {"message": head.message, "sha": head.sha[:7], "timestamp": head.timestamp} if head else None,
        "last_push": data.last_push.isoformat() if data.last_push else None,
        "last_export": data.last_export.isoformat() if data.last_export else None,
        "ai_task": data.ai_task,
    }


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/backup_source"})
@callback
def ws_backup_source(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Only expose backup information to the same administrators as the panel."""
    entry = _entry(hass)
    if entry is None:
        connection.send_result(msg["id"], None)
        return
    data = entry.runtime_data
    latest = data.latest_backup
    selected = selected_backup(hass, data.backup_options, latest.last if latest else None)
    if selected is None and latest is not None:
        # No source chosen: Home Assistant's sensors, with the newest complete backup they leave out
        selected = {"latest": latest.state(), "next": addon_next(hass)}
    connection.send_result(msg["id"], selected)


@websocket_api.websocket_command({vol.Required("type"): "system_hub/stoppable_processes"})
@callback
def ws_stoppable_processes(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The processes that may be stopped (System settings), for the System Monitor cards of every user."""
    entry = _entry(hass)
    connection.send_result(msg["id"], sorted(stoppable_processes(dict(entry.options))) if entry else [])


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/state"})
@callback
def ws_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Everything the panel shows: the modules turned on, the tab order and each module's state."""
    entry = _entry(hass)
    if entry is None:
        connection.send_result(msg["id"], {"loaded": False})
        return
    from . import enabled_modules  # noqa: PLC0415 - avoids a circular import

    data = entry.runtime_data
    result: dict[str, Any] = {
        "loaded": True,
        # The version running on the server: a panel of another version (loaded before an update) offers a reload
        "version": VERSION,
        "entry_id": entry.entry_id,
        "modules": enabled_modules(entry),
        "tabs": tab_order(dict(entry.options)),
        "hide_header": hide_header(dict(entry.options)),
        "phone_header": phone_header(dict(entry.options)),
        "house_style": house_style(dict(entry.options)),
        **drawn_rooms(entry.options),
        "shortcuts": shortcuts(dict(entry.options)),
        "buttons": buttons(dict(entry.options)),
        "git_sync_configured": data.git_sync is not None,
        "system": _system(hass, stoppable_processes(dict(entry.options))),
        "updates": _updates(hass),
        "thresholds": thresholds(dict(entry.options)),
        "maintenance": maintenance.state() if (maintenance := maintenance_module.get(hass)) else {"active": False},
        # The disk that fills first at the last read (the System tab reads the rest itself: system_hub/forecast)
        "forecast": data.forecast.worst() if data.forecast else None,
        # The Supervisor's resolution center and the host's vitals (None without the Supervisor)
        "host": host_module.async_state(hass),
        # What Home Assistant could not load or set up: automations, scripts, integrations
        "configuration": config_health.async_state(hass, data.watchdog),
        # Devices → House: read on demand (system_hub/house); always there
        "house": True,
        # Reliability → Outages: read on demand (system_hub/outages); always there
        "outages": True,
    }
    # Settings → Plugs: the devices powered by a plug, and those powered off now
    plugs = powered_settings(entry.options)
    result["powered"] = _powered(hass, plugs)
    if data.startup is not None:
        result["startup"] = data.startup.state()
    if data.containers is not None:
        result["containers"] = _containers(data.containers)
    if data.watchdog is not None:
        result["watchdog"] = _watchdog(hass, data.watchdog)
    if data.marketplace is not None:
        result["marketplace"] = _marketplace(data.marketplace)
        result["system_updates"] = _system_updates(hass)
        result["ignored_updates"] = _ignored_updates(hass, data.marketplace.ignored.entities)
    if data.batteries is not None:
        result["batteries"] = _batteries(data.batteries)
    if data.git_sync is not None:
        result["git_sync"] = _git_sync(data.git_sync)
        # Every repository, the first one first: the tab shows one at a time, with a chip per repository.
        result["git_sync_repos"] = [
            {"id": c.repo_id, "title": c.title, "path": c.repo.path, **_git_sync(c)} for c in data.git_syncs
        ]
    if MODULE_BACKUPS in result["modules"]:
        # The tab reads the backups itself (backup/info); the state carries the setting for the Status tab
        backups = entry.options.get(MODULE_BACKUPS)
        max_age = backups.get(CONF_BACKUP_MAX_AGE) if isinstance(backups, dict) else None
        result["backups"] = {"max_age": int(max_age or DEFAULT_BACKUP_MAX_AGE)}
        latest = data.latest_backup
        result["backups"]["latest"] = latest.state() if latest else None
        result["backups"]["next"] = addon_next(hass)
        # The database outside Home Assistant's file: its add-on's slug, "" for another server
        result["backups"]["database_addon"] = database_addon(hass)
        if selected := selected_backup(
            hass, backups if isinstance(backups, dict) else None, latest.last if latest else None
        ):
            result["backups"]["selected"] = selected
    if MODULE_DATABASE in result["modules"]:
        # The tab asks for the database itself (system_hub/database); the state carries the setting
        result["database"] = database_settings(entry.options.get(MODULE_DATABASE))
        # The state storms of the last minutes (None with the detection off)
        storms = getattr(data, "storms", None)
        result["database"]["storms"] = storms.state() if storms is not None and storms.enabled else None
    if MODULE_SECURITY in result["modules"]:
        # The tab asks for the rest itself (system_hub/security)
        result["security"] = security_settings(entry.options.get(MODULE_SECURITY))
    if MODULE_LOGS in result["modules"]:
        # The panel reads the log itself (system_log/list); the state carries the settings
        result["logs"] = logs_settings(entry.options.get(MODULE_LOGS))
    if MODULE_SILENT in result["modules"]:
        off = powered_off(hass, plugs)
        result["silent"] = silent_state(hass, entry.options.get(MODULE_SILENT), off)
        # Expected updates: the entities that must report every few minutes, late or not
        result["silent"]["expected"] = expected_state(
            hass, expected_settings(entry.options), off, maintenance.is_on if maintenance else False
        )
    if MODULE_AUTOMATIONS in result["modules"]:
        options = entry.options.get(MODULE_AUTOMATIONS)
        result["automations"] = automations.state(
            hass, options if isinstance(options, dict) else None, getattr(data, "automations", None)
        )
    if data.orphans is not None:
        result["orphans"] = orphans_panel.summary(data.orphans)
        # The broken references at the last read (None before the tab first asks: system_hub/references)
        result["orphans"]["broken"] = references_count(hass, data.ignored_references())
        # The leftovers at the last read (None before the tab first asks: system_hub/leftovers)
        result["orphans"]["leftovers"] = leftovers_count(hass, data.ignored_leftovers())
    if (purger := getattr(data, "purge", None)) is not None:
        # The tab asks for the folders itself (system_hub/purge); the state carries the settings and the last purge
        result["purge"] = purger.state()
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/update_settings",
        vol.Optional("modules"): [vol.In(MODULES)],
        vol.Optional("tabs"): [vol.In(TABS)],
        vol.Optional("hide_header"): vol.In(HIDE_HEADER_CHOICES),
        vol.Optional("phone_header"): vol.In(PHONE_HEADERS),
        vol.Optional("house_style"): vol.In(HOUSE_STYLES),
        vol.Optional("house_rooms"): {str: vol.In(HOUSE_ROOM_KINDS)},
        vol.Optional("house_cars"): {str: {vol.Required("model"): str, vol.Optional("paint"): str}},
        vol.Optional("house_basement"): {str: vol.Any(bool, HOUSE_OUTSIDE)},
        vol.Optional("house_order"): [str],
        vol.Optional("house_hidden"): [str],
        vol.Optional("shortcuts"): [vol.In(SHORTCUTS)],
        vol.Optional("buttons"): [vol.In(BUTTONS)],
    }
)
@websocket_api.async_response
async def ws_update_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Turn modules on or off, order the tabs, hide the top bar, pick the shortcuts and buttons; the entry reloads."""
    entry = _entry(hass) or next(iter(hass.config_entries.async_entries(DOMAIN)), None)
    if entry is None:
        connection.send_error(msg["id"], "not_found", "System Hub is not set up")
        return
    options = dict(entry.options)
    if len(picked_cars(msg.get("house_cars", {}))) != len(msg.get("house_cars", {})):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Not a car of the catalogue, or not a paint")
        return
    if "modules" in msg:
        modules = [m for m in MODULES if m in msg["modules"]]
        git = options.get(MODULE_GIT_SYNC)
        if MODULE_GIT_SYNC in modules and not (isinstance(git, dict) and git.get("repo_path")):
            # The repository must be checked first: only the options flow does that.
            connection.send_error(msg["id"], "git_sync_needs_repository", "Set up the repository in Configure")
            return
        options[CONF_MODULES] = modules
    if "tabs" in msg:
        options[CONF_TABS] = tab_order({CONF_TABS: msg["tabs"]})
    if "hide_header" in msg:
        options[CONF_HIDE_HEADER] = msg["hide_header"]
    if "phone_header" in msg:
        options[CONF_PHONE_HEADER] = msg["phone_header"]
    if "house_style" in msg:
        options[CONF_HOUSE_STYLE] = msg["house_style"]
    # What is said of each room of the house: the areas deleted since go
    areas = ar.async_get(hass)
    for key in (CONF_HOUSE_ROOMS, CONF_HOUSE_CARS, CONF_HOUSE_BASEMENT):
        if key in msg:
            options[key] = {area: said for area, said in msg[key].items() if areas.async_get_area(area) is not None}
    for key in (CONF_HOUSE_ORDER, CONF_HOUSE_HIDDEN):
        if key in msg:
            options[key] = [area for area in msg[key] if areas.async_get_area(area) is not None]
    if "shortcuts" in msg:
        options[CONF_SHORTCUTS] = [s for s in SHORTCUTS if s in msg["shortcuts"]]
    if "buttons" in msg:
        options[CONF_BUTTONS] = [b for b in BUTTONS if b in msg["buttons"]]
    hass.config_entries.async_update_entry(entry, options=options)
    connection.send_result(
        msg["id"],
        {
            "modules": options.get(CONF_MODULES),
            "tabs": tab_order(options),
            "hide_header": hide_header(options),
            "phone_header": phone_header(options),
            "house_style": house_style(options),
            **drawn_rooms(options),
            "shortcuts": shortcuts(options),
            "buttons": buttons(options),
        },
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/powered_save",
        vol.Required("plugs"): [
            {
                vol.Required(CONF_SWITCH): str,
                vol.Required(CONF_DEVICES): [str],
                vol.Optional(CONF_WHEN_UNAVAILABLE, default=True): bool,
                vol.Optional(CONF_GRACE, default=5): vol.All(int, vol.Range(min=0, max=MAX_GRACE)),
            }
        ],
    }
)
@callback
def ws_powered_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Settings → Plugs: the plugs and the devices on each, saved; System Hub reloads with them."""
    entry = _entry(hass) or next(iter(hass.config_entries.async_entries(DOMAIN)), None)
    if entry is None:
        connection.send_error(msg["id"], "not_found", "System Hub is not set up")
        return
    entities = er.async_get(hass)
    seen: set[str] = set()
    plugs = []
    for item in msg["plugs"]:
        switch = item[CONF_SWITCH]
        if not switch.startswith(tuple(f"{d}." for d in PLUG_DOMAINS)) or (
            hass.states.get(switch) is None and entities.async_get(switch) is None
        ):
            connection.send_error(msg["id"], "invalid_plug", f"Not a plug: {switch}")
            return
        devices = list(dict.fromkeys(item[CONF_DEVICES]))
        if not devices:
            connection.send_error(msg["id"], "no_devices", f"No device on {switch}")
            return
        if twice := seen.intersection(devices):
            connection.send_error(msg["id"], "device_twice", f"On two plugs: {', '.join(sorted(twice))}")
            return
        # Its own device stays available while the plug is off: never a device it powers
        if (plug := entities.async_get(switch)) is not None and plug.device_id in devices:
            connection.send_error(msg["id"], "plug_on_device", f"{switch} cannot power its own device")
            return
        seen.update(devices)
        plugs.append(
            {
                CONF_SWITCH: switch,
                CONF_DEVICES: devices,
                CONF_WHEN_UNAVAILABLE: item[CONF_WHEN_UNAVAILABLE],
                CONF_GRACE: item[CONF_GRACE],
            }
        )
    hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_POWERED: plugs})
    connection.send_result(msg["id"], _powered(hass, powered_settings({CONF_POWERED: plugs})))


def _checked(entry: ConfigEntry) -> list[str]:
    checked = entry.options.get(CONF_CHECKED)
    return [str(c) for c in checked] if isinstance(checked, list) else []


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/extension_health"})
@websocket_api.async_response
async def ws_extension_health(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Updates → Extension health: the repositories and add-ons archived, removed, stale or that no longer fit."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    settings = entry.options.get(MODULE_MARKETPLACE)
    result = await async_extension_health(hass, settings if isinstance(settings, dict) else {}, _checked(entry))
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/extension_check",
        vol.Required("name"): str,
        vol.Required("findings"): [str],
        vol.Optional("checked", default=True): bool,
    }
)
@callback
def ws_extension_check(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """An extension marked as checked (hidden until its findings change), or no longer; saved without a reload."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    key = checked_key(msg["name"], msg["findings"])
    # One key per extension: a newer set of findings replaces the older one
    kept = [c for c in _checked(entry) if c.split("|", 1)[0] != msg["name"]]
    checked = sorted([*kept, key] if msg["checked"] else kept)
    options = {**entry.options, CONF_CHECKED: checked}
    hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
    hass.config_entries.async_update_entry(entry, options=options)
    connection.send_result(msg["id"], {"checked": checked})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/expected_save",
        vol.Required("items"): vol.All(
            [
                {
                    vol.Required(CONF_ENTITY_ID): str,
                    vol.Required(CONF_MINUTES): vol.All(int, vol.Range(min=MIN_MINUTES, max=MAX_MINUTES)),
                }
            ],
            vol.Length(max=MAX_EXPECTED),
        ),
    }
)
@callback
def ws_expected_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Silent devices → Expected updates: the entities and their minutes, saved without a reload."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    entities = er.async_get(hass)
    for item in msg["items"]:
        entity_id = item[CONF_ENTITY_ID]
        if hass.states.get(entity_id) is None and entities.async_get(entity_id) is None:
            connection.send_error(msg["id"], "unknown_entity", f"Unknown entity: {entity_id}")
            return
    items = expected_settings({CONF_EXPECTED: msg["items"]})
    options = {**entry.options, CONF_EXPECTED: items}
    hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
    hass.config_entries.async_update_entry(entry, options=options)
    maintenance = maintenance_module.get(hass)
    connection.send_result(
        msg["id"],
        expected_state(
            hass, items, powered_off(hass, powered_settings(entry.options)), maintenance.is_on if maintenance else False
        ),
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/updates_ignore",
        vol.Required("entity_id"): cv.entity_domain("update"),
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_updates_ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """An update ignored for good (each new version skipped in Home Assistant), or offered again; without a reload."""
    entry = _entry(hass)
    if entry is None or (refresher := entry.runtime_data.marketplace) is None:
        connection.send_error(msg["id"], "not_enabled", "The Updates module is not turned on")
        return
    ignored = refresher.ignored.async_ignore(msg["entity_id"], msg["ignore"])
    # An entity already off (or that can't be skipped) doesn't change: counted again here
    refresher.async_count_updates()
    connection.send_result(msg["id"], {"ignored": ignored})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/silent_ignore",
        vol.Required("device_id"): str,
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_silent_ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A device left out of the Silent devices module (or back in), saved in its settings without a reload."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    current = silent_settings(entry.options.get(MODULE_SILENT))
    ignored = _ignore(hass, entry, MODULE_SILENT, current, CONF_IGNORED_DEVICES, msg["device_id"], msg["ignore"])
    connection.send_result(msg["id"], {"ignored": ignored})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/silent_bluetooth"})
@callback
def ws_silent_bluetooth(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The Bluetooth network of the Silent devices tab: the scanners and who hears each Bluetooth device."""
    connection.send_result(msg["id"], bluetooth_state(hass))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/logs_ignore",
        vol.Required("key"): str,
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_logs_ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A message left out of the Logs module (a logger and the start of the message), or back in, without a reload."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    current = logs_settings(entry.options.get(MODULE_LOGS))
    ignored = _ignore(hass, entry, MODULE_LOGS, current, CONF_IGNORED_MESSAGES, msg["key"], msg["ignore"])
    connection.send_result(msg["id"], {"ignored": ignored})


def _database_entry(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any | None:
    """System Hub's entry when its Database module is on; else the error is sent and None returned."""
    entry = _entry(hass)
    if entry is None or MODULE_DATABASE not in _enabled(entry):
        connection.send_error(msg["id"], "not_enabled", "The Database module is not turned on")
        return None
    return entry


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/database", vol.Optional("force", default=False): bool}
)
@websocket_api.async_response
async def ws_database(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The recorder's database: size, retention, the states of the day and the entities that wrote the most."""
    entry = _database_entry(hass, connection, msg)
    if entry is None:
        return
    try:
        result = await database_state(hass, hass.data.setdefault(DOMAIN, {}), msg["force"])
        # The size sensor, whose statistics give the growth
        result["entity_id"] = er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, entity_unique_id(entry.entry_id, MODULE_DATABASE, "size")
        )
    except Exception as err:  # noqa: BLE001 - shown in the tab
        connection.send_error(msg["id"], "failed", str(err))
        return
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/database_advice"})
@websocket_api.async_response
async def ws_database_advice(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The recorder configuration advised: the integrations to leave out, in wildcards where they are safe."""
    if _database_entry(hass, connection, msg) is None:
        return
    try:
        connection.send_result(msg["id"], await database_advice(hass, hass.data.setdefault(DOMAIN, {})))
    except Exception as err:  # noqa: BLE001 - shown in the tab
        connection.send_error(msg["id"], "failed", str(err))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/host", vol.Optional("recheck", default=False): bool}
)
@websocket_api.async_response
async def ws_host(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The Supervisor's resolution center and the host's vitals, read now; with recheck (Host health tab, Check
    again), the Supervisor runs its checks again first."""
    if not host_module.available(hass):
        connection.send_error(msg["id"], "not_supported", "No Supervisor")
        return
    await host_module.async_refresh(hass, recheck=msg["recheck"])
    connection.send_result(msg["id"], host_module.async_state(hass))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/host_fix",
        vol.Required("action"): vol.In(["apply", "dismiss"]),
        vol.Required("uuid"): vol.Match(r"^[0-9a-fA-F-]{32,36}$"),
    }
)
@websocket_api.async_response
async def ws_host_fix(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Apply a fix the Supervisor suggests, or dismiss one of its issues."""
    if not host_module.available(hass):
        connection.send_error(msg["id"], "not_supported", "No Supervisor")
        return
    try:
        if msg["action"] == "apply":
            await host_module.async_apply(hass, msg["uuid"])
        else:
            await host_module.async_dismiss(hass, msg["uuid"])
    except Exception as err:  # noqa: BLE001 - shown in the tab
        connection.send_error(msg["id"], "failed", str(err))
        return
    connection.send_result(msg["id"], host_module.async_state(hass))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/statistics"})
@websocket_api.async_response
async def ws_statistics(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The recorder's statistics kept for nothing: entity gone, or no longer measured."""
    if _database_entry(hass, connection, msg) is None:
        return
    try:
        connection.send_result(msg["id"], await async_orphaned_statistics(hass))
    except Exception as err:  # noqa: BLE001 - shown in the tab
        connection.send_error(msg["id"], "failed", str(err))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/statistics_all"})
@websocket_api.async_response
async def ws_statistics_all(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every recorder statistic with its rows and its space, the heaviest first (Database → Statistics)."""
    if _database_entry(hass, connection, msg) is None:
        return
    try:
        connection.send_result(msg["id"], await async_all_statistics(hass))
    except Exception as err:  # noqa: BLE001 - shown in the tab
        connection.send_error(msg["id"], "failed", str(err))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/statistics_clear",
        vol.Required("statistic_ids"): vol.All([str], vol.Length(min=1, max=1000)),
    }
)
@websocket_api.async_response
async def ws_statistics_clear(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Remove orphaned statistics (each checked again first); the panel asks before."""
    if _database_entry(hass, connection, msg) is None:
        return
    connection.send_result(msg["id"], {"removed": await async_clear_statistics(hass, msg["statistic_ids"])})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/purge"})
@websocket_api.async_response
async def ws_purge(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The folders of the Purge module: their files, those a purge would delete now, and the last purge."""
    entry = _entry(hass)
    purger = getattr(entry.runtime_data, "purge", None) if entry is not None else None
    if purger is None:
        connection.send_error(msg["id"], "not_enabled", "The Purge module is not turned on")
        return
    try:
        directories = await purger.async_scan()
    except Exception as err:  # noqa: BLE001 - shown in the tab
        connection.send_error(msg["id"], "failed", str(err))
        return
    connection.send_result(msg["id"], {**purger.state(), "folders": directories})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/purge_browse", vol.Optional("path", default=""): str}
)
@websocket_api.async_response
async def ws_purge_browse(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The sub-folders of a folder of the configuration folder (never above it), for the folder picker."""
    entry = _entry(hass)
    purger = getattr(entry.runtime_data, "purge", None) if entry is not None else None
    if purger is None:
        connection.send_error(msg["id"], "not_enabled", "The Purge module is not turned on")
        return
    try:
        result = await purger.async_browse(msg["path"])
    except ValueError as err:
        connection.send_error(msg["id"], str(err), "This folder can't be opened")
        return
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/purge_set_folders", vol.Required("directories"): [str]}
)
@websocket_api.async_response
async def ws_purge_set_folders(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The folders of the Purge module chosen in the folder picker, saved without a reload."""
    entry = _entry(hass)
    purger = getattr(entry.runtime_data, "purge", None) if entry is not None else None
    if entry is None or purger is None:
        connection.send_error(msg["id"], "not_enabled", "The Purge module is not turned on")
        return
    current = purge_settings(entry.options.get(MODULE_PURGE))
    chosen = purge_flow.settings_options({**current, CONF_DIRECTORIES: msg["directories"]})
    if refused := await purge_flow.async_refused(hass, chosen):
        connection.send_error(msg["id"], "purge_refused", ", ".join(refused))
        return
    options = {**entry.options, MODULE_PURGE: chosen}
    hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
    hass.config_entries.async_update_entry(entry, options=options)
    purger.directories = chosen[CONF_DIRECTORIES]
    connection.send_result(msg["id"], purger.state())


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/access_review"})
@websocket_api.async_response
async def ws_access_review(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The access review (Security → Accounts), the riskiest first, with the effect of each revocation."""
    from .security import access  # noqa: PLC0415

    entry = _entry(hass)
    if entry is None or MODULE_SECURITY not in _enabled(entry):
        connection.send_error(msg["id"], "not_enabled", "The Security module is not turned on")
        return
    connection.send_result(msg["id"], await access.async_review(hass))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/access_known", vol.Required("user_id"): str, vol.Required("ip"): str}
)
@websocket_api.async_response
async def ws_access_known(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """An address kept as known for an account (It's me), then the review again."""
    from .security import access  # noqa: PLC0415

    entry = _entry(hass)
    if entry is None or MODULE_SECURITY not in _enabled(entry):
        connection.send_error(msg["id"], "not_enabled", "The Security module is not turned on")
        return
    await access.async_known(hass, msg["user_id"], msg["ip"])
    connection.send_result(msg["id"], await access.async_review(hass))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "system_hub/security", vol.Optional("force", default=False): bool}
)
@websocket_api.async_response
async def ws_security(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Refused logins, bans, exposure, accounts, long-lived tokens, add-ons and credentials in clear."""
    entry = _entry(hass)
    if entry is None or MODULE_SECURITY not in _enabled(entry):
        connection.send_error(msg["id"], "not_enabled", "The Security module is not turned on")
        return
    watcher = getattr(entry.runtime_data, "security", None)
    result = await security_state(
        hass, hass.data.setdefault(DOMAIN, {}), watcher, entry.options.get(MODULE_SECURITY), msg["force"]
    )
    # The session this panel is opened with, marked (never signed out by "every other session")
    if result.get("users"):
        mine = connection.refresh_token_id
        result = {
            **result,
            "users": [
                {**u, "session_list": [{**s, "current": s["id"] == mine} for s in u.get("session_list") or []]}
                for u in result["users"]
            ],
        }
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/security_revoke", vol.Required("token_id"): str})
@callback
def ws_security_revoke(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Revoke a long-lived access token or sign a session out, of any account (an administrator only); never the
    session this panel is opened with, nor a system account's."""
    from homeassistant.auth.models import TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN, TOKEN_TYPE_NORMAL  # noqa: PLC0415

    token = hass.auth.async_get_refresh_token(msg["token_id"])
    if (
        token is None
        or token.token_type not in (TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN, TOKEN_TYPE_NORMAL)
        or token.user.system_generated
        or token.id == connection.refresh_token_id
    ):
        connection.send_error(msg["id"], "not_found", "No such token or session")
        return
    hass.auth.async_remove_refresh_token(token)
    connection.send_result(msg["id"], {"revoked": msg["token_id"]})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/security_signout", vol.Required("user_id"): str})
@websocket_api.async_response
async def ws_security_signout(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Sign every session of an account out (apps and browsers; long-lived tokens kept), but the one this panel is
    opened with."""
    from homeassistant.auth.models import TOKEN_TYPE_NORMAL  # noqa: PLC0415

    user = await hass.auth.async_get_user(msg["user_id"])
    if user is None or user.system_generated:
        connection.send_error(msg["id"], "not_found", "No such account")
        return
    revoked = []
    for token in list(user.refresh_tokens.values()):
        if token.token_type == TOKEN_TYPE_NORMAL and token.id != connection.refresh_token_id:
            hass.auth.async_remove_refresh_token(token)
            revoked.append(token.id)
    connection.send_result(msg["id"], {"revoked": revoked})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/security_ack",
        vol.Required("ip"): str,
        vol.Optional("ack", default=True): bool,
    }
)
@callback
def ws_security_ack(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """An address acknowledged (or no more): its refusals and ban until now stop counting, without ignoring it."""
    entry = _entry(hass)
    watcher = getattr(entry.runtime_data, "security", None) if entry is not None else None
    if watcher is None:
        connection.send_error(msg["id"], "not_enabled", "The Security module is not turned on")
        return
    watcher.acknowledge(msg["ip"], msg["ack"])
    connection.send_result(msg["id"], {"ip": msg["ip"], "acked": msg["ack"]})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/security_ignore",
        vol.Required("ip"): str,
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_security_ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """An address whose refused logins are left out (and not notified), or back in, without a reload."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return
    current = security_settings(entry.options.get(MODULE_SECURITY))
    ignored = _ignore(hass, entry, MODULE_SECURITY, current, CONF_IGNORED_IPS, msg["ip"], msg["ignore"])
    if (watcher := getattr(entry.runtime_data, "security", None)) is not None:
        watcher.options[CONF_IGNORED_IPS] = ignored
    connection.send_result(msg["id"], {"ignored": ignored})


def _security_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any], key: str, item: str, on: bool
) -> list[str] | None:
    """A Security list setting with `item` added or removed, saved without a reload; None (error sent) if not loaded."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "System Hub is not loaded")
        return None
    current = security_settings(entry.options.get(MODULE_SECURITY))
    return _ignore(hass, entry, MODULE_SECURITY, current, key, item, on)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/security_ignore_clear",
        vol.Required("item"): str,
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_security_ignore_clear(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A credential in clear ignored ("file:key": a value the scan can't tell is not one), or back, without a reload."""
    if (ignored := _security_list(hass, connection, msg, CONF_IGNORED_CLEAR, msg["item"], msg["ignore"])) is not None:
        connection.send_result(msg["id"], {"ignored": ignored})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/security_ignore_mfa",
        vol.Required("user_id"): str,
        vol.Optional("ignore", default=True): bool,
    }
)
@callback
def ws_security_ignore_mfa(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """An administrator left out of the 2FA check (one that can't have it), or back in, without a reload."""
    if (ignored := _security_list(hass, connection, msg, CONF_IGNORED_MFA, msg["user_id"], msg["ignore"])) is not None:
        connection.send_result(msg["id"], {"ignored": ignored})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/security_allow_addon",
        vol.Required("slug"): str,
        vol.Optional("allow", default=True): bool,
    }
)
@callback
def ws_security_allow_addon(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """An add-on allowed to run with its protection mode off (no longer a problem), or no longer, without a reload."""
    if (allowed := _security_list(hass, connection, msg, CONF_ALLOWED_ADDONS, msg["slug"], msg["allow"])) is not None:
        connection.send_result(msg["id"], {"allowed": allowed})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/security_outbound",
        vol.Required("action"): vol.In(["known", "unknown", "ignore", "unignore"]),
        vol.Optional("host"): str,
        vol.Optional("domain"): str,
    }
)
@websocket_api.async_response
async def ws_security_outbound(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """An outbound host marked as known (or new again) for one integration, every one, or all; or ignored."""
    entry = _entry(hass)
    watcher = getattr(entry.runtime_data, "security", None) if entry is not None else None
    monitor = getattr(watcher, "outbound", None)
    if monitor is None:
        connection.send_error(msg["id"], "not_enabled", "Outbound connections are not tracked")
        return
    if msg["action"] in ("ignore", "unignore") and not msg.get("host"):
        connection.send_error(msg["id"], "invalid_format", "A host is needed")
        return
    await monitor.async_mark(msg["action"], msg.get("host"), msg.get("domain"))
    connection.send_result(msg["id"], {"done": True})


def _enabled(entry: ConfigEntry) -> list[str]:
    from . import enabled_modules  # noqa: PLC0415 - avoids a circular import

    return enabled_modules(entry)


def _ignore(
    hass: HomeAssistant, entry: ConfigEntry, module: str, current: dict[str, Any], key: str, value: str, ignore: bool
) -> list[str]:
    """A value added to (or taken from) a module's list in its settings, saved without a reload: read again on the
    next state."""
    values = set(current[key])
    values = values | {value} if ignore else values - {value}
    options = {**entry.options, module: {**current, key: sorted(values)}}
    hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
    hass.config_entries.async_update_entry(entry, options=options)
    return sorted(values)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/options_flow"})
@websocket_api.async_response
async def ws_options_flow(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Start the options flow for the panel's Settings tab: its menu; the steps go through the flow API.

    Started with the panel's own source: from the integration's page (Configure), the flow only links to the panel.
    """
    entry = _entry(hass) or next(iter(hass.config_entries.async_entries(DOMAIN)), None)
    if entry is None:
        connection.send_error(msg["id"], "not_found", "System Hub is not set up")
        return
    result = await hass.config_entries.options.async_init(
        entry.entry_id, context={"source": SOURCE_PANEL, "show_advanced_options": True}
    )
    connection.send_result(
        msg["id"],
        {"flow_id": result["flow_id"], "type": result["type"], "menu_options": list(result.get("menu_options") or [])},
    )

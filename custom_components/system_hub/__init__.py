"""System Hub: system health, Home Assistant containers, Marketplace updates and integration watchdog in one place.

Each feature is a module the options turn on or off. A module turned off is not set up: no checks, no entities
(those it had are removed from the registry), its actions refuse to run.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, EVENT_HOMEASSISTANT_STARTED, EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import (
    CoreState,
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.typing import ConfigType

from . import dependencies
from . import health_events as health_events_module
from . import maintenance as maintenance_module
from . import quiet_hours as quiet_hours_module
from . import report as report_module
from .admin import admin_only
from .administration import async_setup_administration
from .automations.settings import Settings as AutomationSettings
from .automations.takeover import async_take_over as async_take_over_automations
from .automations.tracker import AutomationTracker
from .automations.tracker import async_clear_issues as async_clear_automation_issues
from .backup_source import LatestBackup
from .batteries import async_disable_batteries, async_remove_batteries, async_setup_batteries
from .batteries.const import ATTR_BATTERY_TYPE, ATTR_COUNT, ATTR_PATH, SERVICE_EXPORT, SERVICE_NOTIFY, SERVICE_SET_STOCK
from .batteries.export import async_export
from .batteries.monitor import BatteryMonitor
from .cards import async_register_cards, async_remove_cards
from .cards_migration import async_migrate_dashboards
from .config_file import FILE_POLL, ConfigFile
from .const import (
    CONF_MODULES,
    DOMAIN,
    MODULE_AUTOMATIONS,
    MODULE_BACKUPS,
    MODULE_BATTERIES,
    MODULE_CONTAINERS,
    MODULE_DATABASE,
    MODULE_GIT_SYNC,
    MODULE_MARKETPLACE,
    MODULE_ORPHANS,
    MODULE_PURGE,
    MODULE_SECURITY,
    MODULE_SILENT,
    MODULE_STARTUP,
    MODULE_WATCHDOG,
    MODULES,
)
from .containers import async_setup_containers
from .containers.const import SERVICE_REFRESH
from .containers.monitor import ContainerMonitor
from .database import settings as database_settings
from .database.monitor import DatabaseMonitor
from .database.reading import async_stop_reads
from .database.storms import CONF_STORM_RATE, StormWatcher
from .forecast import DiskForecast
from .forecast import async_remove as async_remove_forecast
from .git_sync import async_remove_git_sync, async_setup_git_sync, configured, further_repositories
from .git_sync.const import CONF_REPO_ID
from .git_sync.coordinator import GitSyncCoordinator
from .git_sync.entities import device_key as git_sync_device_key
from .git_sync.services import async_setup_git_sync_services
from .house_docs import async_setup_house_docs, async_unload_house_docs
from .logs.debug import async_stop_all as async_stop_debug_sessions
from .marketplace import async_options_changed, async_remove_marketplace, async_setup_marketplace
from .marketplace.const import SERVICE_CHECK_REPOSITORY, SERVICE_CHECK_UPDATES, SERVICE_INSTALL_UPDATES
from .marketplace.refresher import MarketplaceNotAvailableError, MarketplaceRefresher
from .orphans import async_setup_orphans
from .orphans.const import CONF_IGNORED_LEFTOVERS, CONF_IGNORED_REFERENCES
from .orphans.scanner import OrphanScanner
from .orphans.services import NO_RELOAD_KEY, async_setup_orphans_services
from .panel import TABS, async_register_panel, async_remove_panel
from .powered import powered_off, powered_settings
from .purge import ATTR_DRY_RUN, CONF_DIRECTORIES, SERVICE_PURGE
from .purge import settings as purge_settings
from .purge.purger import FilePurger
from .security import SecurityWatcher
from .startup import StartupTracker
from .startup import async_remove as async_remove_startup
from .unavailable import async_remove_store as async_remove_unavailable
from .watchdog import async_disable_watchdog, async_remove_watchdog, async_setup_watchdog, async_wait_idle
from .watchdog.const import ATTR_ENTRY_ID, SERVICE_CHECK, SERVICE_RESET
from .watchdog.core import IntegrationWatchdog

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BUTTON, Platform.SENSOR, Platform.SWITCH]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

ATTR_WAIT = "wait"
ATTR_DURATION = "duration"
ATTR_REASON = "reason"
SERVICE_MAINTENANCE_START = "maintenance_start"
SERVICE_MAINTENANCE_STOP = "maintenance_stop"
SERVICE_REPORT_SEND = "report_send"
SERVICE_AUTOMATIONS_CLEAR = "automations_clear"
SERVICE_AUTOMATIONS_REBUILD = "automations_rebuild"
SERVICE_DECLARE_DEPENDENCIES = "declare_dependencies"
ATTR_BACKUP = "backup"
ATTR_CONSUMER = "consumer"
ATTR_DEPENDENCIES = "dependencies"
ATTR_MODE = "mode"
DECLARE_DEPENDENCIES_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
        vol.Optional(ATTR_CONSUMER): cv.string,
        vol.Optional(ATTR_DEPENDENCIES, default=[]): vol.All(
            cv.ensure_list,
            [
                vol.Any(
                    cv.string,
                    vol.Schema(
                        {
                            vol.Required(ATTR_ENTITY_ID): cv.string,
                            vol.Optional(ATTR_CONSUMER): cv.string,
                            vol.Optional(ATTR_MODE): vol.In(sorted(dependencies.DECLARED_MODES)),
                        }
                    ),
                )
            ],
        ),
    }
)
CHECK_UPDATES_SCHEMA = vol.Schema({vol.Optional(ATTR_WAIT, default=False): cv.boolean})
CHECK_REPOSITORY_SCHEMA = vol.Schema({vol.Required(ATTR_ENTITY_ID): cv.entity_ids})
INSTALL_UPDATES_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTITY_ID): cv.entity_ids,
        vol.Optional(ATTR_WAIT, default=False): cv.boolean,
        vol.Optional(ATTR_BACKUP): cv.boolean,
    }
)


@dataclass
class SystemHubData:
    """The modules set up for the entry; None when turned off."""

    containers: ContainerMonitor | None = None
    watchdog: IntegrationWatchdog | None = None
    marketplace: MarketplaceRefresher | None = None
    batteries: BatteryMonitor | None = None
    git_sync: GitSyncCoordinator | None = None
    # Every repository of the Git Sync module: the first one (git_sync), then the further ones.
    git_syncs: list[GitSyncCoordinator] = field(default_factory=list)
    orphans: OrphanScanner | None = None
    security: SecurityWatcher | None = None
    database: DatabaseMonitor | None = None
    # The state storms, with the Database module on
    storms: StormWatcher | None = None
    purge: FilePurger | None = None
    startup: StartupTracker | None = None
    # Always set up: the disk forecast of the System tab, the weekly report's schedule
    forecast: DiskForecast | None = None
    # The newest complete backup, with the Backups module on
    latest_backup: LatestBackup | None = None
    # The Automations module's settings when it is on (the weekly report reads its inactive automations)
    backup_options: dict[str, Any] | None = None
    automations_options: dict[str, Any] | None = None
    # The failed automations and the unavailable linked entities, with the module on
    automations: AutomationTracker | None = None
    silent_on: bool = False
    orphans_options: dict[str, Any] = field(default_factory=dict)
    # The weekly report's schedule, replaced when the Settings tab saves it (no reload)
    report_unsub: Callable[[], None] | None = None

    def ignored_references(self) -> list[str]:
        """The broken references ignored (Cleanup tab)."""
        value = self.orphans_options.get(CONF_IGNORED_REFERENCES)
        return [str(v) for v in value] if isinstance(value, list) else []

    def ignored_leftovers(self) -> list[str]:
        """The leftovers ignored (Cleanup tab)."""
        value = self.orphans_options.get(CONF_IGNORED_LEFTOVERS)
        return [str(v) for v in value] if isinstance(value, list) else []


type SystemHubConfigEntry = ConfigEntry[SystemHubData]


def enabled_modules(entry: ConfigEntry) -> list[str]:
    """The modules turned on in the options; every module but Purge (which deletes files) when the options don't say."""
    modules = entry.options.get(CONF_MODULES)
    return (
        [m for m in MODULES if m in modules] if isinstance(modules, list) else [m for m in MODULES if m != MODULE_PURGE]
    )


def module_options(entry: ConfigEntry, module: str) -> dict[str, Any]:
    options = entry.options.get(module)
    return dict(options) if isinstance(options, dict) else {}


def _loaded_entry(hass: HomeAssistant) -> SystemHubConfigEntry:
    entries = [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]
    if not entries:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")
    return entries[0]


def _loaded_data(hass: HomeAssistant) -> SystemHubData:
    return _loaded_entry(hass).runtime_data


def loaded_monitor(hass: HomeAssistant) -> ContainerMonitor:
    if (monitor := _loaded_data(hass).containers) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="module_disabled",
            translation_placeholders={"module": "Containers"},
        )
    return monitor


def loaded_batteries(hass: HomeAssistant) -> BatteryMonitor:
    if (monitor := _loaded_data(hass).batteries) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="module_disabled",
            translation_placeholders={"module": "Batteries"},
        )
    return monitor


def loaded_git_sync(hass: HomeAssistant) -> GitSyncCoordinator:
    if (coordinator := _loaded_data(hass).git_sync) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="module_disabled",
            translation_placeholders={"module": "Versioning"},
        )
    return coordinator


def loaded_git_syncs(hass: HomeAssistant) -> list[GitSyncCoordinator]:
    """Every repository of the Git Sync module, the first one first."""
    loaded_git_sync(hass)
    return list(_loaded_data(hass).git_syncs)


def loaded_orphans(hass: HomeAssistant) -> tuple[ConfigEntry, OrphanScanner]:
    """The loaded entry and its orphans scanner, for the Orphans actions."""
    entry = next((e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED), None)
    if entry is None:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")
    if (scanner := entry.runtime_data.orphans) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="module_disabled",
            translation_placeholders={"module": "Cleanup"},
        )
    return entry, scanner


def loaded_automations(hass: HomeAssistant) -> AutomationTracker:
    if (tracker := _loaded_data(hass).automations) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="module_disabled",
            translation_placeholders={"module": "Automations"},
        )
    return tracker


def loaded_purge(hass: HomeAssistant) -> FilePurger:
    if (purger := _loaded_data(hass).purge) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="module_disabled",
            translation_placeholders={"module": "Purge"},
        )
    return purger


def loaded_watchdog(hass: HomeAssistant) -> IntegrationWatchdog:
    """The watchdog of the loaded entry, for the actions and the Repairs flow."""
    if (watchdog := _loaded_data(hass).watchdog) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="module_disabled",
            translation_placeholders={"module": "Sentinel"},
        )
    return watchdog


def loaded_refresher(hass: HomeAssistant) -> MarketplaceRefresher:
    if (refresher := _loaded_data(hass).marketplace) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="module_disabled",
            translation_placeholders={"module": "Updates"},
        )
    return refresher


def _validation_error(err: MarketplaceNotAvailableError) -> ServiceValidationError:
    """The same translated message, as a validation error of the action."""
    return ServiceValidationError(
        translation_domain=err.translation_domain,
        translation_key=err.translation_key,
        translation_placeholders=err.translation_placeholders,
    )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions of every module (administrators only); those of a module turned off refuse to run."""

    # The Lovelace cards, on every dashboard once Home Assistant has started (the resources are loaded by then).
    async def _register_cards(_event: Event | None = None) -> None:
        await async_register_cards(hass)
        # The cards of an old type (before 2.0) moved to system-hub-card, in the dashboards edited from the UI
        try:
            await async_migrate_dashboards(hass)
        except Exception:  # noqa: BLE001 - never block the integration on the dashboards
            _LOGGER.exception("Could not move the System Hub cards of the dashboards to system-hub-card")

    if hass.state is CoreState.running:
        await _register_cards()
    else:
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _register_cards)

    # A read of the recorder's database still running when it closes would crash Home Assistant, or hold its stop
    async def _stop_reads(_event: Event) -> None:
        await async_stop_reads(hass)

    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _stop_reads)

    async def containers_refresh(_call: ServiceCall) -> None:
        """Read the containers now; fails when the Supervisor could not be read."""
        monitor = loaded_monitor(hass)
        await monitor.async_refresh()
        if monitor.error is not None:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="containers_read_failed",
                translation_placeholders={"error": monitor.error},
            )

    async_register_admin_service(hass, DOMAIN, SERVICE_REFRESH, containers_refresh)

    async def watchdog_check(_call: ServiceCall) -> None:
        # Waits for a check already running, then runs its own.
        await loaded_watchdog(hass).async_check(wait=True)

    async def watchdog_reset(call: ServiceCall) -> None:
        """Start over for an integration given up (or still being reloaded) and reload it now."""
        watchdog = loaded_watchdog(hass)
        entry_id = call.data[ATTR_ENTRY_ID]
        target = hass.config_entries.async_get_entry(entry_id)
        if target is None or target.domain == DOMAIN:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="watchdog_unknown_entry",
                translation_placeholders={"entry_id": entry_id},
            )
        if not await watchdog.async_reset(entry_id):
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="watchdog_reload_failed",
                translation_placeholders={"title": target.title},
            )

    async_register_admin_service(hass, DOMAIN, SERVICE_CHECK, watchdog_check)
    async_register_admin_service(
        hass, DOMAIN, SERVICE_RESET, watchdog_reset, vol.Schema({vol.Required(ATTR_ENTRY_ID): cv.string})
    )

    async def check_updates(call: ServiceCall) -> None:
        refresher = loaded_refresher(hass)
        try:
            refresher.async_start()
        except MarketplaceNotAvailableError as err:
            raise _validation_error(err) from err
        if call.data[ATTR_WAIT]:
            await refresher.async_wait()
            # Like check_repository: fail when the check failed or could not check some repositories.
            refresher.raise_for_result()

    # Each call asks GitHub again for every repository: administrators only, so that any user can't spend
    # the Marketplace's GitHub rate limit (the button, which starts at most one check at a time, stays open).
    async_register_admin_service(hass, DOMAIN, SERVICE_CHECK_UPDATES, check_updates, CHECK_UPDATES_SCHEMA)

    async def check_repository(call: ServiceCall) -> None:
        try:
            await loaded_refresher(hass).async_check_repositories(call.data[ATTR_ENTITY_ID])
        except MarketplaceNotAvailableError as err:
            raise _validation_error(err) from err

    async_register_admin_service(hass, DOMAIN, SERVICE_CHECK_REPOSITORY, check_repository, CHECK_REPOSITORY_SCHEMA)

    async def install_updates(call: ServiceCall) -> None:
        refresher = loaded_refresher(hass)
        try:
            refresher.async_start_install(call.data.get(ATTR_ENTITY_ID), call.context, call.data.get(ATTR_BACKUP))
        except MarketplaceNotAvailableError as err:
            raise _validation_error(err) from err
        if call.data[ATTR_WAIT]:
            await refresher.async_wait_install()

    # Installing code on the server: administrators only, like the Marketplace itself.
    async_register_admin_service(hass, DOMAIN, SERVICE_INSTALL_UPDATES, install_updates, INSTALL_UPDATES_SCHEMA)

    async def batteries_notify(_call: ServiceCall) -> None:
        await loaded_batteries(hass).async_notify(manual=True)

    # Like the button: any user may ask for the low-battery notification now.
    hass.services.async_register(DOMAIN, SERVICE_NOTIFY, batteries_notify)

    async def batteries_set_stock(call: ServiceCall) -> None:
        loaded_batteries(hass).async_set_stock(call.data[ATTR_BATTERY_TYPE], call.data.get(ATTR_COUNT))

    # Counting the spare batteries is household bookkeeping, not configuration: open to every user.
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_STOCK,
        batteries_set_stock,
        schema=vol.Schema(
            {
                vol.Required(ATTR_BATTERY_TYPE): vol.All(cv.string, vol.Length(min=1, max=40)),
                vol.Optional(ATTR_COUNT): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=0, max=999))),
            }
        ),
    )

    async def batteries_export(call: ServiceCall) -> ServiceResponse:
        return await async_export(hass, loaded_batteries(hass), call.data.get(ATTR_PATH))

    # Writes a file on the server: administrators only.
    hass.services.async_register(
        DOMAIN,
        SERVICE_EXPORT,
        admin_only(hass, batteries_export),
        schema=vol.Schema({vol.Optional(ATTR_PATH): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )

    async def purge_files(call: ServiceCall) -> ServiceResponse:
        result = await loaded_purge(hass).async_purge(dry_run=call.data[ATTR_DRY_RUN])
        return result if call.return_response else None

    # Deletes files on the server: administrators only.
    hass.services.async_register(
        DOMAIN,
        SERVICE_PURGE,
        admin_only(hass, purge_files),
        schema=vol.Schema({vol.Optional(ATTR_DRY_RUN, default=False): cv.boolean}),
        supports_response=SupportsResponse.OPTIONAL,
    )

    async def maintenance_start(call: ServiceCall) -> None:
        maintenance = await maintenance_module.async_setup(hass)
        target = {
            "labels": cv.ensure_list(call.data.get("label_id")),
            "areas": cv.ensure_list(call.data.get("area_id")),
            "entity_ids": cv.ensure_list(call.data.get(ATTR_ENTITY_ID)),
        }
        await maintenance.async_start(call.data.get(ATTR_DURATION), call.data.get(ATTR_REASON, ""), target)

    async def maintenance_stop(_call: ServiceCall) -> None:
        await (await maintenance_module.async_setup(hass)).async_stop()

    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_MAINTENANCE_START,
        maintenance_start,
        vol.Schema(
            {
                vol.Optional(ATTR_DURATION): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=maintenance_module.MAX_MINUTES)
                ),
                vol.Optional(ATTR_REASON, default=""): vol.All(cv.string, vol.Length(max=100)),
                # The automations to pause for its duration
                vol.Optional("label_id"): vol.All(cv.ensure_list, [cv.string]),
                vol.Optional("area_id"): vol.All(cv.ensure_list, [cv.string]),
                vol.Optional(ATTR_ENTITY_ID): cv.entity_ids,
            }
        ),
    )
    async_register_admin_service(hass, DOMAIN, SERVICE_MAINTENANCE_STOP, maintenance_stop)

    async def report_send(_call: ServiceCall) -> None:
        entry = _loaded_entry(hass)
        await report_module.async_send(
            hass, entry.runtime_data, report_module.settings(entry.options.get(report_module.CONF_REPORT)), preview=True
        )

    async_register_admin_service(hass, DOMAIN, SERVICE_REPORT_SEND, report_send)

    async def automations_clear(call: ServiceCall) -> None:
        loaded_automations(hass).reset(call.data.get(ATTR_ENTITY_ID))

    async def automations_rebuild(_call: ServiceCall) -> None:
        await loaded_automations(hass).async_rebuild()

    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_AUTOMATIONS_CLEAR,
        automations_clear,
        vol.Schema({vol.Optional(ATTR_ENTITY_ID): cv.entity_id}),
    )
    async_register_admin_service(hass, DOMAIN, SERVICE_AUTOMATIONS_REBUILD, automations_rebuild)

    async def declare_dependencies(call: ServiceCall) -> None:
        """Store, update, or clear dependencies declared by a custom integration."""
        entry_id: str | None = call.data.get(ATTR_ENTRY_ID)
        consumer: str | None = call.data.get(ATTR_CONSUMER)
        items: list[Any] = call.data[ATTR_DEPENDENCIES]
        if not entry_id and not consumer:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="dependencies_owner_required",
            )
        if entry_id is not None and hass.config_entries.async_get_entry(entry_id) is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="watchdog_unknown_entry",
                translation_placeholders={"entry_id": entry_id},
            )
        if consumer is not None and not dependencies.valid_declared_reference(consumer, allow_unprefixed_id=True):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="dependencies_invalid_reference",
                translation_placeholders={"reference": consumer},
            )
        for item in items:
            source_ref = item if isinstance(item, str) else item[ATTR_ENTITY_ID]
            if not dependencies.valid_declared_reference(source_ref):
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="dependencies_invalid_reference",
                    translation_placeholders={"reference": source_ref},
                )
            item_consumer = item.get(ATTR_CONSUMER) if isinstance(item, dict) else None
            if item_consumer is not None and not dependencies.valid_declared_reference(
                item_consumer, allow_unprefixed_id=True
            ):
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="dependencies_invalid_reference",
                    translation_placeholders={"reference": item_consumer},
                )
        dependencies.async_set_declared_dependencies(hass, entry_id=entry_id, consumer=consumer, items=items)

    async_register_admin_service(
        hass, DOMAIN, SERVICE_DECLARE_DEPENDENCIES, declare_dependencies, DECLARE_DEPENDENCIES_SCHEMA
    )

    async_setup_administration(hass)
    async_setup_git_sync_services(hass, lambda: loaded_git_syncs(hass))
    async_setup_orphans_services(hass, lambda: loaded_orphans(hass))
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """1.2: the Startup module (3.21.0) turned on in an entry that lists its modules, as it is by default.
    1.3: the Automations module's settings take in those of the integration it used to read (4.0.0)."""
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        options = dict(entry.options)
        modules = options.get(CONF_MODULES)
        if isinstance(modules, list) and MODULE_STARTUP not in modules:
            options[CONF_MODULES] = [m for m in MODULES if m in [*modules, MODULE_STARTUP]]
        hass.config_entries.async_update_entry(entry, options=options, minor_version=2)
    if entry.minor_version < 3:
        options = dict(entry.options)
        current = options.get(MODULE_AUTOMATIONS) if isinstance(options.get(MODULE_AUTOMATIONS), dict) else {}
        if (merged := async_take_over_automations(hass, current)) is not None:
            options[MODULE_AUTOMATIONS] = merged
        hass.config_entries.async_update_entry(entry, options=options, minor_version=3)
    return True


def get_config_file(hass: HomeAssistant) -> ConfigFile:
    """system_hub.yaml in the configuration folder (config_file.py), one per run."""
    store = hass.data.setdefault(DOMAIN, {})
    if "config_file" not in store:
        store["config_file"] = ConfigFile(hass, TABS)
    return store["config_file"]


async def _async_sync_file(hass: HomeAssistant, entry: SystemHubConfigEntry, force: bool = False) -> bool:
    """system_hub.yaml applied when it changed, else what was saved in the panel written into it; created with the
    options in use when it is missing at setup (force). True when the options were changed from the file."""
    file = get_config_file(hass)
    synced = file.synced
    read = await file.async_check(dict(entry.options), force)
    if read is not None and read.status == "ok" and read.options != dict(entry.options):
        if file.edited or synced is None:
            hass.config_entries.async_update_entry(entry, options=read.options)
            return True
        # The file as last written, the options saved in the panel since (the reload that follows a save): written
        file.synced = synced
        await file.async_write(dict(entry.options))
        return False
    if read is not None and read.status == "missing":
        if force:
            await file.async_write(dict(entry.options), create=True)
        return False
    if read is None or read.status == "empty":
        await file.async_write(dict(entry.options))
    return False


async def async_setup_entry(hass: HomeAssistant, entry: SystemHubConfigEntry) -> bool:
    """Set up the modules turned on; drop the entities and the device of those turned off."""
    # system_hub.yaml first: changed while System Hub was not running, it gives the options this setup uses
    try:
        await _async_sync_file(hass, entry, force=True)
    except Exception:  # noqa: BLE001 - never block the setup on the file
        _LOGGER.exception("Could not read or write %s", get_config_file(hass).path)

    async def _poll(_now: Any) -> None:
        if await _async_sync_file(hass, entry):
            _LOGGER.info("%s changed: System Hub reloads with it", get_config_file(hass).path)

    modules = enabled_modules(entry)
    data = SystemHubData()
    await maintenance_module.async_setup(hass)
    await quiet_hours_module.async_setup(hass)
    health_events_module.async_setup(hass)
    await async_setup_house_docs(hass)
    if MODULE_CONTAINERS in modules:
        data.containers = await async_setup_containers(hass, entry, module_options(entry, MODULE_CONTAINERS))
        entry.async_on_unload(data.containers.async_dismiss_all)
    if MODULE_WATCHDOG in modules:
        data.watchdog = await async_setup_watchdog(hass, entry, module_options(entry, MODULE_WATCHDOG))
    else:
        await async_disable_watchdog(hass)
    if MODULE_MARKETPLACE in modules:
        data.marketplace = await async_setup_marketplace(hass, entry, module_options(entry, MODULE_MARKETPLACE))
    if MODULE_BATTERIES in modules:
        data.batteries = await async_setup_batteries(hass, entry, module_options(entry, MODULE_BATTERIES))
    else:
        async_disable_batteries(hass)
    if MODULE_GIT_SYNC in modules:
        settings = module_options(entry, MODULE_GIT_SYNC)
        if configured(settings):
            data.git_sync = await async_setup_git_sync(hass, entry, settings)
            data.git_syncs = [data.git_sync]
            for further in further_repositories(entry.options):
                repo_id = further.pop(CONF_REPO_ID)
                data.git_syncs.append(await async_setup_git_sync(hass, entry, further, repo_id))
        else:
            _LOGGER.warning("Git Sync module turned on without a repository: set it up in Configure → Git Sync")
    if MODULE_ORPHANS in modules:
        data.orphans = await async_setup_orphans(hass, entry, module_options(entry, MODULE_ORPHANS))
    if MODULE_SECURITY in modules:
        data.security = SecurityWatcher(hass, module_options(entry, MODULE_SECURITY))
        await data.security.async_start()
        # Also when a later step of the setup fails: its log handler is not left behind (then added twice).
        entry.async_on_unload(data.security.async_stop)
    try:
        await _async_setup_rest(hass, entry, modules, data)
    except BaseException:
        # Home Assistant before 2025.x does not run the unload callbacks of a failed setup.
        if data.security is not None:
            await data.security.async_stop()
        raise
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    entry.async_on_unload(async_track_time_interval(hass, _poll, FILE_POLL, cancel_on_shutdown=True))
    return True


async def _async_setup_rest(
    hass: HomeAssistant, entry: SystemHubConfigEntry, modules: list[str], data: SystemHubData
) -> None:
    """The steps after the Security module: a failure there must not leave its log handler behind."""
    if MODULE_DATABASE in modules:
        data.database = DatabaseMonitor(hass)
        await data.database.async_start()
        entry.async_on_unload(data.database.async_stop)
        data.storms = StormWatcher(hass, database_settings(module_options(entry, MODULE_DATABASE))[CONF_STORM_RATE])
        data.storms.async_start()
        entry.async_on_unload(data.storms.async_stop)
    if MODULE_PURGE in modules:
        data.purge = FilePurger(hass, module_options(entry, MODULE_PURGE))
        await data.purge.async_start()
        entry.async_on_unload(data.purge.async_stop)
    if MODULE_STARTUP in modules:
        data.startup = StartupTracker(hass, module_options(entry, MODULE_STARTUP))
        await data.startup.async_start()
        entry.async_on_unload(data.startup.async_stop)
    folders = purge_settings(module_options(entry, MODULE_PURGE))[CONF_DIRECTORIES] if MODULE_PURGE in modules else []
    data.forecast = DiskForecast(hass, folders)
    await data.forecast.async_start()
    entry.async_on_unload(data.forecast.async_stop)
    data.backup_options = module_options(entry, MODULE_BACKUPS) if MODULE_BACKUPS in modules else None
    if MODULE_BACKUPS in modules:
        data.latest_backup = LatestBackup(hass)
        await data.latest_backup.async_start()
        entry.async_on_unload(data.latest_backup.async_stop)
    data.automations_options = module_options(entry, MODULE_AUTOMATIONS) if MODULE_AUTOMATIONS in modules else None
    if data.automations_options is not None:
        plugs = powered_settings(entry.options)
        data.automations = AutomationTracker(
            hass,
            AutomationSettings(lambda: data.automations_options or {}),
            partial(powered_off, hass, plugs),
            plugs,
        )
        await data.automations.async_start()
        entry.async_on_unload(data.automations.async_stop)
    else:
        async_clear_automation_issues(hass)
    data.silent_on = MODULE_SILENT in modules
    data.orphans_options = module_options(entry, MODULE_ORPHANS)
    data.report_unsub = report_module.async_schedule(hass, data, entry.options.get(report_module.CONF_REPORT))

    @callback
    def _stop_report() -> None:
        if data.report_unsub is not None:
            data.report_unsub()
            data.report_unsub = None

    entry.async_on_unload(_stop_report)

    # Before Home Assistant 2025.x an entry is not always unloaded at shutdown: the schedule ends with it
    shutdown: list[Callable[[], None]] = []

    @callback
    def _stop_report_at_shutdown(_event: Event) -> None:
        shutdown.clear()  # fired: nothing to remove at unload
        _stop_report()

    @callback
    def _forget_shutdown() -> None:
        while shutdown:
            shutdown.pop()()

    shutdown.append(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _stop_report_at_shutdown))
    entry.async_on_unload(_forget_shutdown)
    entry.runtime_data = data
    # Added again after a removal (which drops the panel and the cards) without a restart: they come back.
    await async_register_panel(hass)
    if hass.state is CoreState.running:
        await async_register_cards(hass)
    _async_remove_disabled(hass, entry, modules)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


def _async_remove_disabled(hass: HomeAssistant, entry: ConfigEntry, modules: list[str]) -> None:
    """Remove the entities and the device of the modules turned off, so that nothing is left unavailable."""
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    for module in MODULES:
        if module in modules:
            continue
        prefix = f"{entry.entry_id}_{module}_"
        for item in er.async_entries_for_config_entry(entities, entry.entry_id):
            if item.unique_id.startswith(prefix):
                entities.async_remove(item.entity_id)
        # Looked up among the entry's devices: async_get_device by identifiers is deprecated from 2026.11.
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            if (DOMAIN, f"{entry.entry_id}_{module}") in device.identifiers:
                devices.async_remove_device(device.id)
    # The maintenance mode's switch and device, with every module off
    if not modules:
        for item in er.async_entries_for_config_entry(entities, entry.entry_id):
            if item.unique_id.startswith(f"{entry.entry_id}_maintenance_"):
                entities.async_remove(item.entity_id)
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            if (DOMAIN, f"{entry.entry_id}_maintenance") in device.identifiers:
                devices.async_remove_device(device.id)
    # The devices of the further Git Sync repositories removed (all of them with the module turned off), and
    # their entities.
    kept = {
        git_sync_device_key(entry.entry_id, item[CONF_REPO_ID])
        for item in (further_repositories(entry.options) if MODULE_GIT_SYNC in modules else [])
    }
    further = f"{entry.entry_id}_{MODULE_GIT_SYNC}_"
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        idents = {i[1] for i in device.identifiers if len(i) > 1 and i[0] == DOMAIN and str(i[1]).startswith(further)}
        if idents and not idents & kept:
            for item in er.async_entries_for_device(entities, device.id, include_disabled_entities=True):
                entities.async_remove(item.entity_id)
            devices.async_remove_device(device.id)


async def async_unload_entry(hass: HomeAssistant, entry: SystemHubConfigEntry) -> bool:
    if (batteries := entry.runtime_data.batteries) is not None:
        await batteries.async_save()
    await async_unload_house_docs(hass)
    async_stop_debug_sessions(hass)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: SystemHubConfigEntry) -> None:
    """Forget what the modules saved: the Watchdog's history and counts, the Marketplace's last check.

    Done once a check still running has ended.
    """
    await async_wait_idle(hass)
    # Added back meanwhile (single entry): keep everything. The entry being removed is skipped: before Home
    # Assistant 2025.3 it is still registered while this runs.
    if any(e.entry_id != entry.entry_id for e in hass.config_entries.async_entries(DOMAIN)):
        return
    async_remove_panel(hass)
    async_clear_automation_issues(hass)
    await async_remove_cards(hass)
    await async_remove_watchdog(hass)
    await async_remove_marketplace(hass)
    await async_remove_batteries(hass)
    await FilePurger.async_remove_store(hass)
    await async_remove_startup(hass)
    await async_remove_forecast(hass)
    await async_remove_unavailable(hass)
    await maintenance_module.async_remove(hass)
    await quiet_hours_module.async_remove(hass)
    health_events_module.async_remove(hass)
    await async_remove_git_sync(hass, [item[CONF_REPO_ID] for item in further_repositories(entry.options)])


async def _async_reload(hass: HomeAssistant, entry: SystemHubConfigEntry) -> None:
    """Reload with the new options."""
    # Ignored from the Orphans module (panel, card, action): already applied, no reload needed.
    if hass.data.get(DOMAIN, {}).pop(NO_RELOAD_KEY, None) == entry.options:
        # Saved without a reload: into system_hub.yaml too (the setup writes it otherwise)
        await get_config_file(hass).async_write(dict(entry.options))
        return
    if (refresher := entry.runtime_data.marketplace) is not None:
        await async_options_changed(refresher, module_options(entry, MODULE_MARKETPLACE))
    await hass.config_entries.async_reload(entry.entry_id)

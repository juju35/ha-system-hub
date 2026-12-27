"""Orphans module: list the entities their integration no longer provides and the orphan devices, remove in bulk.

Scans the registries every 15 minutes (and a few seconds after they change), once the grace period after a start is
over; what still uses each orphan (automations, scripts, scenes, groups, dashboards) comes with it.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntry
from homeassistant.core import CALLBACK_TYPE, CoreState, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from ..unavailable import UnavailableTracker
from .broken import CACHE_KEY as CHECK_CACHE
from .broken import async_broken_references
from .const import (
    CONF_GRACE_PERIOD,
    CONF_IGNORED_ENTITIES,
    CONF_IGNORED_INTEGRATIONS,
    CONF_INCLUDE_UNKNOWN,
    CONF_SCAN_INTERVAL,
    CONF_STALE_HOURS,
    DEFAULT_GRACE_PERIOD,
    DEFAULT_INCLUDE_UNKNOWN,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STALE_HOURS,
    EVENT_LOVELACE_UPDATED,
    REGISTRY_DEBOUNCE,
)
from .issues import sync_checks, sync_resources
from .leftovers import CACHE_KEY as LEFTOVER_CACHE
from .recycle import CONF_RECYCLE_DAYS, DEFAULT_RECYCLE_DAYS, RecycleBin
from .references import is_yaml_dashboard
from .scanner import OrphanScanner

_LOGGER = logging.getLogger(__name__)


# How often the Cleanup findings are read again to follow them (new, back, cleared)
FOLLOW_EVERY = timedelta(hours=1)
# How often the recycle bin drops the items past their date
EXPIRE_EVERY = timedelta(hours=1)


async def async_setup_orphans(hass: HomeAssistant, entry: ConfigEntry, options: dict[str, Any]) -> OrphanScanner:
    """Start the scanner for the entry: the periodic scan, after registry changes, and once the grace period is over."""
    grace = timedelta(minutes=int(options.get(CONF_GRACE_PERIOD, DEFAULT_GRACE_PERIOD)))
    tracker = UnavailableTracker(hass)
    await tracker.async_load()
    scanner = OrphanScanner(
        hass,
        grace,
        int(options.get(CONF_STALE_HOURS, DEFAULT_STALE_HOURS)),
        bool(options.get(CONF_INCLUDE_UNKNOWN, DEFAULT_INCLUDE_UNKNOWN)),
        options.get(CONF_IGNORED_INTEGRATIONS, []),
        options.get(CONF_IGNORED_ENTITIES, []),
        tracker,
    )
    recycle = RecycleBin(hass, int(options.get(CONF_RECYCLE_DAYS, DEFAULT_RECYCLE_DAYS)))
    await recycle.async_load()
    scanner.bin = recycle

    @callback
    def _expire(_now: datetime) -> None:
        recycle.async_expire()

    entry.async_on_unload(async_track_time_interval(hass, _expire, EXPIRE_EVERY))
    # Set up with Home Assistant already running (added, options changed): no grace period.
    if hass.state is CoreState.running:
        scanner.started_at = dt_util.utcnow() - grace

    pending: CALLBACK_TYPE | None = None

    @callback
    def _scan_later(*_: Any) -> None:
        """Scan once a burst of registry or config entry changes is over."""
        nonlocal pending
        if pending is not None:
            pending()

        @callback
        def _run(_now: datetime) -> None:
            nonlocal pending
            pending = None
            scanner.async_scan()

        pending = async_call_later(hass, REGISTRY_DEBOUNCE, _run)

    @callback
    def _cancel() -> None:
        sync_checks(hass, [])
        sync_resources(hass, [])
        hass.data.pop(CHECK_CACHE, None)
        hass.data.pop(LEFTOVER_CACHE, None)
        if pending is not None:
            pending()

    entry.async_on_unload(_cancel)
    entry.async_on_unload(hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _scan_later))
    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _scan_later))

    @callback
    def _dashboard_saved(event: Event) -> None:
        # Home Assistant sends it too when it reads a YAML dashboard whose file changed, our own reading included:
        # reading again would loop for as long as the file is dated in the future.
        if scanner.reading and is_yaml_dashboard(hass, event.data.get("url_path")):
            return
        scanner.async_dashboards_changed()

    entry.async_on_unload(hass.bus.async_listen(EVENT_LOVELACE_UPDATED, _dashboard_saved))

    @callback
    def scheduled(_now: datetime) -> None:
        # Does nothing while Home Assistant is starting or within the grace period.
        scanner.async_scan()

    minutes = int(options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
    entry.async_on_unload(async_track_time_interval(hass, scheduled, timedelta(minutes=minutes)))

    @callback
    def delayed(_now: datetime) -> None:
        scanner.async_scan()

    @callback
    def first_scan(_hass: HomeAssistant) -> None:
        scanner.async_started()
        if scanner.ready:
            scanner.async_scan()
        else:
            # Right after a start: once the integrations had the grace period to set up their entities.
            entry.async_on_unload(async_call_later(hass, grace, delayed))

    entry.async_on_unload(async_at_started(hass, first_scan))

    async def _follow(_now: datetime) -> None:
        # The broken references and checks read again every hour: findings that appear, come back or clear alert
        # without waiting for the tab (4.20.0). Not while starting, nor within the grace period.
        if not scanner.ready or getattr(entry, "runtime_data", None) is None:
            return
        try:
            await async_broken_references(hass, entry.runtime_data.ignored_references(), force=True)
        except Exception:  # noqa: BLE001 - the next hour tries again
            _LOGGER.debug("Could not read the broken references", exc_info=True)

    entry.async_on_unload(async_track_time_interval(hass, _follow, FOLLOW_EVERY))
    return scanner

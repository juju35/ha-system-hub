"""Marketplace module: check every repository installed from the Marketplace for updates, on the server."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .. import state_listener
from . import ignored, repository_notes
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, STATE_ERROR
from .refresher import STORAGE_KEY, STORAGE_VERSION, MarketplaceNotAvailableError, MarketplaceRefresher

_LOGGER = logging.getLogger(__name__)

# Delay before trying again a scheduled check that failed or was skipped because the Marketplace couldn't be used.
RETRY_INTERVAL = timedelta(hours=1)
# GitHub's account and requests left read again between the checks (the request costs nothing against the limit).
GITHUB_INTERVAL = timedelta(minutes=15)


async def async_setup_marketplace(
    hass: HomeAssistant, entry: ConfigEntry, options: dict[str, Any]
) -> MarketplaceRefresher:
    """Load the last check and schedule the automatic one."""
    refresher = MarketplaceRefresher(hass, entry, options)
    await refresher.async_load()
    await refresher.notes.async_load()
    # Before the count below follows the update entities: an ignored one is not counted
    await refresher.ignored.async_setup()

    # GitHub's account and requests left are known before the first check after a restart, and kept up to date.
    async def read_github(_now: Any = None) -> None:
        await refresher.async_read_github()

    async def at_started(_hass: HomeAssistant) -> None:
        await refresher.async_read_github()

    entry.async_on_unload(async_at_started(hass, at_started))
    entry.async_on_unload(async_track_time_interval(hass, read_github, GITHUB_INTERVAL))

    # An update installed (or found) outside a check changes the count at once, not at the next check
    @callback
    def update_changed(event: Event[EventStateChangedData]) -> None:
        refresher.async_count_updates()

    entry.async_on_unload(state_listener.async_subscribe(hass, ("update",), update_changed))
    if refresher.scan_interval > 0:
        _async_schedule(hass, entry, refresher, timedelta(hours=refresher.scan_interval))
    return refresher


async def async_options_changed(refresher: MarketplaceRefresher, options: dict[str, Any]) -> None:
    """A new interval counts from the last check, not from the time set before."""
    if refresher.scan_interval != int(options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)):
        await refresher.async_forget_next_due()


async def async_remove_marketplace(hass: HomeAssistant) -> None:
    """The integration is removed: forget the last check, the versions skipped and the notes."""
    await Store(hass, repository_notes.STORAGE_VERSION, repository_notes.STORAGE_KEY).async_remove()
    await Store(hass, ignored.STORAGE_VERSION, ignored.STORAGE_KEY).async_remove()
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_remove()


def _async_schedule(
    hass: HomeAssistant, entry: ConfigEntry, refresher: MarketplaceRefresher, interval: timedelta
) -> None:
    """Run the automatic check one interval after the last one, kept across restarts.

    Once Home Assistant has started, an overdue check runs right away, so that restarting more
    often than the interval doesn't postpone it forever. Before the first check, the interval
    counts from the first setup. The time the scheduler sets (`next_due`, also an hour after a
    failed or skipped check) is kept across restarts and shown as the sensor's `next_check`.
    """
    cancel: list[CALLBACK_TYPE] = []

    @callback
    def cancel_timer() -> None:
        while cancel:
            cancel.pop()()

    @callback
    def schedule(due: datetime) -> None:
        cancel_timer()
        refresher.async_set_next_due(due)
        cancel.append(async_call_later(hass, max((due - dt_util.utcnow()).total_seconds(), 0), run))

    def interval_due() -> datetime:
        return (refresher.last_check or refresher.since or dt_util.utcnow()) + interval

    @callback
    def schedule_next() -> None:
        schedule(interval_due())

    @callback
    def retry() -> None:
        # Often temporary (Marketplace rate-limited or still starting, GitHub down): try again within the hour,
        # or a minute after GitHub's rate limit resets when the check was not started for lack of requests left.
        due = dt_util.utcnow() + min(interval, RETRY_INTERVAL)
        if refresher.retry_after is not None:
            due = max(refresher.retry_after + timedelta(minutes=1), dt_util.utcnow() + timedelta(minutes=1))
        schedule(due)

    @callback
    def on_done() -> None:
        # A failed check (often temporary) is tried again within the hour, not a whole interval later.
        if refresher.state == STATE_ERROR:
            retry()
        else:
            schedule_next()

    async def run(_now: datetime) -> None:
        cancel.clear()
        # When a check is already running, its end (on_done) schedules the next one; when updates are
        # being installed, their end (on_install_done) runs the check then.
        if refresher.installing_updates:
            return
        try:
            refresher.async_start()
        except MarketplaceNotAvailableError as err:
            _LOGGER.warning("Scheduled Marketplace check skipped: %s", err)
            retry()

    @callback
    def at_started(_hass: HomeAssistant) -> None:
        # The time set before the restart (a retry within the hour included), never later than one interval.
        due = interval_due() if refresher.next_due is None else min(refresher.next_due, interval_due())
        if due <= dt_util.utcnow():
            entry.async_create_task(hass, run(dt_util.utcnow()))
        else:
            schedule(due)

    refresher.on_done = on_done
    refresher.on_install_done = schedule_next
    entry.async_on_unload(cancel_timer)
    entry.async_on_unload(async_at_started(hass, at_started))

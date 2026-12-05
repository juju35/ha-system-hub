"""Maintenance mode: System Hub's notifications, the Sentinel's reloads and power cycles and the night's purge paused
for a while (works, a migration), until a time or until turned off.

Kept across restarts (a migration often restarts Home Assistant), it ends by itself at its end time. The modules ask
`active(hass)` before notifying or acting; the switch, the actions and the panel turn it on or off.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

STORAGE_KEY: Final = f"{DOMAIN}.maintenance"
STORAGE_VERSION: Final = 1
DATA_KEY: Final = "maintenance"
# Sent when it starts or ends: the switch and the panel follow
SIGNAL_CHANGED: Final = f"{DOMAIN}_maintenance_changed"
# The longest a timed maintenance may last; without a duration it lasts until turned off
MAX_MINUTES: Final = 7 * 24 * 60


class Maintenance:
    """The maintenance mode: since when, until when (None: until turned off), why."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.started: datetime | None = None
        self.until: datetime | None = None
        self.reason: str = ""
        self._unsub: CALLBACK_TYPE | None = None

    @property
    def is_on(self) -> bool:
        return self.started is not None and (self.until is None or dt_util.utcnow() < self.until)

    def state(self) -> dict[str, Any]:
        return {
            "active": self.is_on,
            "started": self.started.isoformat() if self.is_on and self.started else None,
            "until": self.until.isoformat() if self.is_on and self.until else None,
            "reason": self.reason if self.is_on else "",
        }

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        started = dt_util.parse_datetime(data.get("started") or "")
        until = dt_util.parse_datetime(data.get("until") or "")
        if started is None or (until is not None and until <= dt_util.utcnow()):
            return
        self.started, self.until, self.reason = started, until, str(data.get("reason") or "")
        self._schedule()

    async def async_start(self, minutes: int | None = None, reason: str = "") -> None:
        """On now, for `minutes` (None: until turned off); turned on again, it starts over with the new duration."""
        now = dt_util.utcnow()
        self.started = now
        self.until = now + timedelta(minutes=min(int(minutes), MAX_MINUTES)) if minutes else None
        self.reason = reason.strip()[:100]
        self._schedule()
        await self._async_changed()

    async def async_extend(self, minutes: int) -> None:
        """More time for a timed maintenance (from its end, or from now once it has ended)."""
        if not self.is_on:
            await self.async_start(minutes, self.reason)
            return
        if self.until is not None:
            self.until = min(self.until + timedelta(minutes=minutes), dt_util.utcnow() + timedelta(minutes=MAX_MINUTES))
            self._schedule()
            await self._async_changed()

    async def async_stop(self) -> None:
        self.started = self.until = None
        self.reason = ""
        self._cancel()
        await self._async_changed()

    def async_unload(self) -> None:
        self._cancel()

    def _cancel(self) -> None:
        if self._unsub is not None:
            self._unsub()
            self._unsub = None

    def _schedule(self) -> None:
        self._cancel()
        if self.until is not None:
            self._unsub = async_track_point_in_utc_time(self.hass, self._ended, self.until)

    @callback
    def _ended(self, _now: datetime) -> None:
        self._unsub = None
        self.hass.async_create_task(self.async_stop(), f"{DOMAIN} maintenance ended")

    async def _async_changed(self) -> None:
        await self._store.async_save(
            {
                "started": self.started.isoformat() if self.started else None,
                "until": self.until.isoformat() if self.until else None,
                "reason": self.reason,
            }
        )
        async_dispatcher_send(self.hass, SIGNAL_CHANGED)


def get(hass: HomeAssistant) -> Maintenance | None:
    return hass.data.get(DOMAIN, {}).get(DATA_KEY)


def active(hass: HomeAssistant) -> bool:
    """True while the maintenance mode is on: no notification, no reload, no purge."""
    maintenance = get(hass)
    return maintenance is not None and maintenance.is_on


async def async_setup(hass: HomeAssistant) -> Maintenance:
    """The maintenance mode, loaded once per run (kept across reloads of the entry)."""
    data = hass.data.setdefault(DOMAIN, {})
    if (maintenance := data.get(DATA_KEY)) is None:
        maintenance = Maintenance(hass)
        await maintenance.async_load()
        data[DATA_KEY] = maintenance

        @callback
        def _stop(_event: Event) -> None:
            # Its end is saved: scheduled again at the next start
            maintenance.async_unload()

        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _stop)
    return maintenance


async def async_remove(hass: HomeAssistant) -> None:
    """Forget it, with the integration removed."""
    if (maintenance := hass.data.get(DOMAIN, {}).pop(DATA_KEY, None)) is not None:
        maintenance.async_unload()
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_remove()

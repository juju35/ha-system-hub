"""Maintenance mode: System Hub's notifications, the Sentinel's reloads and power cycles and the night's purge paused
for a while (works, a migration), until a time or until turned off.

Kept across restarts (a migration often restarts Home Assistant), it ends by itself at its end time. The modules ask
`active(hass)` before notifying or acting; the switch, the actions and the panel turn it on or off.

It can also pause automations for its duration, picked by label, area or one by one: only those on at the start are
turned off (without stopping a run in progress), and at the end only those still off are turned on again, so an
automation someone turned back on, or one that was already off, is left as it is. The list is kept across restarts, and
a maintenance that ended while Home Assistant was stopped turns them on again once it has started.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.const import EVENT_HOMEASSISTANT_STOP, STATE_OFF, STATE_ON
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.start import async_at_started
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
# What may be paused: labels, areas, automations named one by one
TARGET_KEYS: Final = ("labels", "areas", "entity_ids")
MAX_PAUSED: Final = 500

_LOGGER = logging.getLogger(__name__)


def automations_for(hass: HomeAssistant, target: dict[str, list[str]]) -> list[str]:
    """The automations a target names: their label, their area (or their device's), or their entity id."""
    labels, areas, ids = (set(target.get(key) or ()) for key in TARGET_KEYS)
    if not (labels or areas or ids):
        return []
    devices = dr.async_get(hass)
    found = set()
    for entry in er.async_get(hass).entities.values():
        if entry.domain != "automation":
            continue
        area = entry.area_id
        if area is None and entry.device_id and (device := devices.async_get(entry.device_id)):
            area = device.area_id
        if entry.entity_id in ids or labels.intersection(entry.labels) or (area and area in areas):
            found.add(entry.entity_id)
    # Automations without a registry entry (no id in YAML) can only be named one by one
    found.update(i for i in ids if i.startswith("automation.") and hass.states.get(i) is not None)
    return sorted(found)


class Maintenance:
    """The maintenance mode: since when, until when (None: until turned off), why."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.started: datetime | None = None
        self.until: datetime | None = None
        self.reason: str = ""
        self.target: dict[str, list[str]] = {}
        # The automations this maintenance turned off, and only those: turned on again at its end
        self.paused: list[str] = []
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
            "target": self.target if self.is_on else {},
            "paused": list(self.paused) if self.is_on else [],
        }

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        started = dt_util.parse_datetime(data.get("started") or "")
        until = dt_util.parse_datetime(data.get("until") or "")
        paused = [str(i) for i in data.get("paused") or [] if str(i).startswith("automation.")][:MAX_PAUSED]
        if started is None or (until is not None and until <= dt_util.utcnow()):
            if paused:
                # Ended while Home Assistant was stopped: its automations come back once they are loaded
                self.paused = paused
                async_at_started(self.hass, self._resume_after_start)
            return
        self.started, self.until, self.reason = started, until, str(data.get("reason") or "")
        self.target = {k: [str(v) for v in (data.get("target") or {}).get(k) or []] for k in TARGET_KEYS}
        self.paused = paused
        self._schedule()

    async def _resume_after_start(self, _hass: HomeAssistant) -> None:
        await self._async_resume()
        await self._async_changed()

    async def async_start(
        self, minutes: int | None = None, reason: str = "", target: dict[str, list[str]] | None = None
    ) -> None:
        """On now, for `minutes` (None: until turned off); turned on again, it starts over with the new duration.

        With a target, the automations it names that are on are turned off until the end; started again, the ones
        already paused stay paused and the new ones join them."""
        now = dt_util.utcnow()
        self.started = now
        self.until = now + timedelta(minutes=min(int(minutes), MAX_MINUTES)) if minutes else None
        self.reason = reason.strip()[:100]
        if target:
            self.target = {k: sorted(set(self.target.get(k, [])) | set(target.get(k) or [])) for k in TARGET_KEYS}
            await self._async_pause(automations_for(self.hass, target))
        self._schedule()
        await self._async_changed()

    async def _async_pause(self, automations: list[str]) -> None:
        on = [i for i in automations if (s := self.hass.states.get(i)) and s.state == STATE_ON and i not in self.paused]
        on = on[: max(0, MAX_PAUSED - len(self.paused))]
        if not on:
            return
        try:
            await self.hass.services.async_call(
                "automation", "turn_off", {"entity_id": on, "stop_actions": False}, blocking=True
            )
        except Exception:  # noqa: BLE001 - a part turned off: those are kept to be turned on again, the rest said
            done = [i for i in on if (s := self.hass.states.get(i)) and s.state == STATE_OFF]
            _LOGGER.warning("Could not pause every automation for the maintenance: %s", sorted(set(on) - set(done)))
            on = done
        self.paused += on

    async def _async_resume(self) -> None:
        """Turn on again what it turned off and is still off; the rest (turned on by someone, removed) is left."""
        off = [i for i in self.paused if (s := self.hass.states.get(i)) and s.state == STATE_OFF]
        self.paused = []
        if not off:
            return
        try:
            await self.hass.services.async_call("automation", "turn_on", {"entity_id": off}, blocking=True)
        except Exception:  # noqa: BLE001 - the maintenance must end even when an automation can't be turned on
            _LOGGER.warning("Could not turn on again the automations paused for the maintenance: %s", off)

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
        self.target = {}
        self._cancel()
        await self._async_resume()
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
                "target": self.target,
                "paused": self.paused,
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

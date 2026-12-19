"""State storms: the entities that change state far faster than usual, caught live.

One listener counts every state change in the bus's own filter: a dictionary increment per change, the filter always
says no, so no job is ever scheduled for it and nothing is written. Every minute the counts go into a window of the
last minutes; an entity is a storm once it changed at least the rate set per minute on average over that window (60 a
minute by default: once a second, far beyond a sensor's usual pace; 0 turns it off), once the window is full. It
stays one until its average falls under half that rate, so that it does not flap at the edge. Nothing is excluded
from the recorder: the Database tab links to its advised configuration.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

CONF_STORM_RATE: Final = "storm_rate"
DEFAULT_STORM_RATE: Final = 60
MAX_STORM_RATE: Final = 6000
# Minutes averaged
WINDOW: Final = 5
# Listed at most
TOP: Final = 25


class StormWatcher:
    """Counts the state changes per entity and lists the storms of the last minutes."""

    def __init__(self, hass: HomeAssistant, rate: int) -> None:
        self.hass = hass
        self.rate = max(0, min(MAX_STORM_RATE, int(rate)))
        self._current: dict[str, int] = {}
        self._window: deque[dict[str, int]] = deque(maxlen=WINDOW)
        # Entity → since when it is a storm
        self.storms: dict[str, datetime] = {}
        self._unsubs: list[CALLBACK_TYPE] = []

    @property
    def enabled(self) -> bool:
        return self.rate > 0

    @callback
    def _count(self, data: EventStateChangedData) -> bool:
        entity_id = data["entity_id"]
        self._current[entity_id] = self._current.get(entity_id, 0) + 1
        return False

    @callback
    def _never(self, _event: Event[EventStateChangedData]) -> None:
        """Never called: the filter always says no."""

    @callback
    def async_start(self) -> None:
        if not self.enabled or self._unsubs:
            return
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._never, event_filter=self._count))
        self._unsubs.append(async_track_time_interval(self.hass, self._tick, timedelta(minutes=1)))

    @callback
    def async_stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()
        self._current.clear()
        self._window.clear()
        self.storms.clear()

    def averages(self) -> dict[str, float]:
        """Changes per minute of each entity over the minutes counted so far."""
        if not self._window:
            return {}
        totals: dict[str, int] = {}
        for minute in self._window:
            for entity_id, n in minute.items():
                totals[entity_id] = totals.get(entity_id, 0) + n
        return {e: n / len(self._window) for e, n in totals.items()}

    @callback
    def _tick(self, now: datetime) -> None:
        self._window.append(self._current)
        self._current = {}
        averages = self.averages()
        # Not before the window is full: a burst right after a start is not a storm
        full = len(self._window) == WINDOW
        for entity_id, rate in averages.items():
            if full and rate >= self.rate and entity_id not in self.storms:
                self.storms[entity_id] = now
        for entity_id in list(self.storms):
            if averages.get(entity_id, 0) < self.rate / 2:
                del self.storms[entity_id]

    def state(self) -> dict[str, Any]:
        """The storms, the fastest first, with their pace, integration and device, for the Database tab."""
        averages = self.averages()
        entities = er.async_get(self.hass)
        devices = dr.async_get(self.hass)
        rows = []
        for entity_id, since in self.storms.items():
            entry = entities.async_get(entity_id)
            device = devices.async_get(entry.device_id) if entry and entry.device_id else None
            state = self.hass.states.get(entity_id)
            rows.append(
                {
                    "entity_id": entity_id,
                    "name": state.name if state else entity_id,
                    "integration": entry.platform if entry else None,
                    "device_id": device.id if device else None,
                    "device": (device.name_by_user or device.name) if device else None,
                    "per_minute": round(averages.get(entity_id, 0), 1),
                    "since": since.isoformat(),
                }
            )
        rows.sort(key=lambda r: -r["per_minute"])
        return {
            "rate": self.rate,
            "minutes": len(self._window),
            "window": WINDOW,
            "storms": rows[:TOP],
            "total": len(rows),
            "checked_at": dt_util.utcnow().isoformat(),
        }

"""Health events (5.0.0): one `system_hub_health` event per change of health, for automations, without a storm.

Kinds (`kind` in the event data):

- `stale`: an integration or a device confirmed down by the Sentinel (its grace period over);
- `flapping`: the same one down again and again (3 times within an hour), sent instead of `stale`;
- `recovered`: back after an outage, or reloaded by the Sentinel;
- `integration_failed`: a reload or a power cycle by the Sentinel that failed, or the Sentinel giving up;
- `repair`: a new repair raised in Home Assistant;
- `update`: a new update available.

Each kind has its limits: a delay before the same kind from the same source (an integration, a device, an entity) is
sent again, and a maximum per hour for the kind. What the limits hold back is counted, not sent. A recovery always
passes (no limit), so an automation never misses the end of an outage. A maintenance holds everything back. Nothing
leaves Home Assistant: the automations decide what to do.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.const import EVENT_STATE_CHANGED, STATE_ON
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from . import alerts
from . import maintenance as maintenance_module
from .const import DOMAIN
from .marketplace.ignored import is_ignored
from .watchdog.const import EVENT_OUTAGE

EVENT_HEALTH: Final = f"{DOMAIN}_health"
DATA_KEY: Final = "health_events"

STALE: Final = "stale"
FLAPPING: Final = "flapping"
RECOVERED: Final = "recovered"
INTEGRATION_FAILED: Final = "integration_failed"
REPAIR: Final = "repair"
UPDATE: Final = "update"
# Kind → (delay between two from the same source, maximum per hour); None: always sent
LIMITS: Final[dict[str, tuple[timedelta, int] | None]] = {
    STALE: (timedelta(minutes=15), 10),
    FLAPPING: (timedelta(minutes=30), 4),
    RECOVERED: None,
    INTEGRATION_FAILED: (timedelta(minutes=15), 10),
    REPAIR: (timedelta(hours=1), 6),
    UPDATE: (timedelta(hours=1), 6),
}
KINDS: Final = tuple(LIMITS)
# Down this many times within the window: flapping
FLAP_COUNT: Final = 3
FLAP_WINDOW: Final = timedelta(hours=1)
DAY: Final = timedelta(days=1)
# The sources remembered for the delays and the flapping (the oldest forgotten first)
MAX_SOURCES: Final = 2000


class HealthEvents:
    """Sends the events within their limits and counts what was sent and held over 24 h."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._last: dict[tuple[str, str], datetime] = {}
        self._hour: dict[str, deque[datetime]] = {kind: deque() for kind in KINDS}
        self._sent: dict[str, deque[datetime]] = {kind: deque() for kind in KINDS}
        self._held: dict[str, deque[datetime]] = {kind: deque() for kind in KINDS}
        self._downs: dict[str, deque[datetime]] = {}
        self._last_sent: dict[str, datetime] = {}
        self._unsubs: list[CALLBACK_TYPE] = []

    @callback
    def async_start(self) -> None:
        bus = self.hass.bus
        self._unsubs = [
            bus.async_listen(EVENT_OUTAGE, self._outage),
            bus.async_listen(alerts.EVENT_ALERT, self._alert),
            bus.async_listen(ir.EVENT_REPAIRS_ISSUE_REGISTRY_UPDATED, self._repair),
            bus.async_listen(EVENT_STATE_CHANGED, self._update, event_filter=self._update_wanted),
        ]

    @callback
    def _update_wanted(self, data: Any) -> bool:
        """An update that becomes available, unless it is ignored (its new version is about to be skipped)."""
        return _update_filter(data) and not is_ignored(self.hass, data["entity_id"])

    @callback
    def async_stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    @staticmethod
    def _trim(queue: deque[datetime], since: datetime) -> deque[datetime]:
        while queue and queue[0] < since:
            queue.popleft()
        return queue

    @callback
    def send(self, kind: str, source: str, data: dict[str, Any]) -> bool:
        """The event, unless a maintenance or a limit holds it back (then counted as held)."""
        now = dt_util.utcnow()
        limit = LIMITS[kind]
        held = maintenance_module.active(self.hass)
        if not held and limit is not None:
            delay, per_hour = limit
            last = self._last.get((kind, source))
            hour = self._trim(self._hour[kind], now - timedelta(hours=1))
            held = (last is not None and now - last < delay) or len(hour) >= per_hour
        if held:
            self._held[kind].append(now)
            return False
        if limit is not None:
            self._last[(kind, source)] = now
            self._hour[kind].append(now)
            if len(self._last) > MAX_SOURCES:
                self._last.pop(next(iter(self._last)))
        self._sent[kind].append(now)
        self._last_sent[kind] = now
        self.hass.bus.async_fire(EVENT_HEALTH, {"kind": kind, "source": source, **data})
        return True

    @callback
    def _outage(self, event: Event) -> None:
        data = dict(event.data)
        state = data.pop("state", None)
        source = str(data.get("entry_id") or data.get("device_id") or data.get("id") or data.get("title") or "")
        if state == "ended":
            self.send(RECOVERED, source, {**data, "from": "outage"})
            return
        if state != "started":
            return
        now = dt_util.utcnow()
        downs = self._trim(self._downs.setdefault(source, deque()), now - FLAP_WINDOW)
        downs.append(now)
        if len(self._downs) > MAX_SOURCES:
            self._downs.pop(next(iter(self._downs)))
        self.send(FLAPPING if len(downs) >= FLAP_COUNT else STALE, source, {**data, "downs": len(downs)})

    @callback
    def _alert(self, event: Event) -> None:
        kind = event.data.get("kind")
        if kind not in {"watchdog_recovered", "watchdog_failed", "watchdog_gave_up"}:
            return
        data = {k: event.data.get(k) for k in ("title", "message", "subject", "domain", "event", "attempt")}
        source = str(event.data.get("domain") or event.data.get("subject") or "")
        self.send(
            RECOVERED if kind == "watchdog_recovered" else INTEGRATION_FAILED, source, {**data, "from": "sentinel"}
        )

    @callback
    def _repair(self, event: Event) -> None:
        if event.data.get("action") != "create":
            return
        domain, issue_id = str(event.data.get("domain") or ""), str(event.data.get("issue_id") or "")
        self.send(REPAIR, f"{domain}.{issue_id}", {"domain": domain, "issue_id": issue_id})

    @callback
    def _update(self, event: Event) -> None:
        new = event.data["new_state"]
        attributes = new.attributes
        self.send(
            UPDATE,
            new.entity_id,
            {
                "entity_id": new.entity_id,
                "title": attributes.get("title") or attributes.get("friendly_name"),
                "installed": attributes.get("installed_version"),
                "latest": attributes.get("latest_version"),
            },
        )

    def catalogue(self) -> dict[str, Any]:
        """Every kind with its limits, what was sent and held over 24 h, and when it was last sent."""
        since = dt_util.utcnow() - DAY
        kinds = []
        for kind in KINDS:
            limit = LIMITS[kind]
            last = self._last_sent.get(kind)
            kinds.append(
                {
                    "kind": kind,
                    "delay": int(limit[0].total_seconds() // 60) if limit else None,
                    "per_hour": limit[1] if limit else None,
                    "sent": len(self._trim(self._sent[kind], since)),
                    "held": len(self._trim(self._held[kind], since)),
                    "last": last.isoformat() if last and last >= since else None,
                }
            )
        return {"event": EVENT_HEALTH, "kinds": kinds, "held": sum(k["held"] for k in kinds)}


@callback
def _update_filter(data: Any) -> bool:
    """An update entity that becomes available (off → on), not one that is already on."""
    new, old = data.get("new_state"), data.get("old_state")
    return (
        new is not None
        and new.domain == "update"
        and new.state == STATE_ON
        and old is not None
        and old.state not in (STATE_ON, "unavailable", "unknown")
    )


def get(hass: HomeAssistant) -> HealthEvents | None:
    return hass.data.get(DOMAIN, {}).get(DATA_KEY)


@callback
def async_setup(hass: HomeAssistant) -> HealthEvents:
    """Once per run, kept across reloads of the entry (its counts with it)."""
    data = hass.data.setdefault(DOMAIN, {})
    if (events := data.get(DATA_KEY)) is None:
        events = data[DATA_KEY] = HealthEvents(hass)
        events.async_start()
    return events


def async_remove(hass: HomeAssistant) -> None:
    if (events := hass.data.get(DOMAIN, {}).pop(DATA_KEY, None)) is not None:
        events.async_stop()

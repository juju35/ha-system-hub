"""Quiet hours (5.1.0): the alerts sent to the phone wait until the end of the window, then go as one message.

Only the mobile channel waits: a persistent notification makes no sound, and the `system_hub_alert` event is fired at
once (with `quiet: true`) so an automation decides for itself. The newest alert of a subject replaces the older one
(a container down then back leaves only "back"), at most MAX_HELD are kept, and they survive a restart. What someone
asks for (a battery check now, the weekly report) is never held. Errors can be let through.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import Any, Final

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from . import alerts
from .const import DOMAIN
from .notify import async_send_notify

CONF_QUIET_HOURS: Final = "quiet_hours"
CONF_ENABLED: Final = "enabled"
CONF_START: Final = "start"
CONF_END: Final = "end"
CONF_ERRORS: Final = "errors_through"
DEFAULT_START: Final = "22:00:00"
DEFAULT_END: Final = "07:00:00"
MAX_HELD: Final = 50
CHECK_EVERY: Final = timedelta(minutes=1)
DATA_KEY: Final = f"{DOMAIN}_quiet_hours"
STORAGE_KEY: Final = f"{DOMAIN}.quiet_hours"
STORAGE_VERSION: Final = 1


def settings(raw: Any) -> dict[str, Any]:
    """The window as saved, off and 22:00 → 07:00 when nothing is."""
    raw = raw if isinstance(raw, dict) else {}

    def at(key: str, default: str) -> str:
        parsed = dt_util.parse_time(str(raw.get(key) or default)) or dt_util.parse_time(default)
        return parsed.strftime("%H:%M:%S")

    return {
        CONF_ENABLED: bool(raw.get(CONF_ENABLED, False)),
        CONF_START: at(CONF_START, DEFAULT_START),
        CONF_END: at(CONF_END, DEFAULT_END),
        CONF_ERRORS: bool(raw.get(CONF_ERRORS, False)),
    }


def inside(now: time, start: time, end: time) -> bool:
    """Whether a time of day is in the window; one that crosses midnight (22:00 → 07:00) included."""
    if start == end:
        return False
    return start <= now < end if start < end else now >= start or now < end


def _options(hass: HomeAssistant) -> dict[str, Any]:
    entries = hass.config_entries.async_entries(DOMAIN)
    return settings(entries[0].options.get(CONF_QUIET_HOURS)) if entries else settings(None)


def active(hass: HomeAssistant, now: datetime | None = None) -> bool:
    """Whether the quiet hours are on now (local time of Home Assistant)."""
    chosen = _options(hass)
    if not chosen[CONF_ENABLED]:
        return False
    local = dt_util.as_local(now or dt_util.utcnow()).time()
    return inside(local, dt_util.parse_time(chosen[CONF_START]), dt_util.parse_time(chosen[CONF_END]))


def holds(hass: HomeAssistant, kind: str) -> bool:
    """Whether this kind of alert would wait now: quiet hours on, and not an error let through."""
    if not active(hass):
        return False
    return not (_options(hass)[CONF_ERRORS] and alerts.ALERTS[kind][1] == "error")


def _is_error(kind: Any) -> bool:
    return kind in alerts.ALERTS and alerts.ALERTS[kind][1] == "error"


class QuietHours:
    """The alerts held, sent as one message per set of notify actions when the window ends."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.held: list[dict[str, Any]] = []
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._unsub: Any = None

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.held = [h for h in data.get("held", []) if isinstance(h, dict) and h.get("services")]

    @callback
    def async_start(self) -> None:
        self._unsub = async_track_time_interval(self.hass, self._async_tick, CHECK_EVERY)

    @callback
    def async_unload(self) -> None:
        if self._unsub is not None:
            self._unsub()
            self._unsub = None

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"held": self.held}, 1)

    async def _async_tick(self, _now: datetime) -> None:
        if self.held and not active(self.hass):
            await self.async_flush()

    def hold(self, kind: str, services: list[str], title: str, message: str, subject: str | None) -> None:
        module = alerts.ALERTS[kind][0]
        key = f"{module}:{subject if subject is not None else kind}"
        services = list(services)
        same = [h for h in self.held if h.get("key") == key and h.get("services") == services]
        # How many times this same alert came (a container down then back is one "back", not two)
        count = sum(int(h.get("count", 1)) for h in same if h.get("kind") == kind) + 1
        self.held = [h for h in self.held if h not in same]
        self.held.append(
            {
                "key": key,
                "kind": kind,
                "services": services,
                "title": title,
                "message": message,
                "count": count,
                "at": dt_util.utcnow().isoformat(),
            }
        )
        # Full: the oldest that isn't an error goes first, so a burst of warnings can't push out a container down
        while len(self.held) > MAX_HELD:
            drop = next((h for h in self.held if not _is_error(h.get("kind"))), self.held[0])
            self.held.remove(drop)
        self._save()

    async def async_flush(self) -> None:
        """Send what waited: one message per set of notify actions, the alerts in the order they came."""
        held, self.held = self.held, []
        self._save()
        if not held:
            return
        strings = await async_get_translations(self.hass, self.hass.config.language, "common", [DOMAIN])
        title = strings.get(
            f"component.{DOMAIN}.common.quiet_digest_title", "System Hub: alerts held during the quiet hours ({count})"
        )
        groups: dict[tuple[str, ...], list[dict[str, Any]]] = {}
        for item in held:
            groups.setdefault(tuple(item["services"]), []).append(item)
        for services, items in groups.items():
            lines = []
            for item in items:
                at = dt_util.parse_datetime(item.get("at") or "")
                stamp = dt_util.as_local(at).strftime("%H:%M") if at else ""
                times = int(item.get("count", 1))
                repeat = f" (×{times})" if times > 1 else ""
                lines.append(f"{stamp} · {item['title']}: {item['message']}{repeat}".strip(" ·"))
            try:
                heading = title.format(count=len(items))
            except (KeyError, IndexError, ValueError):
                heading = title
            await async_send_notify(self.hass, list(services), heading, "\n".join(lines))


def get(hass: HomeAssistant) -> QuietHours | None:
    return hass.data.get(DOMAIN, {}).get(DATA_KEY)


async def async_setup(hass: HomeAssistant) -> QuietHours:
    """Loaded once per run (kept across reloads of the entry, so nothing held is lost to a reload)."""
    data = hass.data.setdefault(DOMAIN, {})
    if (quiet := data.get(DATA_KEY)) is None:
        quiet = QuietHours(hass)
        await quiet.async_load()
        quiet.async_start()
        data[DATA_KEY] = quiet

        @callback
        def _stop(_event: Event) -> None:
            quiet.async_unload()

        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _stop)
    return quiet


async def async_remove(hass: HomeAssistant) -> None:
    if (quiet := hass.data.get(DOMAIN, {}).pop(DATA_KEY, None)) is not None:
        quiet.async_unload()
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_remove()


async def async_mobile(
    hass: HomeAssistant, kind: str, services: list[str], title: str, message: str, subject: str | None = None
) -> None:
    """An alert for the notify actions: sent now, held during the quiet hours, or nothing if its channel is off."""
    if not services or not alerts.wants(hass, kind, alerts.MOBILE):
        return
    if holds(hass, kind) and (quiet := get(hass)) is not None:
        quiet.hold(kind, services, title, message, subject)
        return
    await async_send_notify(hass, services, title, message)

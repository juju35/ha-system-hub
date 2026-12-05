"""Startup module: how long Home Assistant takes to start, and the integrations that slow it down.

At each start of Home Assistant, once it has started, the time since its process started and the setup time of each
integration (Home Assistant's own timings, as on Settings → System → Repairs → Integration startup times) are kept,
the last few starts. The tab compares the last start with the median of the ones before, as a whole and for each
integration, to point at the one a change (an update) made slower.
"""

from __future__ import annotations

import os
import statistics
import time
from typing import Any, Final

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import CoreState, Event, HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.setup import async_get_setup_timings
from homeassistant.util import dt as dt_util

from .const import DOMAIN

STORAGE_KEY: Final = f"{DOMAIN}.startup"
STORAGE_VERSION: Final = 1
DATA_KEY: Final = "startup"
# The starts kept, and the integrations kept per start (the slowest)
MAX_RUNS: Final = 10
MAX_TIMINGS: Final = 60
# The integrations shown, the slowest first
SHOWN: Final = 15
# An integration this much slower than its median (and by this share) is pointed at: the module's settings
CONF_SLOWER_SECONDS: Final = "slower_seconds"
CONF_SLOWER_PERCENT: Final = "slower_percent"
SLOWER_SECONDS: Final = 1.0
SLOWER_PERCENT: Final = 30


def settings(options: Any) -> dict[str, Any]:
    """The module's thresholds, with their defaults (1 s and 30 % over the usual)."""
    options = options if isinstance(options, dict) else {}
    try:
        seconds = min(max(float(options.get(CONF_SLOWER_SECONDS, SLOWER_SECONDS)), 0.1), 600.0)
    except (TypeError, ValueError):
        seconds = SLOWER_SECONDS
    try:
        percent = min(max(int(options.get(CONF_SLOWER_PERCENT, SLOWER_PERCENT)), 0), 1000)
    except (TypeError, ValueError):
        percent = SLOWER_PERCENT
    return {CONF_SLOWER_SECONDS: seconds, CONF_SLOWER_PERCENT: percent}


def process_started() -> float | None:
    """When this process started (Unix time), from /proc; None where it can't be read (not Linux)."""
    try:
        with open("/proc/stat", encoding="ascii") as stat:
            boot = next(float(line.split()[1]) for line in stat if line.startswith("btime "))
        with open("/proc/self/stat", encoding="ascii") as own:
            # The fields after the command name (which may hold spaces, in brackets): starttime is the 22nd field
            fields = own.read().rsplit(")", 1)[1].split()
        return boot + int(fields[19]) / os.sysconf("SC_CLK_TCK")
    except (OSError, StopIteration, IndexError, ValueError):
        return None


def median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def summary(runs: list[dict[str, Any]], options: Any = None, acknowledged: str | None = None) -> dict[str, Any]:
    """What the tab shows: the starts (oldest first), the last one against the median of the others, and the
    integrations of the last start, the slowest first, each against its own median. A last start acknowledged
    points at nothing more, until the next one."""
    chosen = settings(options)
    acked = bool(runs) and acknowledged is not None and acknowledged == runs[-1]["at"]
    seconds_over, share_over = chosen[CONF_SLOWER_SECONDS], chosen[CONF_SLOWER_PERCENT] / 100
    last = runs[-1] if runs else None
    before = runs[:-1]
    durations = [r["duration"] for r in before if r.get("duration") is not None]
    base = median(durations)
    integrations = []
    slower = []
    if last is not None:
        for domain, seconds in sorted(last.get("timings", {}).items(), key=lambda item: -item[1])[:SHOWN]:
            previous = median([r["timings"][domain] for r in before if domain in r.get("timings", {})])
            delta = None if previous is None else seconds - previous
            item = {"domain": domain, "seconds": round(seconds, 2), "median": None, "delta": None, "slower": False}
            if previous is not None and delta is not None:
                item |= {"median": round(previous, 2), "delta": round(delta, 2)}
                item["slower"] = delta >= seconds_over and delta >= previous * share_over
            if item["slower"]:
                slower.append(domain)
            integrations.append(item)
    return {
        "runs": [{"at": r["at"], "duration": r.get("duration"), "version": r.get("version")} for r in runs],
        "last": None
        if last is None
        else {"at": last["at"], "duration": last.get("duration"), "version": last.get("version")},
        "median": None if base is None else round(base, 1),
        "delta": None
        if base is None or last is None or last.get("duration") is None
        else round(last["duration"] - base, 1),
        "integrations": integrations,
        "slower": [] if acked else slower,
        # Slower integrations acknowledged: still listed, no longer a warning
        "acknowledged": slower if acked else [],
        **chosen,
    }


class StartupTracker:
    """The last starts of Home Assistant: kept once Home Assistant has started."""

    def __init__(self, hass: HomeAssistant, options: Any = None) -> None:
        self.hass = hass
        self.options = settings(options)
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.runs: list[dict[str, Any]] = []
        # The start whose slower integrations were acknowledged (its time)
        self.acknowledged: str | None = None
        self._unsub: Any = None

    async def async_start(self) -> None:
        stored = await self._store.async_load() or {}
        self.runs = list(stored.get("runs") or [])
        self.acknowledged = stored.get("acknowledged")
        data = self.hass.data.setdefault(DOMAIN, {})
        if data.get(DATA_KEY):
            # This start is already kept (the entry reloaded)
            return
        data[DATA_KEY] = True
        if self.hass.state is CoreState.running:
            # Set up after the start (turned on, or the integration added now): its timings, without its duration
            await self._async_record(None)
            return

        @callback
        def _started(_event: Event) -> None:
            self._unsub = None
            self.hass.async_create_task(self._async_record(time.time()), f"{DOMAIN} startup")

        self._unsub = self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _started)

    @callback
    def async_stop(self) -> None:
        """Unloaded before Home Assistant has started: the next tracker (the entry reloaded) waits for it instead."""
        if self._unsub is not None:
            self._unsub()
            self._unsub = None
            self.hass.data.get(DOMAIN, {}).pop(DATA_KEY, None)

    async def _async_record(self, now: float | None) -> None:
        started = await self.hass.async_add_executor_job(process_started)
        timings = async_get_setup_timings(self.hass)
        slowest = dict(sorted(timings.items(), key=lambda item: -item[1])[:MAX_TIMINGS])
        run = {
            "at": dt_util.utcnow().isoformat(),
            "duration": round(now - started, 1) if now is not None and started is not None and now > started else None,
            "version": HA_VERSION,
            "timings": {domain: round(seconds, 3) for domain, seconds in slowest.items()},
        }
        self.runs = [*self.runs, run][-MAX_RUNS:]
        await self._async_save()

    async def async_acknowledge(self) -> None:
        """The last start's slower integrations seen: no warning until the next start."""
        if self.runs:
            self.acknowledged = self.runs[-1]["at"]
            await self._async_save()

    async def _async_save(self) -> None:
        await self._store.async_save({"runs": self.runs, "acknowledged": self.acknowledged})

    def state(self) -> dict[str, Any]:
        return summary(self.runs, self.options, self.acknowledged)


async def async_remove(hass: HomeAssistant) -> None:
    # Added back without a restart: today's start is recorded again
    hass.data.get(DOMAIN, {}).pop(DATA_KEY, None)
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_remove()

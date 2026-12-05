"""Disk forecast (System tab): when the disk will be full at the pace of the last 30 days, and what grows the most.

The pace comes from the long-term statistics Home Assistant keeps of the System Monitor's disk use sensors (a mean per
day): a straight line through the last 30 days gives the points a day and the day the disk would be full. What grows
is measured by System Hub itself: once a day, the size of the folders that usually fill a disk (local backups, media,
the database, the logs, the Purge module's folders), kept for 35 days, compared with a week before.
"""

from __future__ import annotations

import glob
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Final

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY: Final = f"{DOMAIN}.forecast"
STORAGE_VERSION: Final = 1
DAYS: Final = 30
KEEP_DAYS: Final = 35
# Under these many days the Status tab warns (orange), then calls it a problem (red)
WARN_DAYS: Final = 30
BAD_DAYS: Final = 7
# Read again at most once an hour (a mean per day)
CACHE_SECONDS: Final = 3600
# The folders measured, and a cap on the files counted in one folder (a huge media library is left part counted)
FOLDERS: Final = (("backups", "/backup"), ("media", "/media"), ("share", "/share"))
MAX_FILES: Final = 200_000
# Measured at night, and a while after a start when today is not measured yet; the disks' pace read a little after a
# start (for the Status tab and the weekly report, before the System tab is opened)
RUN_AT: Final = {"hour": 3, "minute": 47, "second": 0}
FIRST_DELAY: Final = 600
DISKS_DELAY: Final = 120


def slope(points: list[tuple[float, float]]) -> float | None:
    """The slope of the straight line through the points (least squares); None with fewer than 7 days."""
    if len(points) < 7:
        return None
    n = len(points)
    mean_x = sum(x for x, _ in points) / n
    mean_y = sum(y for _, y in points) / n
    spread = sum((x - mean_x) ** 2 for x, _ in points)
    if spread == 0:
        return None
    return sum((x - mean_x) * (y - mean_y) for x, y in points) / spread


def projection(points: list[tuple[float, float]], current: float | None, today: datetime) -> dict[str, Any]:
    """Points a day, days left and the day the disk would be full (none when it does not grow)."""
    per_day = slope(points)
    result: dict[str, Any] = {"per_week": None, "days": None, "full": None, "tone": "good"}
    if per_day is None or current is None:
        result["tone"] = None
        return result
    result["per_week"] = round(per_day * 7, 2)
    if per_day <= 0.001:
        return result
    days = max(0.0, (100 - current) / per_day)
    result["days"] = round(days)
    result["full"] = (today + timedelta(days=days)).date().isoformat()
    result["tone"] = "bad" if days < BAD_DAYS else "warn" if days < WARN_DAYS else "good"
    return result


def folder_size(path: str, device: int | None = None) -> tuple[int, bool]:
    """The size of the files under a folder (links not followed, never into another file system: a network share
    mounted under /media is left alone), and whether it stopped at MAX_FILES. Blocking."""
    total = files = 0
    stack = [path]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for entry in entries:
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            if device is not None and info.st_dev != device:
                continue
            if entry.is_dir(follow_symlinks=False):
                stack.append(entry.path)
                continue
            total += info.st_size
            files += 1
            if files >= MAX_FILES:
                return total, True
    return total, False


def measure(config_dir: str, extra: list[str]) -> dict[str, int]:
    """The size of each folder followed that exists here. Blocking."""
    sizes: dict[str, int] = {}
    device = os.stat(config_dir).st_dev
    for key, path in FOLDERS:
        # Only on the disk of the configuration (the disk forecast's): a NAS mounted there is never walked
        if os.path.isdir(path) and os.stat(path).st_dev == device:
            sizes[key] = folder_size(path, device)[0]
    database = sum(os.path.getsize(p) for p in glob.glob(os.path.join(config_dir, "home-assistant_v2.db*")))
    if database:
        sizes["database"] = database
    logs = sum(os.path.getsize(p) for p in glob.glob(os.path.join(config_dir, "home-assistant.log*")))
    if logs:
        sizes["logs"] = logs
    for directory in extra:
        path = Path(config_dir, directory)
        if path.is_dir():
            sizes[f"folder:{directory}"] = folder_size(str(path), device)[0]
    return sizes


def growth(snapshots: dict[str, dict[str, int]]) -> list[dict[str, Any]]:
    """Each folder's size now and its growth a week (from the oldest measure of the last 30 days), the most first."""
    days = sorted(snapshots)
    if not days:
        return []
    last_day = days[-1]
    latest = snapshots[last_day]
    found = []
    for key, size in latest.items():
        older = [d for d in days[:-1] if key in snapshots[d]]
        weekly = None
        if older:
            first = older[0]
            span = (datetime.fromisoformat(last_day) - datetime.fromisoformat(first)).days
            if span >= 1:
                weekly = round((size - snapshots[first][key]) / span * 7)
        found.append({"key": key, "size": size, "weekly": weekly})
    return sorted(found, key=lambda f: -(f["weekly"] or 0))


class DiskForecast:
    """The disk's pace and the folders' sizes; measured once a day, read by the System tab."""

    def __init__(self, hass: HomeAssistant, folders: list[str]) -> None:
        self.hass = hass
        self.folders = folders
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.snapshots: dict[str, dict[str, int]] = {}
        self._cache: tuple[float, list[dict[str, Any]]] | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._stop_unsub: CALLBACK_TYPE | None = None
        self._measuring = False

    async def async_start(self) -> None:
        self.snapshots = dict((await self._store.async_load() or {}).get("snapshots") or {})
        self._unsubs.append(async_track_time_change(self.hass, self._tick, **RUN_AT))
        if dt_util.now().date().isoformat() not in self.snapshots:
            self._unsubs.append(async_call_later(self.hass, FIRST_DELAY, self._tick))
        self._unsubs.append(async_call_later(self.hass, DISKS_DELAY, self.async_read_disks))
        # Before Home Assistant 2025.x an entry is not unloaded at shutdown: the timers end with it
        self._stop_unsub = self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._on_stop)

    @callback
    def _on_stop(self, _event: Event) -> None:
        self._stop_unsub = None
        self.async_stop()

    async def async_read_disks(self, _now: Any = None) -> None:
        self._cache = None
        await self._async_disks()

    @callback
    def async_stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()
        if self._stop_unsub is not None:
            self._stop_unsub()
            self._stop_unsub = None

    async def _tick(self, _now: Any = None) -> None:
        await self.async_measure()
        await self.async_read_disks()

    async def async_measure(self) -> None:
        if self._measuring:
            return
        self._measuring = True
        try:
            sizes = await self.hass.async_add_executor_job(measure, self.hass.config.config_dir, self.folders)
        except Exception:  # noqa: BLE001 - a measure that fails is tried again the next night
            _LOGGER.exception("Could not measure the folders")
            return
        finally:
            self._measuring = False
        today = dt_util.now().date()
        cutoff = (today - timedelta(days=KEEP_DAYS)).isoformat()
        self.snapshots = {d: s for d, s in self.snapshots.items() if d >= cutoff} | {today.isoformat(): sizes}
        await self._store.async_save({"snapshots": self.snapshots})

    def _disk_sensors(self) -> list[er.RegistryEntry]:
        return [
            e
            for e in er.async_get(self.hass).entities.values()
            if e.platform == "systemmonitor" and e.translation_key == "disk_use_percent" and not e.disabled_by
        ]

    async def _async_disks(self) -> list[dict[str, Any]]:
        if self._cache and self._cache[0] > dt_util.utcnow().timestamp():
            return self._cache[1]
        sensors = self._disk_sensors()
        disks: list[dict[str, Any]] = []
        if sensors and "recorder" in self.hass.config.components:
            from homeassistant.components.recorder import get_instance  # noqa: PLC0415 - optional
            from homeassistant.components.recorder.statistics import statistics_during_period  # noqa: PLC0415

            end = dt_util.utcnow()
            start = end - timedelta(days=DAYS)
            ids = {e.entity_id for e in sensors}
            try:
                stats = await get_instance(self.hass).async_add_executor_job(
                    statistics_during_period, self.hass, start, end, ids, "day", None, {"mean"}
                )
            except Exception:  # noqa: BLE001 - no forecast rather than a broken tab
                _LOGGER.debug("Could not read the disk statistics", exc_info=True)
                stats = {}
            for entry in sensors:
                rows = stats.get(entry.entity_id) or []
                points = [
                    ((float(r["start"]) - start.timestamp()) / 86400, float(r["mean"]))
                    for r in rows
                    if r.get("mean") is not None
                ]
                state = self.hass.states.get(entry.entity_id)
                try:
                    current = float(state.state) if state else None
                except ValueError:
                    current = None
                disks.append(
                    {
                        "entity_id": entry.entity_id,
                        "name": state.name if state else entry.entity_id,
                        "percent": current,
                        "history": [round(y, 1) for _, y in points],
                        **projection(points, current, dt_util.now()),
                    }
                )
        self._cache = (dt_util.utcnow().timestamp() + CACHE_SECONDS, disks)
        return disks

    async def async_state(self) -> dict[str, Any]:
        disks = await self._async_disks()
        days = sorted(self.snapshots)
        return {
            "disks": disks,
            "folders": growth(self.snapshots),
            "measured": days[-1] if days else None,
            "days": len(days),
        }

    def worst(self) -> dict[str, Any] | None:
        """The disk that fills first, from the last read (for the Status tab and the weekly report)."""
        disks = [d for d in (self._cache[1] if self._cache else []) if d.get("days") is not None]
        return min(disks, key=lambda d: d["days"]) if disks else None


async def async_remove(hass: HomeAssistant) -> None:
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_remove()

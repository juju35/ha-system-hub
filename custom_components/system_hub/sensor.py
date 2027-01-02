"""Sensors of the modules: Containers, Watchdog, Marketplace, Batteries, Automations, Database and Purge."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, ClassVar

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfInformation
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import SystemHubConfigEntry
from .automations.tracker import AutomationTracker
from .batteries.const import MAX_SOURCES_TO_CHECK
from .batteries.monitor import BatteryMonitor
from .const import (
    DOMAIN,
    MODULE_AUTOMATIONS,
    MODULE_BATTERIES,
    MODULE_CONTAINERS,
    MODULE_DATABASE,
    MODULE_MARKETPLACE,
    MODULE_PURGE,
    MODULE_WATCHDOG,
)
from .containers.monitor import ContainerMonitor
from .database.monitor import DatabaseMonitor
from .entity import SystemHubEntity
from .git_sync.entities import SENSORS, GitSyncSensor
from .marketplace.const import STATE_ERROR, STATE_IDLE, STATE_RUNNING
from .marketplace.refresher import MarketplaceRefresher
from .orphans import entities as orphans_entities
from .purge.purger import FilePurger
from .watchdog.core import IntegrationWatchdog


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SystemHubConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = entry.runtime_data
    entities: list[SensorEntity] = []
    if (c := data.containers) is not None:
        entities += [
            ContainersRunningSensor(c, entry.entry_id, "running"),
            ContainersDownSensor(c, entry.entry_id, "down"),
            ContainersLastUpdateSensor(c, entry.entry_id, "last_update"),
        ]
    if (w := data.watchdog) is not None:
        entities += [
            UnavailableSensor(w, entry.entry_id, "unavailable"),
            LastReloadSensor(w, entry.entry_id, "last_reload"),
            WatchdogLastCheckSensor(w, entry.entry_id, "last_check"),
            Reloads24hSensor(w, entry.entry_id, "reloads_24h"),
        ]
    if (r := data.marketplace) is not None:
        entities += [
            MarketplaceStatusSensor(r, entry.entry_id, "status"),
            MarketplaceLastCheckSensor(r, entry.entry_id, "last_check"),
        ]
    if (b := data.batteries) is not None:
        entities += [
            LowBatteriesSensor(b, entry.entry_id, "low_batteries"),
            LastNotificationSensor(b, entry.entry_id, "last_notification"),
            NextReplacementSensor(b, entry.entry_id, "next_replacement"),
            SparesSensor(b, entry.entry_id, "spare_batteries"),
        ]
    for g in data.git_syncs:
        entities += [GitSyncSensor(g, entry.entry_id, description) for description in SENSORS]
    if (o := data.orphans) is not None:
        entities += orphans_entities.sensors(o, entry.entry_id)
    if (a := data.automations) is not None:
        entities += [
            FailedAutomationsSensor(a, entry.entry_id, "failed"),
            LinkedUnavailableSensor(a, entry.entry_id, "linked_unavailable"),
        ]
    if (d := data.database) is not None:
        entities.append(DatabaseSizeSensor(d, entry.entry_id, MODULE_DATABASE, "size"))
    if (p := data.purge) is not None:
        entities.append(PurgeLastRunSensor(p, entry.entry_id, "last_run"))
    async_add_entities(entities)


class BatteriesEntity(SystemHubEntity):
    """An entity of the Batteries module."""

    def __init__(self, monitor: BatteryMonitor, entry_id: str, key: str) -> None:
        super().__init__(monitor, entry_id, MODULE_BATTERIES, key)
        self.monitor = monitor


class ContainersEntity(SystemHubEntity):
    """An entity of the Containers module."""

    def __init__(self, monitor: ContainerMonitor, entry_id: str, key: str) -> None:
        super().__init__(monitor, entry_id, MODULE_CONTAINERS, key)
        self.monitor = monitor


class WatchdogEntity(SystemHubEntity):
    """An entity of the Watchdog module."""

    def __init__(self, watchdog: IntegrationWatchdog, entry_id: str, key: str) -> None:
        super().__init__(watchdog, entry_id, MODULE_WATCHDOG, key)
        self.watchdog = watchdog


class MarketplaceEntity(SystemHubEntity):
    """An entity of the Marketplace module."""

    def __init__(self, refresher: MarketplaceRefresher, entry_id: str, key: str) -> None:
        super().__init__(refresher, entry_id, MODULE_MARKETPLACE, key)
        self.refresher = refresher


class UnavailableSensor(WatchdogEntity, SensorEntity):
    """Number of integrations whose entities are all unavailable, listed in the attributes."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    # Rewritten at every check: kept out of the recorder database.
    _unrecorded_attributes = frozenset({"integrations", "ignored"})

    @property
    def native_value(self) -> int | None:
        return None if self.watchdog.last_check is None else len(self.watchdog.unavailable)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "integrations": [self.watchdog.as_dict(u) for u in self.watchdog.unavailable],
            "ignored": sorted(self.watchdog.ignored - {DOMAIN}),
            "max_reloads": self.watchdog.max_reloads,
            "paused": self.watchdog.paused,
        }


class LastReloadSensor(WatchdogEntity, SensorEntity):
    """Time of the last reload, with the integration reloaded and the recent reloads for the card."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    # Up to HISTORY_SIZE items, saved in the integration's own storage: kept out of the recorder database.
    _unrecorded_attributes = frozenset({"history"})

    @property
    def native_value(self) -> datetime | None:
        return self.watchdog.last_reload.at if self.watchdog.last_reload else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        r = self.watchdog.last_reload
        return {
            "domain": r.domain if r else None,
            "title": r.title if r else None,
            "entry_id": r.entry_id if r else None,
            "success": r.success if r else None,
            "reloads": self.watchdog.reloads,
            # A copy: a list shared with the published state always compares equal to it, so a give-up
            # (same state, same total) would not be written.
            "history": list(self.watchdog.history),
        }


class WatchdogLastCheckSensor(WatchdogEntity, SensorEntity):
    """End of the last check."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> datetime | None:
        return self.watchdog.last_check


class Reloads24hSensor(WatchdogEntity, SensorEntity):
    """Reloads (and failed reloads) of the last 24 hours, from the history: an unstable integration shows up here."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def _recent(self) -> list[dict[str, Any]]:
        since = dt_util.utcnow() - timedelta(hours=24)
        recent = []
        for item in self.watchdog.history:
            at = dt_util.parse_datetime(item.get("at") or "")
            if at is not None and at.tzinfo is None:
                at = at.replace(tzinfo=dt_util.UTC)
            if item.get("kind") in ("reloaded", "reload_failed") and at is not None and at >= since:
                recent.append(item)
        return recent

    @property
    def native_value(self) -> int:
        return len(self._recent())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        recent = self._recent()
        counts: dict[str, int] = {}
        for item in recent:
            name = item.get("title") or item.get("domain") or "?"
            counts[name] = counts.get(name, 0) + 1
        return {
            "failed": sum(1 for h in recent if h.get("kind") == "reload_failed"),
            "integrations": counts,
        }


class MarketplaceStatusSensor(MarketplaceEntity, SensorEntity):
    """idle / running / error, with the progress as attributes."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options: ClassVar[list[str]] = [STATE_IDLE, STATE_RUNNING, STATE_ERROR]
    # Lists that change at every repository checked or installed: kept out of the recorder.
    _unrecorded_attributes = frozenset(
        {
            "failed",
            "not_checked",
            "checking",
            "installing",
            "install_failed",
            "rate_limit_remaining",
            "rate_limit_reset",
        }
    )

    @property
    def native_value(self) -> str:
        return self.refresher.state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        r = self.refresher
        return {
            "done": r.done,
            "total": r.total,
            "updates": r.updates,
            "failed": list(r.failed),
            "not_checked": list(r.not_checked),
            "error": r.error,
            "checking": sorted(r.checking),
            "installing": list(r.installing),
            "install_total": r.install_total,
            "backing_up": r.backing_up,
            "install_failed": list(r.install_failed),
            "github_connected": r.github_connected,
            # GitHub's rate limit as read at the last check (None without a GitHub account)
            "rate_limit_remaining": r.rate_limit_remaining,
            "rate_limit_reset": r.rate_limit_reset.isoformat() if r.rate_limit_reset else None,
        }


class MarketplaceLastCheckSensor(MarketplaceEntity, SensorEntity):
    """End of the last check, scheduled or manual."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> datetime | None:
        return self.refresher.last_check

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The automatic check's interval (hours, 0 = off) and when it is due, for the card."""
        r = self.refresher
        hours = r.scan_interval
        # As set by the scheduler (an hour after a failed check); before it starts, one interval after the last check.
        last = r.last_check or r.since
        due = (r.next_due or (last + timedelta(hours=hours) if last else None)) if hours > 0 else None
        return {"scan_interval": hours, "next_check": due.isoformat() if due else None}


class ContainersRunningSensor(ContainersEntity, SensorEntity):
    """Containers running (Core, the Supervisor, add-ons), every container with its figures in the attributes."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    # Rewritten at every refresh: kept out of the recorder database.
    _unrecorded_attributes = frozenset({"containers"})

    @property
    def native_value(self) -> int | None:
        return None if self.monitor.last_update is None else len(self.monitor.running)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "total": len(self.monitor.containers),
            "error": self.monitor.error,
            "containers": [c.as_dict() for c in self.monitor.containers.values()],
        }


class ContainersDownSensor(ContainersEntity, SensorEntity):
    """Containers that should run and don't: an add-on started at boot that is stopped or in error."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int | None:
        return None if self.monitor.last_update is None else len(self.monitor.down)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"containers": [{"slug": c.slug, "name": c.name, "state": c.state} for c in self.monitor.down]}


class ContainersLastUpdateSensor(ContainersEntity, SensorEntity):
    """End of the last successful read of the Supervisor."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> datetime | None:
        return self.monitor.last_update


class LowBatteriesSensor(BatteriesEntity, SensorEntity):
    """Number of batteries below the threshold; every monitored battery in the attributes."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    # The list holds every battery and changes with any of them: keep it out of the recorder.
    _unrecorded_attributes = frozenset({"batteries", "source_to_check_batteries"})

    @property
    def native_value(self) -> int:
        return len(self.monitor.low)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        to_check = self.monitor.sources_to_check
        return {
            "unavailable": len(self.monitor.unavailable),
            "due": len(self.monitor.due),
            "threshold": self.monitor.threshold,
            "duration": self.monitor.duration.total_seconds() / 3600,
            # Batteries read by several sensors, one of them unavailable while another one still answers
            "source_to_check": len(to_check),
            "source_to_check_batteries": [
                {"name": b.name, "entity_id": b.entity_id, "sources": b.lost_sources}
                for b in to_check[:MAX_SOURCES_TO_CHECK]
            ],
            "batteries": [b.as_dict() for b in self.monitor.batteries],
        }


class LastNotificationSensor(BatteriesEntity, SensorEntity):
    """Time of the last scheduled or requested notification, with the number of batteries notified."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> datetime | None:
        return self.monitor.last_notification

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"notified": self.monitor.last_notified}


class NextReplacementSensor(BatteriesEntity, SensorEntity):
    """Date the first battery is forecast to reach the threshold (since when, for one already low or unavailable)."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self) -> datetime | None:
        battery = self.monitor.next_replacement
        if battery is None:
            return None
        return battery.replace_by or battery.below_since

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        battery = self.monitor.next_replacement
        return {
            "entity_id": battery.entity_id if battery else None,
            "name": battery.name if battery else None,
            "level": battery.level if battery else None,
            "days_left": (0 if battery.alert else battery.days_left) if battery else None,
            # What the date is: when the battery went unavailable or low, or when it is forecast to be low.
            "reason": self.monitor.replacement_reason,
            "forecast_at": self.monitor.forecast_at.isoformat() if self.monitor.forecast_at else None,
        }


class SparesSensor(BatteriesEntity, SensorEntity):
    """Number of battery types short of spares; the stock, the batteries needed and those missing per type.

    Needed: the batteries of that type already low or unavailable, or forecast to reach the threshold within
    STOCK_HORIZON_DAYS. Only the types counted with system_hub.batteries_set_stock.
    """

    @property
    def native_value(self) -> int:
        return sum(1 for v in self.monitor.spares().values() if v["short"])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        spares = self.monitor.spares()
        return {
            "stock": {kind: v["stock"] for kind, v in spares.items()},
            "needed": {kind: v["needed"] for kind, v in spares.items()},
            "short": {kind: v["short"] for kind, v in spares.items() if v["short"]},
        }


class DatabaseSizeSensor(SystemHubEntity, SensorEntity):
    """Size of the recorder's database, whatever its engine (SQLite, MariaDB / MySQL, PostgreSQL)."""

    _attr_device_class = SensorDeviceClass.DATA_SIZE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfInformation.BYTES
    _attr_suggested_unit_of_measurement = UnitOfInformation.MEBIBYTES
    _attr_suggested_display_precision = 1
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, monitor: DatabaseMonitor, entry_id: str, module: str, key: str) -> None:
        super().__init__(monitor, entry_id, module, key)
        self.monitor = monitor

    @property
    def native_value(self) -> int | None:
        return self.monitor.size

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"engine": self.monitor.engine}


class PurgeEntity(SystemHubEntity):
    """An entity of the Purge module."""

    def __init__(self, purger: FilePurger, entry_id: str, key: str) -> None:
        super().__init__(purger, entry_id, MODULE_PURGE, key)
        self.purger = purger


class PurgeLastRunSensor(PurgeEntity, SensorEntity):
    """Time of the last purge, with the files deleted, the space freed and the errors."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> datetime | None:
        return self.purger.last_run

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "files": self.purger.last_files,
            "bytes": self.purger.last_bytes,
            "errors": self.purger.last_errors,
            "max_age": self.purger.max_age,
            "directories": self.purger.directories,
        }


class AutomationsEntity(SystemHubEntity):
    """An entity of the Automations module."""

    def __init__(self, tracker: AutomationTracker, entry_id: str, key: str) -> None:
        super().__init__(tracker, entry_id, MODULE_AUTOMATIONS, key)
        self.tracker = tracker


class FailedAutomationsSensor(AutomationsEntity, SensorEntity):
    """Number of automations whose last runs failed, listed in the attributes."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"automations"})

    @property
    def native_value(self) -> int:
        return len(self.tracker.failed_automations())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"automations": list(self.tracker.failed_automations().values())}


class LinkedUnavailableSensor(AutomationsEntity, SensorEntity):
    """Number of entities used by automations, scripts or scenes that stay unavailable, listed in the attributes."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"entities"})

    @property
    def native_value(self) -> int:
        return len(self.tracker.listed_linked())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"entities": list(self.tracker.listed_linked().values())}

"""The last backup: the newest complete one Home Assistant lists, whoever made it, or the VM's when chosen."""

import logging
import re
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util
from yarl import URL

_LOGGER = logging.getLogger(__name__)

# The backups are listed again this often, and after each backup of Home Assistant: every location is asked.
REFRESH: Final = timedelta(hours=1)
# The state the Google Drive backup add-on writes, told by the attribute only it has.
ADDON_STATE: Final = "sensor.backup_state"
ADDON_ATTR: Final = "backups_in_google_drive"
# The backup manager's states while it works.
RUNNING: Final = ("create_backup", "receive_backup", "restore_backup")

# The port of a database server when its URL names none.
DATABASE_PORTS: Final = {"mysql": 3306, "mariadb": 3306, "postgresql": 5432}
# An add-on's host name once its dashes are underscores: its slug (core_mariadb, a0d7b954_…).
ADDON_SLUG: Final = re.compile(r"(core|local|[0-9a-f]{8})_\w+")


def database_addon(hass: HomeAssistant) -> str | None:
    """Where the recorder's database is when it is not Home Assistant's own file: the slug of its add-on (MariaDB), or
    "" for a server no backup of Home Assistant can hold. None for the file, which a backup includes or not."""
    try:
        from homeassistant.components.recorder import get_instance  # noqa: PLC0415 - only with the recorder
        from sqlalchemy.engine import make_url  # noqa: PLC0415 - installed with it

        url = make_url(str(get_instance(hass).db_url))
    except Exception:  # noqa: BLE001 - no recorder, or a URL not understood: as Home Assistant's own file
        return None
    if url.get_backend_name() == "sqlite":
        return None
    if "hassio" not in hass.config.components:
        return ""
    slug = (url.host or "").removesuffix(".local.hass.io").replace("-", "_")
    if ADDON_SLUG.fullmatch(slug):
        return slug
    return _addon_at(hass, url.host or "localhost", url.port or DATABASE_PORTS.get(url.get_backend_name()))


def _addon_at(hass: HomeAssistant, host: str, port: int | None) -> str:
    """The add-on that answers at an address: its own, or a port it publishes on this machine. "" for none."""
    try:
        from homeassistant.components.hassio import get_addons_info  # noqa: PLC0415 - only with the Supervisor

        addons = {slug: info for slug, info in (get_addons_info(hass) or {}).items() if info}
    except Exception:  # noqa: BLE001 - the Supervisor not read yet
        return ""
    here = {"localhost", "127.0.0.1", "172.30.32.1", "homeassistant", "homeassistant.local"}
    if api := hass.config.api:
        here.add(api.local_ip)
    if hass.config.internal_url:
        here.add(URL(hass.config.internal_url).host or "")
    # An add-on on the host's network has this machine's address: only a port tells which one answers there
    if host not in here:
        return next((slug for slug, info in addons.items() if str(info.get("ip_address")) == host), "")
    if port is None:
        return ""
    return next((slug for slug, info in addons.items() if port in (info.get("network") or {}).values()), "")


def foreign(backup: Any) -> bool:
    """Made by another Home Assistant that shares a location with this one: Home Assistant can't say whether it is
    automatic, though the instance that made it is written in it. The Supervisor's and the add-ons' name none."""
    if getattr(backup, "with_automatic_settings", None) is not None:
        return False
    return bool((getattr(backup, "extra_metadata", None) or {}).get("instance_id"))


def _has_database(backup: Any, addon: str | None) -> bool:
    """Whether a backup holds the database: Home Assistant's file, or the add-on that keeps it."""
    if addon is None:
        return bool(getattr(backup, "database_included", False))
    failed = {str(getattr(a, "slug", a)) for a in getattr(backup, "failed_addons", None) or []}
    held = {str(getattr(a, "slug", a)) for a in getattr(backup, "addons", None) or []} - failed
    return not addon or addon in held


def addon_next(hass: HomeAssistant) -> str | None:
    """The next backup of the Google Drive add-on, whose schedule Home Assistant does not know (#347)."""
    state = hass.states.get(ADDON_STATE)
    if state is None or ADDON_ATTR not in state.attributes:
        return None
    date = dt_util.parse_datetime(str(state.attributes.get("next_backup")))
    return date.isoformat() if date and date.tzinfo and date > dt_util.utcnow() else None


class LatestBackup:
    """The newest complete backup (configuration and database, no location failed), automatic or not: one made by hand,
    by an add-on or an automation counts too, which Home Assistant's own sensors leave out (#347)."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._backups: list[Any] = []
        self._unsubs: list[Callable[[], None]] = []

    async def async_start(self) -> None:
        """Read once Home Assistant has started, every hour, and when its backup manager is done."""
        self._unsubs.append(async_at_started(self.hass, self._async_started))

    @callback
    def async_stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    async def _async_started(self, _hass: HomeAssistant) -> None:
        self._unsubs.append(async_track_time_interval(self.hass, self.async_refresh, REFRESH, cancel_on_shutdown=True))
        manager = [
            e.entity_id
            for e in er.async_get(self.hass).entities.values()
            if e.platform == "backup" and e.translation_key == "backup_manager_state"
        ]
        if manager:
            self._unsubs.append(async_track_state_change_event(self.hass, manager, self._async_manager_changed))
        await self.async_refresh()

    async def _async_manager_changed(self, event: Event[EventStateChangedData]) -> None:
        new = event.data["new_state"]
        if new is not None and new.state == "idle":
            await self.async_refresh()

    async def async_refresh(self, _now: datetime | None = None) -> None:
        # The backup integration keeps its manager under its domain (DATA_MANAGER = HassKey("backup")).
        manager = self.hass.data.get("backup")
        if manager is None or not hasattr(manager, "async_get_backups"):
            return
        try:
            backups, _errors = await manager.async_get_backups()
        except Exception:  # noqa: BLE001 - the last read stays; Home Assistant's own sensors still tell
            _LOGGER.debug("Backups not read", exc_info=True)
            return
        self._backups = list((backups or {}).values())

    def _newest(self) -> tuple[datetime, bool] | None:
        """Chosen when asked, not when read: where the database is may be known only once the Supervisor answered."""
        addon = database_addon(self.hass)
        found = [(date, b) for b in self._backups if (date := _complete(b, addon))]
        if not found:
            return None
        date, backup = max(found, key=lambda x: x[0])
        return date, bool(getattr(backup, "with_automatic_settings", False))

    @property
    def last(self) -> datetime | None:
        newest = self._newest()
        return newest[0] if newest else None

    def state(self) -> dict[str, Any] | None:
        newest = self._newest()
        return {"last": newest[0].isoformat(), "automatic": newest[1]} if newest else None


def _complete(backup: Any, addon: str | None = None) -> datetime | None:
    """The date of a backup that is complete and stored somewhere, None for another."""
    if not getattr(backup, "agents", None) or getattr(backup, "failed_agent_ids", None) or foreign(backup):
        return None
    if not getattr(backup, "homeassistant_included", False) or not _has_database(backup, addon):
        return None
    date = dt_util.parse_datetime(str(getattr(backup, "date", "")))
    if date is None:
        return None
    date = date if date.tzinfo else date.replace(tzinfo=dt_util.UTC)
    return date if date <= dt_util.utcnow() else None


# The Proxmox VE integrations, and the last run's verdict each has beside its date, on the same device: on = a problem.
PVE_PLATFORMS: Final = frozenset({"proxmoxve", "proxmoxve_custom"})
PVE_STATUS: Final = frozenset({"node_backup_status", "backup_status"})
UNREAD: Final = frozenset({"unavailable", "unknown"})


def _vm_failed(hass: HomeAssistant, vm: str | None, status: str | None) -> bool | None:
    """Whether the VM's last backup failed; None when the status chosen can't be read. A sensor of the "problem" class
    (the Proxmox VE integrations' Backup status) is on after a failure, another one after a success."""
    entries = er.async_get(hass).entities
    entry = entries.get(vm) if vm else None
    pve = entry is not None and entry.platform in PVE_PLATFORMS
    chosen = bool(status)
    if not status and pve and entry.device_id:
        # None chosen: their date is the last run's, a failed one included, and the verdict is beside it
        status = next(
            (
                e.entity_id
                for e in entries.values()
                if e.platform == entry.platform
                and e.device_id == entry.device_id
                and e.entity_id.startswith("binary_sensor.")
                and e.translation_key in PVE_STATUS
            ),
            None,
        )
    state = hass.states.get(status) if status else None
    if state is not None and state.state not in UNREAD:
        return state.state == ("on" if state.attributes.get("device_class") == "problem" else "off")
    if chosen:
        return None
    # The status sensor is disabled by default: the custom integration also writes the verdict on the date
    date = hass.states.get(vm) if pve and vm else None
    verdict = date.attributes.get("status") if date else None
    return isinstance(verdict, str) and verdict != "OK"


def selected_backup(
    hass: HomeAssistant, options: dict[str, Any] | None, latest: datetime | None = None
) -> dict[str, Any] | None:
    """Return a summary only for the opt-in policy. `latest`: Home Assistant's newest complete backup (LatestBackup).
    With "both", one good source is enough; with "each", the worst of the two is the one told."""
    if not options or options.get("source") not in {"proxmox", "both", "each", "auto"}:
        return None
    mode = options["source"]
    vm = options.get("vm_backup")
    registry = er.async_get(hass).entities
    if mode == "auto" and not vm:
        candidates = [
            e.entity_id
            for e in registry.values()
            if e.platform in PVE_PLATFORMS
            and e.entity_id.startswith(("sensor.vm_", "sensor.qemu_"))
            and any(name in e.entity_id for name in ("_haos_", "_home_assistant_"))
            and e.entity_id.endswith("_last_backup")
        ]
        if len(candidates) != 1:
            return None
        vm = candidates[0]
    now = dt_util.utcnow()

    def stamp(entity_id: str | None):
        state = hass.states.get(entity_id) if entity_id else None
        date = dt_util.parse_datetime(state.state) if state else None
        return date if date and date.tzinfo and date <= now else None

    native = {e.translation_key: e.entity_id for e in registry.values() if e.platform == "backup"}
    ha_id = native.get("last_successful_automatic_backup")
    ha = stamp(ha_id)
    attempt = stamp(native.get("last_attempted_automatic_backup"))
    # An attempt is stamped at its start, a success at its end: one still running has not failed
    manager = hass.states.get(native.get("backup_manager_state") or "")
    running = manager is not None and manager.state in RUNNING
    ha_failed = bool(not running and attempt and (not ha or attempt > ha + timedelta(minutes=1)))
    pve = stamp(vm)
    verdict = _vm_failed(hass, vm, options.get("vm_status"))
    failed = verdict is not False
    vm_state = hass.states.get(vm) if vm else None
    unread = verdict is None or vm_state is None or vm_state.state == "unavailable"
    ha = max((d for d in (ha, latest) if d), default=None)
    recent = now - timedelta(days=options.get("max_age", 3))
    if mode == "auto" and (not pve or pve < recent or failed):
        return None

    def told(date: datetime | None, error: bool, unreadable: bool = False) -> str:
        if unreadable:
            return "unavailable"
        return "failed" if error else "never" if not date else "old" if date < recent else "good"

    choices = [("vm", pve, vm, failed or unread, told(pve, failed, unread))]
    if mode in {"both", "each"}:
        choices.append(("ha", ha, ha_id, ha_failed, told(ha, ha_failed)))
    # The best one, or the worst with "each": a source that failed or has no date, then the oldest
    pick = min if mode == "each" else max
    _key, date, entity, error, state = pick(
        choices, key=lambda x: (bool(x[1] and not x[3]), x[1] or now - timedelta(days=365000))
    )
    return {
        "source": mode,
        "entity": entity or vm,
        "vm": vm,
        "last": date.isoformat() if date else None,
        "failed": error,
        "state": state,
        "ha": ha.isoformat() if ha else None,
        "pve": pve.isoformat() if pve else None,
        # Each source followed, on its own line in the panel
        "sources": [
            {
                "key": key,
                "entity": entity_id,
                "last": when.isoformat() if when else None,
                "state": how,
            }
            for key, when, entity_id, _error, how in choices
        ],
    }

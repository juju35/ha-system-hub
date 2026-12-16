"""Weekly report: a health summary of the instance sent once a week to the notify actions chosen.

One line per part turned on (updates, backups, batteries, security, disk, startup, cleanup, automations, containers,
Sentinel, firmware), each with its level: read from what the modules hold when it is sent, so a module turned off
leaves its line out. Optionally skipped when everything is fine; never sent during a maintenance. The Settings tab
sets it (day, time, where, what) and sends a preview (the system_hub.report_send action).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime
from typing import Any, Final

from homeassistant.components import persistent_notification
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from . import maintenance
from .backup_source import selected_backup
from .const import DOMAIN
from .notify import async_send_notify

_LOGGER = logging.getLogger(__name__)

CONF_REPORT: Final = "report"
CONF_ENABLED: Final = "enabled"
CONF_WEEKDAY: Final = "weekday"
CONF_TIME: Final = "time"
CONF_NOTIFY_SERVICES: Final = "notify_services"
CONF_PERSISTENT: Final = "persistent"
CONF_SKIP_OK: Final = "skip_if_ok"
CONF_SECTIONS: Final = "sections"
SECTIONS: Final = (
    "updates",
    "backups",
    "batteries",
    "security",
    "disk",
    "startup",
    "cleanup",
    "automations",
    "containers",
    "sentinel",
    "firmware",
)
WEEKDAYS: Final = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
NOTIFICATION_ID: Final = f"{DOMAIN}_weekly_report"
MARKS: Final = {"bad": "🔴", "warn": "🟠", "good": "🟢"}
# A backup older than this many days is to watch, the System tab's default; older than a week, a problem
BACKUP_DAYS: Final = 3
BACKUP_BAD_DAYS: Final = 7


def settings(options: Any) -> dict[str, Any]:
    """The report's settings, with their defaults (off, Sunday 19:00, every part, a persistent notification)."""
    options = options if isinstance(options, dict) else {}
    weekday = options.get(CONF_WEEKDAY)
    at = str(options.get(CONF_TIME) or "19:00")[:5]
    try:
        hour, minute = (int(p) for p in at.split(":"))
        if not (0 <= hour < 24 and 0 <= minute < 60):
            raise ValueError
    except ValueError:
        hour, minute = 19, 0
    sections = options.get(CONF_SECTIONS)
    return {
        CONF_ENABLED: bool(options.get(CONF_ENABLED, False)),
        CONF_WEEKDAY: weekday if weekday in WEEKDAYS else "sun",
        CONF_TIME: f"{hour:02d}:{minute:02d}",
        CONF_NOTIFY_SERVICES: [str(s) for s in options.get(CONF_NOTIFY_SERVICES) or []],
        CONF_PERSISTENT: bool(options.get(CONF_PERSISTENT, True)),
        CONF_SKIP_OK: bool(options.get(CONF_SKIP_OK, False)),
        CONF_SECTIONS: [s for s in SECTIONS if s in sections] if isinstance(sections, list) else list(SECTIONS),
    }


Line = tuple[str, str, dict[str, Any]]


def _updates(hass: HomeAssistant, _data: Any) -> Line | None:
    pending = [s for s in hass.states.async_all("update") if s.state == "on"]
    if not pending:
        return ("good", "updates_none", {})
    names = ", ".join(sorted(s.attributes.get("title") or s.name for s in pending)[:5])
    return ("warn", "updates", {"n": len(pending), "names": names})


def _backups(hass: HomeAssistant, _data: Any) -> Line | None:
    options = getattr(_data, "backup_options", None) or {}
    limit = options.get("max_age", BACKUP_DAYS)
    if selected := selected_backup(hass, options):
        when = dt_util.parse_datetime(selected["last"]) if selected["last"] else None
        if not when:
            return ("bad", "backups_none", {})
        age = (dt_util.utcnow() - when).total_seconds() / 86400
        level = "bad" if selected["failed"] or age > max(limit, BACKUP_BAD_DAYS) else "warn" if age > limit else "good"
        name = "Proxmox VE" if selected["entity"] == selected["vm"] else "Home Assistant"
        return (level, "backups", {"when": f"{dt_util.as_local(when):%Y-%m-%d %H:%M} ({name})"})
    if "backup" not in hass.config.components:
        return None
    entry = next(
        (
            e
            for e in er.async_get(hass).entities.values()
            if e.platform == "backup" and e.translation_key == "last_successful_automatic_backup"
        ),
        None,
    )
    if entry is None:
        # Home Assistant before 2025.1 has no such sensor: nothing to say
        return None
    state = hass.states.get(entry.entity_id)
    when = dt_util.parse_datetime(state.state) if state else None
    if when is None:
        return ("bad", "backups_none", {})
    days = (dt_util.utcnow() - when).total_seconds() / 86400
    return (
        "bad" if days > max(limit, BACKUP_BAD_DAYS) else "warn" if days > limit else "good",
        "backups",
        {"when": dt_util.as_local(when).strftime("%Y-%m-%d %H:%M")},
    )


def _batteries(_hass: HomeAssistant, data: Any) -> Line | None:
    if data.batteries is None:
        return None
    low = data.batteries.low
    if not low:
        return ("good", "batteries_none", {})
    return ("warn", "batteries", {"n": len(low), "names": ", ".join(sorted(b.name for b in low)[:5])})


def _security(_hass: HomeAssistant, data: Any) -> Line | None:
    if data.security is None:
        return None
    attempts = sum(int(r.get("count") or 0) for r in data.security.refused())
    return ("warn" if attempts else "good", "security", {"n": attempts})


def _disk(_hass: HomeAssistant, data: Any) -> Line | None:
    worst = data.forecast.worst() if data.forecast else None
    if worst is None:
        return None
    return (worst["tone"], "disk", {"days": worst["days"], "date": worst["full"]})


def _startup(_hass: HomeAssistant, data: Any) -> Line | None:
    if data.startup is None:
        return None
    state = data.startup.state()
    last = state["last"]
    if not last or last.get("duration") is None:
        return None
    slower = state["slower"]
    return (
        "warn" if slower else "good",
        "startup_slower" if slower else "startup",
        {"seconds": round(last["duration"]), "names": ", ".join(slower)},
    )


def _cleanup(hass: HomeAssistant, data: Any) -> Line | None:
    if data.orphans is None:
        return None
    from .orphans.broken import cached_count  # noqa: PLC0415

    broken = cached_count(hass, data.ignored_references())
    orphans = len(getattr(data.orphans, "orphans", []) or [])
    if broken is None:
        broken = 0
    return ("warn" if broken or orphans else "good", "cleanup", {"orphans": orphans, "broken": broken})


def _automations(hass: HomeAssistant, data: Any) -> Line | None:
    if data.automations_options is None:
        return None
    from .automations.inactive import inactive  # noqa: PLC0415

    found = inactive(hass, data.automations_options)
    count = len(found["list"])
    return ("warn" if count else "good", "automations", {"n": count, "days": found["days"]})


def _containers(_hass: HomeAssistant, data: Any) -> Line | None:
    if data.containers is None:
        return None
    down = data.containers.down
    if not down:
        return ("good", "containers_none", {})
    return ("bad", "containers", {"n": len(down), "names": ", ".join(c.name for c in down)})


def _sentinel(_hass: HomeAssistant, data: Any) -> Line | None:
    if data.watchdog is None:
        return None
    unavailable = data.watchdog.unavailable
    if not unavailable:
        return ("good", "sentinel_none", {})
    return ("bad", "sentinel", {"n": len(unavailable), "names": ", ".join(u.title for u in unavailable[:5])})


def _firmware(hass: HomeAssistant, data: Any) -> Line | None:
    if not data.silent_on:
        return None
    from .silent.firmware import firmware_state  # noqa: PLC0415

    count = len(firmware_state(hass)["updates"])
    return ("warn" if count else "good", "firmware", {"n": count})


PARTS: Final[dict[str, Callable[[HomeAssistant, Any], Line | None]]] = {
    "updates": _updates,
    "backups": _backups,
    "batteries": _batteries,
    "security": _security,
    "disk": _disk,
    "startup": _startup,
    "cleanup": _cleanup,
    "automations": _automations,
    "containers": _containers,
    "sentinel": _sentinel,
    "firmware": _firmware,
}


def lines(hass: HomeAssistant, data: Any, sections: list[str]) -> list[Line]:
    """Each part chosen that has something to say, in the order of SECTIONS."""
    found = []
    for section in SECTIONS:
        if section not in sections:
            continue
        try:
            line = PARTS[section](hass, data)
        except Exception:  # noqa: BLE001 - one part that fails must not stop the report
            _LOGGER.warning("The %s part of the weekly report failed", section, exc_info=True)
            continue
        if line is not None:
            found.append(line)
    return found


async def _async_texts(hass: HomeAssistant) -> Callable[..., str]:
    """The report's sentences in Home Assistant's language."""
    strings = await async_get_translations(hass, hass.config.language, "common", [DOMAIN])
    prefix = f"component.{DOMAIN}.common.report_"

    def text(key: str, **values: Any) -> str:
        template = strings.get(f"{prefix}{key}", key)
        try:
            return template.format(**values)
        except (KeyError, IndexError, ValueError):
            return template

    return text


async def _async_refresh(hass: HomeAssistant, data: Any, sections: list[str]) -> None:
    """The caches the panel fills, read now: the disks' pace, the broken references."""
    if data.forecast is not None and "disk" in sections:
        await data.forecast.async_read_disks()
    if data.orphans is not None and "cleanup" in sections:
        from .orphans.broken import async_broken_references  # noqa: PLC0415

        await async_broken_references(hass, data.ignored_references(), force=True)


# The module each part reads; the disk's forecast and the backups' sensor need none
PART_MODULES: Final = {
    "updates": "marketplace",
    "batteries": "batteries",
    "security": "security",
    "startup": "startup",
    "cleanup": "orphans",
    "automations": "automations",
    "containers": "containers",
    "sentinel": "watchdog",
    "firmware": "silent",
}


async def async_panel_state(
    hass: HomeAssistant, data: Any, options: Any, modules: list[str] | None = None
) -> dict[str, Any]:
    """The Settings tab's report section: its settings, the notify actions to offer and each part as it reads now
    (None when its module is off), so the preview follows the parts ticked before they are saved."""
    from .notify import notify_choices  # noqa: PLC0415

    chosen = settings(options)
    text = await _async_texts(hass)
    await _async_refresh(hass, data, list(SECTIONS))
    parts = []
    for section in SECTIONS:
        module = PART_MODULES.get(section)
        failed = False
        try:
            line = PARTS[section](hass, data)
        except Exception:  # noqa: BLE001 - one part that fails is shown as unavailable, the others still are
            _LOGGER.warning("The %s part of the weekly report failed", section, exc_info=True)
            line, failed = None, True
        parts.append(
            {
                "key": section,
                "tone": line[0] if line else None,
                "text": text(line[1], **line[2]) if line else None,
                # Why a part says nothing: its module is off, it failed, or it has nothing to say yet
                "module": module,
                "off": module is not None and modules is not None and module not in modules,
                "failed": failed,
            }
        )
    return {
        "settings": chosen,
        "notify_services": notify_choices(hass, chosen[CONF_NOTIFY_SERVICES]),
        "weekdays": list(WEEKDAYS),
        "parts": parts,
        "title": text("title", date=dt_util.now().strftime("%Y-%m-%d")),
        "empty": text("empty"),
    }


async def async_build(hass: HomeAssistant, data: Any, chosen: dict[str, Any]) -> tuple[str, str, bool]:
    """The title, the message and whether everything is fine."""
    text = await _async_texts(hass)
    await _async_refresh(hass, data, chosen[CONF_SECTIONS])
    found = lines(hass, data, chosen[CONF_SECTIONS])
    ok = all(tone == "good" for tone, _, _ in found)
    title = text("title", date=dt_util.now().strftime("%Y-%m-%d"))
    body = "\n".join(f"{MARKS[tone]} {text(key, **values)}" for tone, key, values in found) or text("empty")
    return title, body, ok


async def async_send(hass: HomeAssistant, data: Any, chosen: dict[str, Any], *, preview: bool = False) -> bool:
    """Send the report now; a scheduled one is skipped during a maintenance, or when all is fine if so set."""
    title, message, ok = await async_build(hass, data, chosen)
    if not preview and (maintenance.active(hass) or (ok and chosen[CONF_SKIP_OK])):
        return False
    if chosen[CONF_PERSISTENT] or not chosen[CONF_NOTIFY_SERVICES]:
        persistent_notification.async_create(hass, message, title=title, notification_id=NOTIFICATION_ID)
    await async_send_notify(hass, chosen[CONF_NOTIFY_SERVICES], title, message)
    return True


def async_schedule(hass: HomeAssistant, data: Any, options: Any) -> CALLBACK_TYPE | None:
    """Send the report on its day and time; None when it is off."""
    chosen = settings(options)
    if not chosen[CONF_ENABLED]:
        return None
    hour, minute = (int(p) for p in chosen[CONF_TIME].split(":"))
    weekday = WEEKDAYS.index(chosen[CONF_WEEKDAY])

    async def _tick(now: datetime) -> None:
        if dt_util.as_local(now).weekday() != weekday:
            return
        try:
            await async_send(hass, data, chosen)
        except Exception:  # noqa: BLE001 - a report that fails must not end with an unhandled error
            _LOGGER.exception("Sending the weekly report failed")

    return async_track_time_change(hass, _tick, hour=hour, minute=minute, second=0)


def settings_schema(hass: HomeAssistant, current: Any) -> Any:
    """The report's form (Settings tab → Weekly report)."""
    import voluptuous as vol  # noqa: PLC0415
    from homeassistant.helpers.selector import (  # noqa: PLC0415
        BooleanSelector,
        SelectSelector,
        SelectSelectorConfig,
        SelectSelectorMode,
        TimeSelector,
    )

    from .notify import notify_choices  # noqa: PLC0415

    chosen = settings(current)
    return vol.Schema(
        {
            vol.Required(CONF_ENABLED, default=chosen[CONF_ENABLED]): BooleanSelector(),
            vol.Required(CONF_WEEKDAY, default=chosen[CONF_WEEKDAY]): SelectSelector(
                SelectSelectorConfig(
                    options=list(WEEKDAYS), mode=SelectSelectorMode.DROPDOWN, translation_key="weekday"
                )
            ),
            vol.Required(CONF_TIME, default=f"{chosen[CONF_TIME]}:00"): TimeSelector(),
            vol.Optional(CONF_NOTIFY_SERVICES, default=chosen[CONF_NOTIFY_SERVICES]): SelectSelector(
                SelectSelectorConfig(
                    options=notify_choices(hass, chosen[CONF_NOTIFY_SERVICES]),
                    multiple=True,
                    custom_value=True,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_PERSISTENT, default=chosen[CONF_PERSISTENT]): BooleanSelector(),
            vol.Required(CONF_SKIP_OK, default=chosen[CONF_SKIP_OK]): BooleanSelector(),
            vol.Required(CONF_SECTIONS, default=chosen[CONF_SECTIONS]): SelectSelector(
                SelectSelectorConfig(
                    options=list(SECTIONS),
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                    translation_key="report_section",
                )
            ),
        }
    )


def settings_options(user_input: dict[str, Any]) -> dict[str, Any]:
    return settings({**user_input, CONF_TIME: str(user_input.get(CONF_TIME) or "")[:5]})

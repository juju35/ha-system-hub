"""Weekly report: a health summary of the instance sent once a week to the notify actions chosen.

One line per part turned on (updates, backups, batteries, security, disk, startup, cleanup, automations, containers,
Sentinel, firmware, and since 5.0.0 recurring faults, high-impact dependencies, repairs left open, the Sentinel's
recovery rate), each with its level: read from what the modules hold when it is sent, so a module turned off leaves its
line out. The weekly figures (faults, recovery rate, open repairs) are kept for 8 weeks, for the trend the Settings tab
shows; the report itself says only how they moved since the previous week. Optionally skipped when everything is
fine; never sent during a maintenance. The Settings tab sets it (day, time, where, what) and sends a preview (the
system_hub.report_send action).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.components import persistent_notification
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from . import maintenance
from .backup_source import selected_backup
from .const import DOMAIN
from .marketplace.ignored import is_ignored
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
    "recurring",
    "dependencies",
    "repairs",
    "recovery",
)
WEEKDAYS: Final = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
NOTIFICATION_ID: Final = f"{DOMAIN}_weekly_report"
MARKS: Final = {"bad": "🔴", "warn": "🟠", "good": "🟢"}
# A backup older than this many days is to watch, the System tab's default; older than a week, a problem
BACKUP_DAYS: Final = 3
BACKUP_BAD_DAYS: Final = 7
# A device that starts this many outages in a week is a recurring fault; a repair open longer than this is lingering
RECURRING: Final = 3
REPAIR_DAYS: Final = 7
WEEK: Final = timedelta(days=7)
TREND_KEY: Final = f"{DOMAIN}.report_trend"
TREND_WEEKS: Final = 8
WEEKLY_KEY: Final = "report_weekly"
SENTINEL_OK: Final = frozenset({"reloaded", "power_cycled"})
SENTINEL_FAILED: Final = frozenset({"reload_failed", "power_cycle_failed", "gave_up", "power_cycle_gave_up"})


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
    pending = [s for s in hass.states.async_all("update") if s.state == "on" and not is_ignored(hass, s.entity_id)]
    if not pending:
        return ("good", "updates_none", {})
    names = ", ".join(sorted(s.attributes.get("title") or s.name for s in pending)[:5])
    return ("warn", "updates", {"n": len(pending), "names": names})


def _backups(hass: HomeAssistant, _data: Any) -> Line | None:
    options = getattr(_data, "backup_options", None) or {}
    limit = options.get("max_age", BACKUP_DAYS)
    latest = watch.last if (watch := getattr(_data, "latest_backup", None)) else None
    if selected := selected_backup(hass, options, latest):
        if selected["state"] == "unavailable":
            # Nothing is known of this backup: neither missing nor failed
            return ("bad", "backups_unavailable", {})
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
    # The newest complete backup, automatic or not (#347)
    when = max((d for d in (when, latest) if d), default=None)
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


def _weekly(hass: HomeAssistant) -> dict[str, Any]:
    return hass.data.get(DOMAIN, {}).get(WEEKLY_KEY) or {}


def _names(items: list[tuple[str, int]]) -> str:
    return ", ".join(f"{name} ({n})" for name, n in items[:3])


def _recurring(hass: HomeAssistant, _data: Any) -> Line | None:
    found = _weekly(hass).get("recurring")
    if found is None:
        return None
    if not found:
        return ("good", "recurring_none", {})
    return ("warn", "recurring", {"n": len(found), "names": _names(found)})


def _dependencies(hass: HomeAssistant, _data: Any) -> Line | None:
    found = _weekly(hass).get("dependencies")
    if not found:
        return None
    return ("warn", "dependencies", {"n": len(found), "names": _names(found)})


def _repairs(hass: HomeAssistant, _data: Any) -> Line | None:
    week = _weekly(hass)
    if "repairs" not in week:
        return None
    lingering, oldest = week["repairs"], week.get("repairs_oldest")
    if not lingering:
        return ("good", "repairs_none", {"days": REPAIR_DAYS})
    return ("warn", "repairs", {"n": lingering, "days": REPAIR_DAYS, "oldest": oldest})


def _recovery(hass: HomeAssistant, data: Any) -> Line | None:
    if data.watchdog is None:
        return None
    week = _weekly(hass)
    done, tried = week.get("recovered", 0), week.get("attempts", 0)
    if not tried:
        return ("good", "recovery_none", {})
    rate = round(100 * done / tried)
    return (
        "good" if rate >= 90 else "warn" if rate >= 60 else "bad",
        "recovery",
        {"done": done, "n": tried, "rate": rate},
    )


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
    "recurring": _recurring,
    "dependencies": _dependencies,
    "repairs": _repairs,
    "recovery": _recovery,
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


async def _async_week(hass: HomeAssistant, data: Any) -> dict[str, Any]:
    """The week's figures: recurring faults and upstream devices from the outages, lingering repairs, the Sentinel."""
    from . import outages  # noqa: PLC0415 - reads the recorder: only when the report is read

    now = dt_util.utcnow()
    week: dict[str, Any] = {}
    try:
        found = await outages.async_outages(hass)
    except Exception:  # noqa: BLE001 - no recorder, or a read that failed: those lines stay out
        _LOGGER.debug("The outages could not be read for the report", exc_info=True)
        found = {"available": False}
    if found.get("available"):
        firsts: dict[str, list[Any]] = {}
        upstreams: dict[str, tuple[str, int]] = {}
        for incident in found["incidents"]:
            first = next((d for d in incident["devices"] if d.get("id") == incident["first"]), None)
            name = (first or {}).get("name") or incident["first"]
            firsts.setdefault(incident["first"], [name, 0])[1] += 1
            if (up := incident.get("upstream")) and up.get("behind", 0) > 1:
                upstreams[up["id"]] = (up["name"], max(up["behind"], upstreams.get(up["id"], ("", 0))[1]))
        recurring = sorted(((n, c) for n, c in firsts.values() if c >= RECURRING), key=lambda x: -x[1])
        week["recurring"] = recurring
        week["faults"] = found["total"]
        week["dependencies"] = sorted(upstreams.values(), key=lambda x: -x[1])
    issues = [
        i
        for i in ir.async_get(hass).issues.values()
        if i.active and i.dismissed_version is None and i.created and now - i.created > timedelta(days=REPAIR_DAYS)
    ]
    week["repairs"] = len(issues)
    week["repairs_oldest"] = max(((now - i.created).days for i in issues), default=0)
    week["repairs_open"] = sum(
        1 for i in ir.async_get(hass).issues.values() if i.active and i.dismissed_version is None
    )
    if data.watchdog is not None:
        recent = [
            h for h in data.watchdog.history if (at := dt_util.parse_datetime(h.get("at") or "")) and now - at < WEEK
        ]
        week["recovered"] = sum(1 for h in recent if h.get("kind") in SENTINEL_OK)
        week["attempts"] = week["recovered"] + sum(1 for h in recent if h.get("kind") in SENTINEL_FAILED)
    hass.data.setdefault(DOMAIN, {})[WEEKLY_KEY] = week
    await _async_trend_record(hass, week)
    return week


def _week_id(when: datetime) -> str:
    year, number, _ = dt_util.as_local(when).isocalendar()
    return f"{year}-W{number:02d}"


async def _async_trend_record(hass: HomeAssistant, week: dict[str, Any]) -> list[dict[str, Any]]:
    """This week's figures in the 8 weeks kept (this week's entry replaced as the week goes)."""
    store: Store[dict[str, Any]] = Store(hass, 1, TREND_KEY)
    saved = (await store.async_load() or {}).get("weeks") or []
    point = {
        "week": _week_id(dt_util.utcnow()),
        "faults": week.get("faults"),
        "recovery": round(100 * week["recovered"] / week["attempts"]) if week.get("attempts") else None,
        "repairs": week.get("repairs_open"),
    }
    weeks = [w for w in saved if isinstance(w, dict) and w.get("week") != point["week"]] + [point]
    weeks = sorted(weeks, key=lambda w: str(w["week"]))[-TREND_WEEKS:]
    if weeks != saved:
        await store.async_save({"weeks": weeks})
    return weeks


async def async_trend(hass: HomeAssistant) -> list[dict[str, Any]]:
    return ((await Store(hass, 1, TREND_KEY).async_load()) or {}).get("weeks") or []


async def _async_refresh(hass: HomeAssistant, data: Any, sections: list[str]) -> None:
    """The caches the panel fills, read now: the disks' pace, the broken references, the week's figures."""
    if {"recurring", "dependencies", "repairs", "recovery"}.intersection(sections):
        await _async_week(hass, data)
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
        "trend": await async_trend(hass),
    }


async def async_build(hass: HomeAssistant, data: Any, chosen: dict[str, Any]) -> tuple[str, str, bool]:
    """The title, the message and whether everything is fine."""
    text = await _async_texts(hass)
    await _async_refresh(hass, data, chosen[CONF_SECTIONS])
    found = lines(hass, data, chosen[CONF_SECTIONS])
    ok = all(tone == "good" for tone, _, _ in found)
    title = text("title", date=dt_util.now().strftime("%Y-%m-%d"))
    body = "\n".join(f"{MARKS[tone]} {text(key, **values)}" for tone, key, values in found) or text("empty")
    if moved := _moved(await async_trend(hass), text):
        body = f"{body}\n{moved}"
    return title, body, ok


def _moved(weeks: list[dict[str, Any]], text: Callable[..., str]) -> str:
    """How the figures moved since the previous week, in one line (nothing before two weeks)."""
    if len(weeks) < 2:
        return ""
    before, now = weeks[-2], weeks[-1]
    parts = []
    for key in ("faults", "recovery", "repairs"):
        if now.get(key) is None or before.get(key) is None or now[key] == before[key]:
            continue
        parts.append(text(f"trend_{key}", was=before[key], now=now[key]))
    return text("trend", parts=" · ".join(parts)) if parts else ""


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

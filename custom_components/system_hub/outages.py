"""Reliability → Outages: devices that went offline over the last days, grouped when they did so together.

Read on demand from the recorder, never stored by System Hub. A device is offline while every one of its recorded,
enabled entities is unavailable; it is back as soon as one answers. Devices that went offline within WINDOW seconds
of one another (each within the window of the previous one) make one incident. For each incident: the first device,
the group's size, the upstream device most of them route through (the registry's gateways), the integration they
share, how often the first device was in an incident over the period, the errors of that integration in the log at
the time, what the Sentinel did and, while it is still going on, why it waits. A device on a plug that was off at the
time is "powered off", not an outage.

A shared outage is a pattern, not a proven cause, and nothing here restarts or switches anything. The first minutes
after Home Assistant started are left out: entities are unavailable while their integration loads.
"""

from __future__ import annotations

import time
from collections import Counter
from datetime import datetime
from typing import Any, Final

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .registry_compat import all_devices

DAYS: Final = 7
# Devices that went offline within this many seconds of the previous one share an incident (House's default window).
WINDOW: Final = 60
# Offline spells starting this soon after Home Assistant started are its integrations loading, not outages.
STARTUP_GRACE: Final = 300
MAX_INCIDENTS: Final = 50
CACHE_SECONDS: Final = 300
CACHE_KEY: Final = "system_hub_outages"
# Log entries of the group's integration from this long before the first device went offline to this long after.
LOG_BEFORE: Final = 120
LOG_AFTER: Final = 300
_CHUNK: Final = 500


def _read(instance: Any, since: float) -> tuple[list[tuple[str, float, bool]], list[float]]:
    """Run in the recorder's thread: every change to or from unavailable since `since` ((entity, time, down)), oldest
    first, and the times Home Assistant started."""
    from homeassistant.components.recorder.db_schema import RecorderRuns, States, StatesMeta  # noqa: PLC0415
    from homeassistant.components.recorder.util import session_scope  # noqa: PLC0415

    events: list[tuple[str, float, bool]] = []
    with session_scope(session=instance.get_session(), read_only=True) as session:
        downs = (
            session.query(States.state_id, StatesMeta.entity_id, States.last_updated_ts)
            .join(StatesMeta, States.metadata_id == StatesMeta.metadata_id)
            .filter(States.last_updated_ts >= since, States.state == STATE_UNAVAILABLE)
            .all()
        )
        owner = {state_id: entity_id for state_id, entity_id, _ in downs}
        events.extend((entity_id, ts, True) for _, entity_id, ts in downs)
        ids = list(owner)
        for start in range(0, len(ids), _CHUNK):
            chunk = ids[start : start + _CHUNK]
            for old_id, ts in (
                session.query(States.old_state_id, States.last_updated_ts)
                .filter(States.old_state_id.in_(chunk), States.state != STATE_UNAVAILABLE)
                .all()
            ):
                events.append((owner[old_id], ts, False))
        starts = [
            dt_util.as_utc(run).timestamp()
            for (run,) in session.query(RecorderRuns.start).filter(
                RecorderRuns.start >= dt_util.utc_from_timestamp(since - STARTUP_GRACE)
            )
            if run is not None
        ]
    events.sort(key=lambda e: e[1])
    return events, starts


def spells(
    events: list[tuple[str, float, bool]],
    devices: dict[str, list[str]],
    down_now: dict[str, float],
    since: float,
    now: float,
) -> dict[str, list[tuple[float, float | None]]]:
    """The offline spells of each device ([start, end or None]): while every entity of it is unavailable.

    `down_now` holds the entities unavailable now with since when: one with no change in the period was unavailable
    throughout it if it went down before `since`."""
    owner = {e: d for d, ids in devices.items() for e in ids}
    down: dict[str, set[str]] = {d: set() for d in devices}
    changed = {e[0] for e in events}
    for entity_id, at in down_now.items():
        if entity_id in owner and at < since and entity_id not in changed:
            down[owner[entity_id]].add(entity_id)
    found: dict[str, list[tuple[float, float | None]]] = {}
    opened: dict[str, float] = {d: since for d, ids in devices.items() if ids and len(down[d]) == len(ids)}
    for entity_id, at, is_down in events:
        device_id = owner.get(entity_id)
        if device_id is None or at > now:
            continue
        before = len(down[device_id]) == len(devices[device_id])
        (down[device_id].add if is_down else down[device_id].discard)(entity_id)
        after = len(down[device_id]) == len(devices[device_id])
        if after and not before:
            opened[device_id] = at
        elif before and not after and device_id in opened:
            found.setdefault(device_id, []).append((opened.pop(device_id), at))
    for device_id, start in opened.items():
        found.setdefault(device_id, []).append((start, None))
    return found


def group(
    found: dict[str, list[tuple[float, float | None]]], starts: list[float], since: float, window: int = WINDOW
) -> list[list[tuple[str, float, float | None]]]:
    """The spells that began in the period, outside the minutes after a start, chained by `window`, newest first."""
    items = sorted(
        (start, device_id, end)
        for device_id, spans in found.items()
        for start, end in spans
        if start > since and not any(0 <= start - run <= STARTUP_GRACE for run in starts)
    )
    groups: list[list[tuple[str, float, float | None]]] = []
    for start, device_id, end in items:
        if groups and start - groups[-1][-1][1] <= window:
            groups[-1].append((device_id, start, end))
        else:
            groups.append([(device_id, start, end)])
    return groups[::-1]


def _iso(ts: float | None) -> str | None:
    return dt_util.utc_from_timestamp(ts).isoformat() if ts is not None else None


def _entries(device: Any) -> set[str]:
    """A device's config entries: its one `config_entry_id` from 2026.10, else `config_entries`."""
    if device is None:
        return set()
    if hasattr(device, "config_entry_id"):
        return {device.config_entry_id} if device.config_entry_id else set()
    return set(device.config_entries)


def _name(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    return state.name if state else entity_id


def _plug_off(history: dict[str, list[Any]], switch: str, at: float) -> bool:
    """Whether the plug was off (or unavailable) at `at`, by its recorded states."""
    state = None
    for item in history.get(switch, []):
        if item.last_changed.timestamp() > at:
            break
        state = item.state
    return state is not None and state != "on"


def _upstream(members: list[str], devices: dr.DeviceRegistry) -> tuple[str, int] | None:
    """The upstream device most members route through (nearest first on a tie), and how many do."""
    counts: Counter[str] = Counter()
    rank: dict[str, int] = {}
    for device_id in members:
        seen: set[str] = set()
        device = devices.async_get(device_id)
        depth = 0
        while device is not None and (up := getattr(device, "parent_device_id", None) or device.via_device_id):
            if up in seen:
                break
            seen.add(up)
            counts[up] += 1
            depth += 1
            rank[up] = min(rank.get(up, depth), depth)
            device = devices.async_get(up)
    if not counts:
        return None
    best = max(counts, key=lambda d: (counts[d], -rank[d]))
    return best, counts[best]


def _behind(upstream: str, devices: dr.DeviceRegistry) -> int:
    """How many devices route through `upstream`, at any depth."""
    count = 0
    for device in all_devices(devices):
        seen: set[str] = set()
        current = device
        while current is not None and (up := getattr(current, "parent_device_id", None) or current.via_device_id):
            if up == upstream:
                count += 1
                break
            if up in seen:
                break
            seen.add(up)
            current = devices.async_get(up)
    return count


def _logs(hass: HomeAssistant, domain: str | None, start: float) -> list[dict[str, Any]]:
    """The warnings and errors the integration logged around `start` (System Log, kept since Home Assistant started)."""
    store = hass.data.get("system_log")
    records = getattr(getattr(store, "records", store), "values", None)
    if domain is None or records is None:
        return []
    names = (f"homeassistant.components.{domain}", f"custom_components.{domain}")
    found = []
    for entry in list(records()):
        name = str(getattr(entry, "name", ""))
        if not any(name == n or name.startswith(n + ".") for n in names):
            continue
        first = float(getattr(entry, "first_occurred", 0) or 0)
        last = float(getattr(entry, "timestamp", 0) or 0)
        if last < start - LOG_BEFORE or first > start + LOG_AFTER:
            continue
        message = getattr(entry, "message", None) or [""]
        found.append(
            {
                "level": str(getattr(entry, "level", "")),
                "count": int(getattr(entry, "count", 1) or 1),
                "message": str(next(iter(message), ""))[:200],
                "first": _iso(first),
                "last": _iso(last),
            }
        )
    return sorted(found, key=lambda e: e["first"] or "")[:5]


def _sentinel(
    hass: HomeAssistant, members: dict[str, tuple[float, float | None]], entries: set[str], start: float, end: float
) -> dict[str, Any]:
    """What the Sentinel did during the incident, and for its rules on these devices still waiting, why."""
    entry = next((e for e in hass.config_entries.async_entries("system_hub") if getattr(e, "runtime_data", None)), None)
    watchdog = getattr(getattr(entry, "runtime_data", None), "watchdog", None)
    if watchdog is None:
        return {"on": False, "actions": [], "rules": []}
    actions = []
    for item in watchdog.history:
        at = dt_util.parse_datetime(item.get("at", ""))
        if at is None or not (start - 60 <= at.timestamp() <= end + 60):
            continue
        if item.get("device_id") in members or item.get("entry_id") in entries:
            actions.append(
                {"kind": item["kind"], "at": item["at"], "title": item.get("title"), "attempt": item.get("attempt")}
            )
    devices = dr.async_get(hass)
    rules = []
    for cycle in watchdog.power_cycles:
        if cycle.device_id not in members:
            continue
        down, up = members[cycle.device_id]
        device = devices.async_get(cycle.device_id)
        peers = 0
        if device is not None:
            mine = _entries(device)
            peers = sum(
                1
                for other, (_, other_up) in members.items()
                if other_up is None and (d := devices.async_get(other)) and mine & _entries(d)
            )
        rules.append(
            {
                "device_id": cycle.device_id,
                "name": (device.name_by_user or device.name) if device else cycle.device_id,
                "switch": cycle.switch,
                "delay": int(cycle.delay.total_seconds()),
                "threshold": cycle.min_devices,
                "offline": peers,
                "due": _iso(down + cycle.delay.total_seconds()) if up is None else None,
                "paused": bool(getattr(watchdog, "paused", False)),
            }
        )
    return {"on": True, "actions": actions[:10], "rules": rules}


async def _async_plug_history(hass: HomeAssistant, switches: list[str], since: datetime) -> dict[str, list[Any]]:
    if not switches:
        return {}
    from functools import partial  # noqa: PLC0415

    from homeassistant.components.recorder import get_instance, history  # noqa: PLC0415

    return await get_instance(hass).async_add_executor_job(
        partial(
            history.get_significant_states,
            hass,
            since,
            entity_ids=switches,
            significant_changes_only=False,
            no_attributes=True,
        )
    )


def _devices(hass: HomeAssistant) -> dict[str, list[str]]:
    """Each device's enabled entities the recorder keeps."""
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415

    keep = getattr(get_instance(hass), "entity_filter", None)
    found: dict[str, list[str]] = {}
    for entry in er.async_get(hass).entities.values():
        if entry.device_id and entry.disabled_by is None and (keep is None or keep(entry.entity_id)):
            found.setdefault(entry.device_id, []).append(entry.entity_id)
    return found


async def async_snapshot(hass: HomeAssistant, force: bool = False) -> dict[str, Any]:
    """The offline spells of the period and what is needed to explain them, kept a few minutes."""
    cache = hass.data.get(CACHE_KEY)
    if not force and cache is not None and cache["read"] > time.monotonic() - CACHE_SECONDS:
        return cache
    if "recorder" not in hass.config.components:
        return {"available": False, "read": time.monotonic()}
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415

    now = time.time()
    since = now - DAYS * 86400
    devices = _devices(hass)
    events, starts = await get_instance(hass).async_add_executor_job(_read, get_instance(hass), since)
    down_now = {
        state.entity_id: state.last_changed.timestamp()
        for state in hass.states.async_all()
        if state.state == STATE_UNAVAILABLE
    }
    found = spells(events, devices, down_now, since, now)
    from .powered import CONF_DEVICES, CONF_SWITCH, powered_settings  # noqa: PLC0415

    entry = next((e for e in hass.config_entries.async_entries("system_hub")), None)
    plugs = powered_settings(entry.options if entry else None)
    plug_of = {d: p[CONF_SWITCH] for p in plugs for d in p[CONF_DEVICES]}
    history = await _async_plug_history(
        hass, sorted({plug_of[d] for d in found if d in plug_of}), dt_util.utc_from_timestamp(since)
    )
    cache = {
        "available": True,
        "read": time.monotonic(),
        "now": now,
        "since": since,
        "spells": found,
        "starts": starts,
        "plug_of": plug_of,
        "plug_history": history,
    }
    hass.data[CACHE_KEY] = cache
    return cache


def _device_info(hass: HomeAssistant, device_id: str) -> dict[str, Any]:
    device = dr.async_get(hass).async_get(device_id)
    area = ar.async_get(hass).async_get_area(device.area_id) if device and device.area_id else None
    entry_id = next(iter(sorted(_entries(device))), None)
    if device is not None and not hasattr(device, "config_entry_id"):
        entry_id = getattr(device, "primary_config_entry", None) or entry_id
    entry = hass.config_entries.async_get_entry(entry_id) if entry_id else None
    return {
        "id": device_id,
        "name": (device.name_by_user or device.name or device_id) if device else device_id,
        "area": area.name if area else None,
        "integration": entry.domain if entry else None,
        "entry_id": entry.entry_id if entry else None,
    }


def incidents(hass: HomeAssistant, snap: dict[str, Any], window: int = WINDOW) -> list[dict[str, Any]]:
    """The incidents of a snapshot, newest first."""
    groups = group(snap["spells"], snap["starts"], snap["since"], window)
    registry = dr.async_get(hass)
    firsts: Counter[str] = Counter(g[0][0] for g in groups)
    involved: Counter[str] = Counter(d for g in groups for d in {m[0] for m in g})
    out = []
    for members in groups[:MAX_INCIDENTS]:
        infos = [{**_device_info(hass, d), "down": _iso(s), "up": _iso(e)} for d, s, e in members]
        first, start = members[0][0], members[0][1]
        ongoing = any(e is None for _, _, e in members)
        end = None if ongoing else max(e for _, _, e in members if e is not None)
        plug = snap["plug_of"].get(first)
        powered = all(
            snap["plug_of"].get(d) and _plug_off(snap["plug_history"], snap["plug_of"][d], s + 1) for d, s, _ in members
        )
        entries = Counter(i["entry_id"] for i in infos if i["entry_id"])
        entry_id, shared = entries.most_common(1)[0] if entries else (None, 0)
        entry = hass.config_entries.async_get_entry(entry_id) if entry_id else None
        upstream = _upstream([m[0] for m in members], registry) if len(members) > 1 else None
        up_device = registry.async_get(upstream[0]) if upstream else None
        out.append(
            {
                "id": f"{int(start)}-{first}",
                "kind": "powered_off" if powered else "shared" if len(members) > 1 else "single",
                "start": _iso(start),
                "end": _iso(end),
                "ongoing": ongoing,
                "spread": int(members[-1][1] - start),
                "first": first,
                "devices": infos,
                "repeats": involved[first],
                "first_times": firsts[first],
                "plug": {"switch": plug, "name": (s.name if (s := hass.states.get(plug)) else plug)}
                if powered and plug
                else None,
                "upstream": {
                    "id": upstream[0],
                    "name": (up_device.name_by_user or up_device.name) if up_device else upstream[0],
                    "count": upstream[1],
                    "behind": _behind(upstream[0], registry),
                }
                if upstream
                else None,
                "integration": {
                    "domain": entry.domain,
                    "title": entry.title,
                    "count": shared,
                    "total": sum(1 for d in all_devices(registry) if entry.entry_id in _entries(d)),
                }
                if entry
                else None,
                "logs": [] if powered else _logs(hass, entry.domain if entry else None, start),
                "sentinel": _sentinel(
                    hass,
                    {d: (s, e) for d, s, e in members},
                    set(entries),
                    start,
                    end if end is not None else snap["now"],
                ),
            }
        )
    return out


async def async_outages(hass: HomeAssistant, force: bool = False, window: int = WINDOW) -> dict[str, Any]:
    """Reliability → Outages: the incidents of the last DAYS days, newest first."""
    snap = await async_snapshot(hass, force)
    if not snap["available"]:
        return {"available": False, "days": DAYS, "window": window, "incidents": [], "total": 0}
    found = incidents(hass, snap, window)
    total = len(group(snap["spells"], snap["starts"], snap["since"], window))
    return {
        "available": True,
        "days": DAYS,
        "window": window,
        "read": _iso(snap["now"]),
        "incidents": found,
        "total": total,
    }


async def async_device_history(hass: HomeAssistant, device_id: str, window: int = WINDOW) -> dict[str, Any]:
    """A device's offline spells of the period, its availability and the devices that went offline with it last."""
    if dr.async_get(hass).async_get(device_id) is None:
        raise ValueError(device_id)
    snap = await async_snapshot(hass)
    if not snap["available"]:
        return {"available": False, "days": DAYS}
    since, now = snap["since"], snap["now"]
    spans = snap["spells"].get(device_id, [])
    offline = sum(min(end if end is not None else now, now) - max(start, since) for start, end in spans)
    groups = [g for g in group(snap["spells"], snap["starts"], since, window) if any(m[0] == device_id for m in g)]
    last = groups[0] if groups else []
    mine = next((s for d, s, _ in last if d == device_id), None)
    entities = [
        state
        for e in er.async_entries_for_device(er.async_get(hass), device_id)
        if (state := hass.states.get(e.entity_id)) and state.state != STATE_UNAVAILABLE
    ]
    reported = max((getattr(s, "last_reported", None) or s.last_updated for s in entities), default=None)
    return {
        "available": True,
        "days": DAYS,
        "since": _iso(since),
        "now": _iso(now),
        "spells": [{"down": _iso(max(s, since)), "up": _iso(e)} for s, e in spans],
        "disconnects": sum(1 for s, _ in spans if s > since),
        "availability": round(100 * (1 - offline / (now - since)), 1),
        "last_reading": reported.isoformat() if isinstance(reported, datetime) else None,
        "first_times": sum(1 for g in groups if g[0][0] == device_id),
        "incident": f"{int(last[0][1])}-{last[0][0]}" if last else None,
        "peers": [
            {"id": d, "name": _device_info(hass, d)["name"], "after": int(s - mine)}
            for d, s, _ in last
            if d != device_id and mine is not None
        ][:12],
        "peers_total": max(len(last) - 1, 0),
    }

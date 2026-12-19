"""Devices powered by a smart plug: switched off on purpose, they are expected to be unavailable.

A plug is `{"switch": "switch.tv_plug", "devices": ["<device id>", …], "when_unavailable": true, "grace": 5}` in the
options (`powered`). While the plug is off — or unavailable, with `when_unavailable` — and for `grace` minutes after it
is switched on again, the devices on it are "powered off": the Sentinel does not reload their integrations nor power
cycle them, the Silent devices module does not count them as silent, and the Automations module does not list their
entities as unavailable. A plug may power several devices; a device is on one plug only.

Options saved before this list existed have no `powered` key: the devices of the Sentinel's power cycles are taken as
plugs then, so that a device restarted by its plug is not reported while that plug is off on purpose.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import MODULE_WATCHDOG

CONF_POWERED: Final = "powered"
CONF_SWITCH: Final = "switch"
CONF_DEVICES: Final = "devices"
CONF_WHEN_UNAVAILABLE: Final = "when_unavailable"
CONF_GRACE: Final = "grace"
DEFAULT_GRACE: Final = 5
MAX_GRACE: Final = 120
# The entities that can power a device
PLUG_DOMAINS: Final = ("switch", "input_boolean", "light")


def _plug(item: Any) -> dict[str, Any] | None:
    """A valid plug of the options, or None."""
    if not isinstance(item, Mapping):
        return None
    switch = item.get(CONF_SWITCH)
    devices = item.get(CONF_DEVICES)
    if not isinstance(switch, str) or not switch.startswith(tuple(f"{d}." for d in PLUG_DOMAINS)):
        return None
    if not isinstance(devices, list) or not (devices := [str(d) for d in devices if isinstance(d, str) and d]):
        return None
    try:
        grace = min(MAX_GRACE, max(0, int(item.get(CONF_GRACE, DEFAULT_GRACE))))
    except (TypeError, ValueError):
        grace = DEFAULT_GRACE
    return {
        CONF_SWITCH: switch,
        CONF_DEVICES: list(dict.fromkeys(devices)),
        CONF_WHEN_UNAVAILABLE: item.get(CONF_WHEN_UNAVAILABLE) is not False,
        CONF_GRACE: grace,
    }


def _from_power_cycles(options: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The Sentinel's power cycles as plugs, one per switch (older options, before the list existed)."""
    watchdog = options.get(MODULE_WATCHDOG)
    cycles = watchdog.get("power_cycles") if isinstance(watchdog, Mapping) else None
    plugs: dict[str, list[str]] = {}
    for cycle in cycles if isinstance(cycles, list) else []:
        if (
            isinstance(cycle, Mapping)
            and isinstance(cycle.get("switch"), str)
            and isinstance(cycle.get("device_id"), str)
        ):
            plugs.setdefault(cycle["switch"], []).append(cycle["device_id"])
    return [p for switch, devices in plugs.items() if (p := _plug({CONF_SWITCH: switch, CONF_DEVICES: devices}))]


def powered_settings(options: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """The plugs of the options: the list saved, else the Sentinel's power cycles; a device on one plug only."""
    options = options if isinstance(options, Mapping) else {}
    items = options.get(CONF_POWERED)
    plugs = [p for item in items if (p := _plug(item))] if isinstance(items, list) else _from_power_cycles(options)
    seen: set[str] = set()
    found = []
    for plug in plugs:
        plug[CONF_DEVICES] = [d for d in plug[CONF_DEVICES] if d not in seen]
        seen.update(plug[CONF_DEVICES])
        if plug[CONF_DEVICES]:
            found.append(plug)
    return found


def plug_switches(plugs: list[dict[str, Any]]) -> list[str]:
    """The plugs' entities, to follow their changes."""
    return sorted({p[CONF_SWITCH] for p in plugs})


def plug_status(hass: HomeAssistant, plug: Mapping[str, Any], now: datetime | None = None) -> tuple[str, Any]:
    """The plug's status — "off", "unavailable" (counted as off or not), "starting" (on, within its grace) or "on" —
    and since when."""
    state = hass.states.get(plug[CONF_SWITCH])
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return "unavailable", state.last_changed if state else None
    if state.state == STATE_OFF:
        return "off", state.last_changed
    now = now or dt_util.utcnow()
    if plug[CONF_GRACE] and now - state.last_changed < timedelta(minutes=plug[CONF_GRACE]):
        return "starting", state.last_changed
    return "on", state.last_changed


def powered_off(
    hass: HomeAssistant, plugs: list[dict[str, Any]], now: datetime | None = None
) -> dict[str, dict[str, Any]]:
    """The devices powered off now, by device id: their plug, its status and since when."""
    found: dict[str, dict[str, Any]] = {}
    for plug in plugs:
        status, since = plug_status(hass, plug, now)
        if status == "on" or (status == "unavailable" and not plug[CONF_WHEN_UNAVAILABLE]):
            continue
        state = hass.states.get(plug[CONF_SWITCH])
        info = {
            "switch": plug[CONF_SWITCH],
            "name": state.name if state else plug[CONF_SWITCH],
            "status": status,
            "since": since.isoformat() if since else None,
        }
        for device_id in plug[CONF_DEVICES]:
            found[device_id] = info
    return found

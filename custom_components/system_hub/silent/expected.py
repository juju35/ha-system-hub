"""Expected updates: entities that must report at least every few minutes, late once they stop.

A device can still answer while one of its sensors is stuck on its last value: the device is heard, the sensor never
reports again. Each entity chosen here (`expected_updates` in the options: `{"entity_id": …, "minutes": …}`) is late
once its state was last reported longer ago than its minutes — the state's last_reported, which moves even when the
value stays the same, so a sensor sending the same reading on time is not late. It is not late while its device is
powered off on purpose (Settings → Plugs), while a maintenance is on, while its state is the one restored at start, nor
while it is unavailable (Silent devices and the Sentinel deal with that). Nothing is stored: read when the panel asks.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from typing import Any, Final

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

CONF_EXPECTED: Final = "expected_updates"
CONF_ENTITY_ID: Final = "entity_id"
CONF_MINUTES: Final = "minutes"
DEFAULT_MINUTES: Final = 60
MIN_MINUTES: Final = 1
MAX_MINUTES: Final = 10080
MAX_EXPECTED: Final = 500

STATUS_OK: Final = "ok"
STATUS_LATE: Final = "late"
STATUS_UNAVAILABLE: Final = "unavailable"
STATUS_MISSING: Final = "missing"
STATUS_RESTORED: Final = "restored"
STATUS_POWERED_OFF: Final = "powered_off"
STATUS_MAINTENANCE: Final = "maintenance"


def expected_settings(options: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """The entities of the options, each once, with valid minutes."""
    items = options.get(CONF_EXPECTED) if isinstance(options, Mapping) else None
    found: dict[str, int] = {}
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, Mapping) or not isinstance(entity_id := item.get(CONF_ENTITY_ID), str):
            continue
        if "." not in entity_id or entity_id in found:
            continue
        try:
            minutes = int(item.get(CONF_MINUTES, DEFAULT_MINUTES))
        except (TypeError, ValueError):
            minutes = DEFAULT_MINUTES
        found[entity_id] = max(MIN_MINUTES, min(MAX_MINUTES, minutes))
    return [{CONF_ENTITY_ID: e, CONF_MINUTES: m} for e, m in list(found.items())[:MAX_EXPECTED]]


def expected_state(
    hass: HomeAssistant,
    items: list[dict[str, Any]],
    powered: Mapping[str, Any] | None = None,
    maintenance: bool = False,
) -> dict[str, Any]:
    """Each entity with its last report and its status, the late ones first, and the count of late ones."""
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    areas = ar.async_get(hass)
    powered = powered or {}
    now = dt_util.utcnow()
    rows = []
    for item in items:
        entity_id, minutes = item[CONF_ENTITY_ID], item[CONF_MINUTES]
        state = hass.states.get(entity_id)
        entry = entities.async_get(entity_id)
        device = devices.async_get(entry.device_id) if entry and entry.device_id else None
        area_id = (entry.area_id if entry else None) or (device.area_id if device else None)
        area = areas.async_get_area(area_id) if area_id else None
        reported = getattr(state, "last_reported", None) or (state.last_updated if state else None)
        if state is None:
            status = STATUS_MISSING
        elif entry is not None and entry.device_id in powered:
            status = STATUS_POWERED_OFF
        elif state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            status = STATUS_UNAVAILABLE
        elif state.attributes.get("restored"):
            status = STATUS_RESTORED
        elif reported is not None and now - reported > timedelta(minutes=minutes):
            status = STATUS_MAINTENANCE if maintenance else STATUS_LATE
        else:
            status = STATUS_OK
        rows.append(
            {
                CONF_ENTITY_ID: entity_id,
                CONF_MINUTES: minutes,
                "name": state.name if state else (entry.name or entry.original_name if entry else None) or entity_id,
                "device_id": device.id if device else None,
                "area": area.name if area else None,
                "integration": entry.platform if entry else None,
                "state": state.state if state else None,
                "reported": reported.isoformat() if reported else None,
                "status": status,
            }
        )
    order = {STATUS_LATE: 0, STATUS_MISSING: 1, STATUS_UNAVAILABLE: 2}
    rows.sort(key=lambda r: (order.get(r["status"], 3), r["reported"] or ""))
    return {"items": rows, "late": sum(r["status"] == STATUS_LATE for r in rows)}

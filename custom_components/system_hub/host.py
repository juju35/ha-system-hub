"""Host health (System → Host health): what the Supervisor says is wrong with the system, and the host's vitals.

With the Supervisor only (Home Assistant OS, Supervised). Read from its resolution center: the reasons it calls the
system unhealthy or unsupported, its issues with the fixes it suggests, plus the host's clock and disk wear, a reboot
it waits for, and the under-voltage the Raspberry Pi power integration reports. The Supervisor hands out codes only:
the panel words each known code and shows an unknown one as it is, never guessed at.

Read in the background and kept a minute, so the panel's state (every 10 seconds) costs nothing; a fix applied or an
issue dismissed reads it again at once.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)

CACHE_KEY: Final = "system_hub_host"
CACHE_SECONDS: Final = 60
# Disk wear (eMMC / SD, %) to watch from, and needing action from
WEAR_WARN: Final = 75
WEAR_BAD: Final = 90


def available(hass: HomeAssistant) -> bool:
    """Home Assistant OS or Supervised: the hassio integration is loaded."""
    return "hassio" in hass.config.components


def _client(hass: HomeAssistant) -> Any:
    from homeassistant.components.hassio import get_supervisor_client  # noqa: PLC0415 - only with the Supervisor

    return get_supervisor_client(hass)


def _value(item: Any) -> str:
    return str(getattr(item, "value", item))


def _under_voltage(hass: HomeAssistant) -> bool | None:
    """The Raspberry Pi power integration's sensor: True under-voltage, False fine, None without it."""
    registry = er.async_get(hass)
    for entry in registry.entities.values():
        if entry.platform == "rpi_power" and entry.domain == "binary_sensor":
            state = hass.states.get(entry.entity_id)
            if state is not None and state.state in ("on", "off"):
                return state.state == "on"
    return None


async def _read(hass: HomeAssistant) -> dict[str, Any]:
    client = _client(hass)
    info = await client.resolution.info()
    issues = []
    for issue in info.issues:
        try:
            suggestions = await client.resolution.suggestions_for_issue(issue.uuid)
        except Exception:  # noqa: BLE001 - an issue without suggestions
            suggestions = []
        issues.append(
            {
                "uuid": str(issue.uuid),
                "type": _value(issue.type),
                "context": _value(issue.context),
                "reference": issue.reference,
                "suggestions": [{"uuid": str(s.uuid), "type": _value(s.type), "auto": s.auto} for s in suggestions],
            }
        )
    host: dict[str, Any] = {}
    try:
        h = await client.host.info()
        host = {
            "disk_life_time": h.disk_life_time,
            "dt_synchronized": h.dt_synchronized,
            "use_ntp": h.use_ntp,
            "operating_system": h.operating_system,
            "chassis": h.chassis,
            "deployment": h.deployment,
        }
    except Exception:  # noqa: BLE001 - an older Supervisor: the vitals unknown
        _LOGGER.debug("Host info not read", exc_info=True)
    return {
        "available": True,
        "unhealthy": [_value(r) for r in info.unhealthy],
        "unsupported": [_value(r) for r in info.unsupported],
        "issues": issues,
        "host": host,
        "reboot": any(i["type"] == "reboot_required" for i in issues),
        "read_at": time.time(),
    }


def summary(data: dict[str, Any]) -> dict[str, Any]:
    """The tone of the host: unhealthy or worn out needs action; unsupported, an issue, a reboot, a clock adrift or
    under-voltage is to watch."""
    wear = (data.get("host") or {}).get("disk_life_time")
    synced = (data.get("host") or {}).get("dt_synchronized")
    bad = bool(data.get("unhealthy")) or (isinstance(wear, (int, float)) and wear >= WEAR_BAD)
    warn = (
        bool(data.get("unsupported"))
        or bool(data.get("issues"))
        or data.get("under_voltage") is True
        or synced is False
        or (isinstance(wear, (int, float)) and wear >= WEAR_WARN)
    )
    return {"tone": "bad" if bad else "warn" if warn else "good"}


async def async_refresh(hass: HomeAssistant) -> dict[str, Any]:
    """Read the Supervisor now; on failure the error is kept with the last good read."""
    previous = hass.data.get(CACHE_KEY) or {}
    try:
        data = await _read(hass)
    except Exception as err:  # noqa: BLE001 - shown in the tab
        _LOGGER.debug("Resolution center not read", exc_info=True)
        data = {**previous, "available": True, "error": str(err), "read_at": time.time()}
    hass.data[CACHE_KEY] = data
    return data


@callback
def async_state(hass: HomeAssistant) -> dict[str, Any] | None:
    """The last read for the panel's state (None without the Supervisor), read again in the background when old."""
    if not available(hass):
        return None
    data = hass.data.get(CACHE_KEY)
    if (data is None or time.time() - data.get("read_at", 0) > CACHE_SECONDS) and not hass.data.get(
        f"{CACHE_KEY}_reading"
    ):
        hass.data[f"{CACHE_KEY}_reading"] = True

        async def _refresh() -> None:
            try:
                await async_refresh(hass)
            finally:
                hass.data.pop(f"{CACHE_KEY}_reading", None)

        hass.async_create_background_task(_refresh(), "system_hub host health")
    if data is None:
        return {"available": True, "loading": True}
    result = {**data, "under_voltage": _under_voltage(hass)}
    return {**result, **summary(result)}


async def async_apply(hass: HomeAssistant, uuid: str) -> None:
    """Apply a fix the Supervisor suggests, then read again."""
    from uuid import UUID  # noqa: PLC0415

    await _client(hass).resolution.apply_suggestion(UUID(uuid))
    await async_refresh(hass)


async def async_dismiss(hass: HomeAssistant, uuid: str) -> None:
    """Dismiss an issue (the Supervisor checks again at its next run), then read again."""
    from uuid import UUID  # noqa: PLC0415

    await _client(hass).resolution.dismiss_issue(UUID(uuid))
    await async_refresh(hass)

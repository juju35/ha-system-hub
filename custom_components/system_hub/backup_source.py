"""Resolve a VM backup without attributing another guest's backup to Home Assistant."""

from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util


def selected_backup(hass: HomeAssistant, options: dict[str, Any] | None) -> dict[str, Any] | None:
    """Return a summary only for the opt-in policy. Native installations keep their existing sources."""
    if not options or options.get("source") not in {"proxmox", "both", "auto"}:
        return None
    mode = options["source"]
    vm = options.get("vm_backup")
    registry = er.async_get(hass).entities
    if mode == "auto" and not vm:
        candidates = [
            e.entity_id
            for e in registry.values()
            if e.platform in {"proxmoxve", "proxmoxve_custom"}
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
    ha_failed = bool(attempt and (not ha or attempt > ha + timedelta(minutes=1)))
    pve = stamp(vm)
    status = options.get("vm_status")
    failed = bool(status and not hass.states.is_state(status, "on"))
    recent = now - timedelta(days=options.get("max_age", 3))
    if mode == "auto" and (not pve or pve < recent or failed):
        return None
    choices = [(pve, vm, failed)]
    if mode == "both":
        choices.append((ha, ha_id, ha_failed))
    date, entity, error = max(choices, key=lambda x: (bool(x[0] and not x[2]), x[0] or now - timedelta(days=365000)))
    return {
        "source": mode,
        "entity": entity or vm,
        "vm": vm,
        "last": date.isoformat() if date else None,
        "failed": error,
        "ha": ha.isoformat() if ha else None,
        "pve": pve.isoformat() if pve else None,
    }

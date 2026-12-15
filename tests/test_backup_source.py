"""Selection of HA and Proxmox backups."""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.util import dt as dt_util

from custom_components.system_hub.backup_source import selected_backup


async def test_selected_backup(hass):
    """A failed HA attempt does not override a healthy VM in both mode."""
    native = "sensor.native"
    vm = "sensor.vm_100_haos_last_backup"
    entries = [
        SimpleNamespace(platform="backup", entity_id=native, translation_key="last_successful_automatic_backup"),
        SimpleNamespace(
            platform="backup", entity_id="sensor.attempt", translation_key="last_attempted_automatic_backup"
        ),
        SimpleNamespace(platform="proxmoxve", entity_id=vm),
    ]
    now = dt_util.utcnow()
    hass.states.async_set(native, "unknown")
    hass.states.async_set("sensor.attempt", (now - timedelta(hours=1)).isoformat())
    hass.states.async_set(vm, (now - timedelta(hours=3)).isoformat())
    with patch("custom_components.system_hub.backup_source.er.async_get") as registry:
        registry.return_value.entities.values.return_value = entries
        assert selected_backup(hass, {}) is None
        assert selected_backup(hass, {"source": "auto"})["entity"] == vm
        opts = {"source": "both", "vm_backup": vm}
        assert not selected_backup(hass, opts)["failed"]
        hass.states.async_set(vm, "unavailable")
        assert selected_backup(hass, {"source": "auto"}) is None
        hass.states.async_set(native, (now - timedelta(minutes=5)).isoformat())
        assert selected_backup(hass, opts)["entity"] == native
        assert selected_backup(hass, {**opts, "source": "proxmox"})["last"] is None

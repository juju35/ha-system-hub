"""Selection of HA and Proxmox backups."""

from datetime import timedelta
from functools import partial
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import report
from custom_components.system_hub.backup_source import LatestBackup, addon_next, database_addon, selected_backup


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


async def test_a_running_backup_has_not_failed(hass):
    """The attempt is stamped at the start, the success at the end: no failure in between."""
    ids = {
        key: er.async_get(hass).async_get_or_create("sensor", "backup", key, translation_key=key).entity_id
        for key in ("last_successful_automatic_backup", "last_attempted_automatic_backup", "backup_manager_state")
    }
    now = dt_util.utcnow()
    hass.states.async_set(ids["last_successful_automatic_backup"], (now - timedelta(hours=22)).isoformat())
    hass.states.async_set(ids["last_attempted_automatic_backup"], (now - timedelta(minutes=1)).isoformat())
    opts = {"source": "both", "vm_backup": "sensor.vm"}
    for state, failed in (("create_backup", False), ("idle", True)):
        hass.states.async_set(ids["backup_manager_state"], state)
        assert selected_backup(hass, opts)["failed"] is failed


def _backup(age: timedelta, **over):
    values = {
        "date": (dt_util.utcnow() - age).isoformat(),
        "agents": {"hassio.local": object()},
        "failed_agent_ids": [],
        "homeassistant_included": True,
        "database_included": True,
        "with_automatic_settings": None,
        **over,
    }
    return SimpleNamespace(**values)


class _Manager:
    def __init__(self, *backups) -> None:
        self.backups = {str(i): b for i, b in enumerate(backups)}

    async def async_get_backups(self):
        return self.backups, {}


async def test_latest_backup_any_origin(hass):
    """The newest complete backup counts, an add-on's too; a partial, failed or future one does not (#347)."""
    addon = _backup(timedelta(hours=6))
    hass.data["backup"] = _Manager(
        _backup(timedelta(days=30), with_automatic_settings=True),
        addon,
        _backup(timedelta(hours=1), database_included=False),
        _backup(timedelta(hours=2), homeassistant_included=False),
        _backup(timedelta(hours=3), failed_agent_ids=["cloud.cloud"]),
        _backup(timedelta(hours=4), agents={}),
        _backup(-timedelta(days=2)),
        _backup(timedelta(minutes=5), extra_metadata={"instance_id": "another"}),
    )
    latest = LatestBackup(hass)
    await latest.async_refresh()
    assert latest.state() == {"last": addon.date, "automatic": False}

    # A failed read keeps what is known; no complete backup left: nothing
    with patch.object(_Manager, "async_get_backups", side_effect=RuntimeError):
        await latest.async_refresh()
    assert latest.last is not None
    hass.data["backup"] = _Manager()
    await latest.async_refresh()
    assert latest.state() is None


async def test_database_outside_home_assistant(hass):
    """In an add-on, a backup with this add-on is complete; on another server, the configuration is enough."""
    recorder = "homeassistant.components.recorder.get_instance"
    assert database_addon(hass) is None
    hass.config.components.add("hassio")
    for url, addon in (
        ("sqlite:////config/home-assistant_v2.db", None),
        ("mysql://ha:p%23w@core-mariadb/homeassistant?charset=utf8mb4", "core_mariadb"),
        ("mysql://ha:pw@core-mariadb.local.hass.io/ha", "core_mariadb"),
        ("mysql+pymysql://ha:pw@192.168.1.5:3306/ha", ""),
        ("postgresql://ha:pw@nas/ha", ""),
    ):
        with patch(recorder, return_value=SimpleNamespace(db_url=url)):
            assert database_addon(hass) == addon
    # By address: the add-on's own, or a port it publishes on this machine
    hass.config.internal_url = "http://192.168.1.10:8123"
    infos = {
        "core_ssh": {"ip_address": "172.30.32.1", "network": {"22/tcp": 22}},
        "core_stopped": None,
        "core_mariadb": {"ip_address": "172.30.33.4", "network": {"3306/tcp": 3306}},
        "a0d7b954_other": {"ip_address": "172.30.33.5", "network": None},
    }
    for url, addon in (
        ("mysql://ha:pw@172.30.33.4/ha", "core_mariadb"),
        ("mysql://ha:pw@192.168.1.10/ha", "core_mariadb"),
        ("mysql://ha:pw@127.0.0.1:3306/ha", "core_mariadb"),
        ("mysql://ha:pw@172.30.32.1/ha", "core_mariadb"),
        ("mysql://ha:pw@192.168.1.10:3307/ha", ""),
        ("mysql://ha:pw@192.168.1.5/ha", ""),
        ("postgresql://ha:pw@192.168.1.10/ha", ""),
    ):
        with (
            patch(recorder, return_value=SimpleNamespace(db_url=url)),
            patch("homeassistant.components.hassio.get_addons_info", return_value=infos),
        ):
            assert database_addon(hass) == addon, url
    held = _backup(timedelta(hours=5), database_included=False, addons=[SimpleNamespace(slug="core_mariadb")])
    without = _backup(timedelta(hours=1), database_included=False)
    failed = _backup(
        timedelta(hours=2),
        database_included=False,
        addons=held.addons,
        failed_addons=[SimpleNamespace(slug="core_mariadb")],
    )
    hass.data["backup"] = _Manager(held, without, failed)
    latest = LatestBackup(hass)
    for url, date in (("mysql://core-mariadb/ha", held.date), ("mysql://10.0.0.2/ha", without.date)):
        with patch(recorder, return_value=SimpleNamespace(db_url=url)):
            await latest.async_refresh()
            assert latest.last.isoformat() == date
    # The add-on told from its address once the Supervisor has answered, without reading the backups again
    with patch(recorder, return_value=SimpleNamespace(db_url="mysql://172.30.33.4/ha")):
        assert latest.last.isoformat() == without.date
        with patch("homeassistant.components.hassio.get_addons_info", return_value=infos):
            assert latest.last.isoformat() == held.date


async def test_latest_backup_read_after_each_backup(hass):
    """Read at the start, then when the backup manager is idle again; nothing once stopped."""
    state = er.async_get(hass).async_get_or_create("sensor", "backup", "state", translation_key="backup_manager_state")
    hass.data["backup"] = manager = _Manager()
    latest = LatestBackup(hass)
    await latest.async_start()
    await hass.async_block_till_done()
    assert latest.last is None
    manager.backups["new"] = _backup(timedelta(minutes=1), with_automatic_settings=True)
    hass.states.async_set(state.entity_id, "create_backup")
    await hass.async_block_till_done()
    assert latest.last is None
    hass.states.async_set(state.entity_id, "idle")
    await hass.async_block_till_done()
    assert latest.state()["automatic"]
    latest.async_stop()
    manager.backups.clear()
    hass.states.async_set(state.entity_id, "create_backup")
    hass.states.async_set(state.entity_id, "idle")
    await hass.async_block_till_done()
    assert latest.last is not None


async def test_addon_next(hass):
    """The add-on's next backup, only from its own state and only when it is to come (#347)."""
    entity = "sensor.backup_state"
    ahead = (dt_util.utcnow() + timedelta(hours=5)).isoformat()
    assert addon_next(hass) is None
    hass.states.async_set(entity, "backed_up", {"next_backup": ahead})
    assert addon_next(hass) is None
    hass.states.async_set(entity, "backed_up", {"next_backup": ahead, "backups_in_google_drive": 3})
    assert addon_next(hass) == ahead
    for value in (None, "soon", (dt_util.utcnow() - timedelta(hours=5)).isoformat()):
        hass.states.async_set(entity, "backed_up", {"next_backup": value, "backups_in_google_drive": 3})
        assert addon_next(hass) is None


async def test_report_and_both_count_the_latest(hass):
    """An old automatic backup and a recent complete one: the report is good, and "both" takes it."""
    hass.config.components.add("backup")
    native = er.async_get(hass).async_get_or_create(
        "sensor", "backup", "ok", translation_key="last_successful_automatic_backup"
    )
    now = dt_util.utcnow()
    hass.states.async_set(native.entity_id, (now - timedelta(days=30)).isoformat())
    data = SimpleNamespace(backup_options={}, latest_backup=None)
    assert report._backups(hass, data)[0] == "bad"
    recent = now - timedelta(hours=6)
    data.latest_backup = SimpleNamespace(last=recent)
    assert report._backups(hass, data)[0] == "good"
    assert selected_backup(hass, {"source": "both", "vm_backup": "sensor.vm"}, recent)["last"] == recent.isoformat()


async def test_proxmox_verdict(hass):
    """The integrations' status is a problem sensor, on after a failure; found beside the date when none is chosen."""
    now = dt_util.utcnow()
    config = MockConfigEntry(domain="proxmoxve")
    config.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=config.entry_id, identifiers={("proxmoxve", "pve")})
    add = partial(er.async_get(hass).async_get_or_create, platform="proxmoxve", device_id=device.id)
    vm = add("sensor", unique_id="last", translation_key="node_backup_last_backup").entity_id
    status = add("binary_sensor", unique_id="status", translation_key="node_backup_status").entity_id
    date = (now - timedelta(hours=3)).isoformat()
    opts = {"source": "proxmox", "vm_backup": vm, "max_age": 2}

    def state(**over):
        return selected_backup(hass, {**opts, **over})["state"]

    hass.states.async_set(vm, date)
    # The status sensor is disabled: the date only, or the verdict the custom integration writes on it
    assert state() == "good"
    hass.states.async_set(vm, date, {"status": "job errors"})
    assert state() == "failed"
    hass.states.async_set(vm, date, {"status": "OK"})
    assert state() == "good"
    for chosen in ({}, {"vm_status": status}):
        for value, told in (("on", "failed"), ("off", "good")):
            hass.states.async_set(status, value, {"device_class": "problem"})
            assert state(**chosen) == told
    # A sensor of one's own: on = success
    for value, told in (("on", "good"), ("off", "failed"), ("unavailable", "unavailable")):
        hass.states.async_set("binary_sensor.mine", value)
        selected = selected_backup(hass, {**opts, "vm_status": "binary_sensor.mine"})
        assert (selected["state"], selected["failed"]) == (told, told != "good")
    hass.states.async_set(vm, (now - timedelta(days=3)).isoformat())
    assert state() == "old"
    hass.states.async_set(vm, "unknown")
    assert state() == "never"
    hass.states.async_set(vm, "unavailable")
    assert state() == "unavailable"
    assert state(vm_backup="sensor.gone") == "unavailable"
    data = SimpleNamespace(backup_options=opts, latest_backup=None)
    assert report._backups(hass, data) == ("bad", "backups_unavailable", {})


async def test_each_source_followed(hass):
    """One good source is enough with "both"; with "each", the worst one is told. Each has its own line."""
    now = dt_util.utcnow()
    vm, status = "sensor.vm", "binary_sensor.vm"
    recent = now - timedelta(hours=6)
    opts = {"vm_backup": vm, "vm_status": status, "max_age": 2}
    hass.states.async_set(vm, (now - timedelta(hours=3)).isoformat())
    hass.states.async_set(status, "off")
    both = selected_backup(hass, {**opts, "source": "both"}, recent)
    each = selected_backup(hass, {**opts, "source": "each"}, recent)
    assert (both["state"], each["state"]) == ("good", "failed")
    assert [(s["key"], s["state"]) for s in each["sources"]] == [("vm", "failed"), ("ha", "good")]
    data = SimpleNamespace(backup_options={**opts, "source": "each"}, latest_backup=SimpleNamespace(last=recent))
    assert report._backups(hass, data)[0] == "bad"
    # Both good: the oldest one
    hass.states.async_set(status, "on")
    assert selected_backup(hass, {**opts, "source": "each"}, recent)["last"] == recent.isoformat()
    # None of Home Assistant's: told, whatever the VM's
    assert selected_backup(hass, {**opts, "source": "each"})["state"] == "never"

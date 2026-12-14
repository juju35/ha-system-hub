"""Administration actions on integrations, users, sessions, dashboards and the system."""

from __future__ import annotations

from pathlib import Path

import pytest
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.const import CONF_MODULES, DOMAIN


@pytest.fixture
async def hub(hass: HomeAssistant) -> MockConfigEntry:
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: []}, minor_version=3)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _call(hass: HomeAssistant, action: str, data: dict, response: bool = False):
    return await hass.services.async_call(DOMAIN, action, data, blocking=True, return_response=response)


async def test_integrations(hass: HomeAssistant, hub) -> None:
    other = MockConfigEntry(domain="no_such_thing", title="Sun")
    other.add_to_hass(hass)
    listed = (await _call(hass, "integration_list", {"domain": "no_such_thing"}, True))["entries"]
    assert [e["entry_id"] for e in listed] == [other.entry_id]
    await _call(hass, "integration_update", {"entry_id": other.entry_id, "title": "Sky", "polling": False})
    assert (other.title, other.pref_disable_polling) == ("Sky", True)
    await _call(hass, "integration_enable", {"entry_id": [other.entry_id], "enabled": False})
    assert other.disabled_by is ConfigEntryDisabler.USER
    await _call(hass, "integration_enable", {"entry_id": other.entry_id, "enabled": True})
    assert other.disabled_by is None
    # System Hub doesn't disable itself, and an unknown entry is named
    with pytest.raises(ServiceValidationError):
        await _call(hass, "integration_enable", {"entry_id": [hub.entry_id], "enabled": False})
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "integration_update", {"entry_id": "nope", "title": "X"})
    assert err.value.translation_key == "admin_unknown_entry"
    assert (await _call(hass, "discovery_ignore", {}, True)) == {"ignored": []}
    await hass.config_entries.async_remove(other.entry_id)


async def test_users_and_sessions(hass: HomeAssistant, hub, hass_admin_user) -> None:
    user = await hass.auth.async_create_user("Guest", group_ids=["system-users"])
    token = await hass.auth.async_create_refresh_token(user, "https://client.example")
    users = {u["name"]: u for u in (await _call(hass, "user_list", {}, True))["users"]}
    assert users["Guest"]["sessions"] == 1 and not users["Guest"]["administrator"]
    sessions = (await _call(hass, "session_list", {"user_id": [user.id]}, True))["sessions"]
    assert [s["session_id"] for s in sessions] == [token.id]
    await _call(hass, "session_end", {"session_id": [token.id]})
    assert hass.auth.async_get_refresh_token(token.id) is None
    await _call(hass, "user_update", {"user_id": user.id, "name": "Visitor", "administrator": True, "active": False})
    # An inactive user is no administrator until active again: the group says it
    assert (user.name, [g.id for g in user.groups], user.is_active) == ("Visitor", ["system-admin"], False)
    await _call(hass, "user_update", {"user_id": user.id, "active": True})
    # A read-only user stays read-only when told not to be an administrator
    reader = await hass.auth.async_create_user("Reader", group_ids=["system-read-only"])
    await _call(hass, "user_update", {"user_id": reader.id, "administrator": False})
    assert [g.id for g in reader.groups] == ["system-read-only"]
    await hass.auth.async_create_refresh_token(user, "https://client.example")
    assert (await _call(hass, "user_sign_out", {"user_id": user.id}, True)) == {"ended": 1}
    await _call(hass, "user_language", {"user_id": [user.id], "language": "fr"})
    from homeassistant.components.frontend.storage import async_user_store

    store = await async_user_store(hass, user.id)
    assert (store[1] if isinstance(store, tuple) else store.data)["language"]["language"] == "fr"
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "user_update", {"user_id": "nobody", "name": "X"})
    assert err.value.translation_key == "admin_unknown_user"


async def test_dashboards_and_resources(hass: HomeAssistant, hub) -> None:
    assert await async_setup_component(hass, "lovelace", {})
    made = await _call(
        hass, "dashboard_create", {"url_path": "test-board", "title": "Test", "config": {"views": []}}, True
    )
    assert made["url_path"] == "test-board"
    assert (await _call(hass, "dashboard_get", {"url_path": "test-board"}, True))["config"] == {"views": []}
    await _call(hass, "dashboard_save", {"url_path": "test-board", "config": {"views": [{"title": "A"}]}})
    await _call(hass, "dashboard_update", {"url_path": "test-board", "title": "Renamed", "icon": "mdi:home"})
    listed = {d["url_path"]: d for d in (await _call(hass, "dashboard_list", {}, True))["dashboards"]}
    assert listed["test-board"]["title"] == "Renamed"
    await _call(hass, "dashboard_delete", {"url_path": ["test-board"]})
    with pytest.raises(ServiceValidationError):
        await _call(hass, "dashboard_get", {"url_path": "test-board"}, True)
    added = await _call(hass, "resource_add", {"url": "/local/x.js"}, True)
    assert added["created"] and not (await _call(hass, "resource_add", {"url": "/local/x.js"}, True))["created"]
    await _call(hass, "resource_remove", {"resource": ["/local/x.js"]})
    with pytest.raises(ServiceValidationError):
        await _call(hass, "resource_remove", {"resource": ["/local/x.js"]})


async def test_system(hass: HomeAssistant, hub, tmp_path: Path) -> None:
    await _call(hass, "time_zone_set", {"time_zone": "Europe/Paris"})
    assert hass.config.time_zone == "Europe/Paris"
    with pytest.raises(ServiceValidationError):
        await _call(hass, "time_zone_set", {"time_zone": "Mars/Olympus"})
    assert await async_setup_component(hass, "logger", {})
    await _call(hass, "log_level", {"integration": ["sun"], "level": "debug"})
    import logging

    assert logging.getLogger("homeassistant.components.sun").level == logging.DEBUG
    # Files: only in an allowed folder
    (tmp_path / "a.log").write_text("x")
    (tmp_path / "b.txt").write_text("y")
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    files = (await _call(hass, "file_list", {"path": f"{tmp_path}/*.log"}, True))["files"]
    assert [Path(f["path"]).name for f in files] == ["a.log"]
    assert (await _call(hass, "file_delete", {"path": [str(tmp_path / "a.log")]}, True))["deleted"]
    assert not (tmp_path / "a.log").exists()
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "file_list", {"path": "/etc"}, True)
    assert err.value.translation_key == "admin_path_refused"
    # Media: inside a media folder, never outside it
    hass.config.media_dirs = {"local": str(tmp_path)}
    assert [f["path"] for f in (await _call(hass, "media_list", {"path": "local"}, True))["files"]] == ["local/b.txt"]
    with pytest.raises(ServiceValidationError):
        await _call(hass, "media_delete", {"path": ["local/../../etc/passwd"]}, True)
    await _call(hass, "media_delete", {"path": ["local/b.txt"]})
    assert not (tmp_path / "b.txt").exists()


async def test_unavailable(hass: HomeAssistant, hub) -> None:
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "mqtt_clear_retained", {"topic": "a/#"}, True)
    assert err.value.translation_key == "admin_unsupported"
    with pytest.raises(ServiceValidationError):
        await _call(hass, "assist_preferred", {"pipeline_id": "x"})
    if not await async_setup_component(hass, "labs", {}):
        return  # no Labs before Home Assistant 2025.12
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "labs_set", {"preview_feature": "kitchen.sink", "enabled": True})
    assert err.value.translation_key == "admin_unknown_preview_feature"


async def test_statistics_rows_checked(hass: HomeAssistant, hub) -> None:
    for row in ({"start": "yesterday"}, {"start": "2026-01-01T00:00:00", "mean": "lots"}):
        with pytest.raises(ServiceValidationError) as err:
            await _call(hass, "statistics_import", {"statistic_id": "sensor.x", "has_mean": True, "statistics": [row]})
        assert err.value.translation_key == "admin_refused"


async def test_assist_preferred(hass: HomeAssistant, hub) -> None:
    class Store:
        def __init__(self) -> None:
            self.data = {"home": object(), "other": object()}
            self.preferred = "home"

        def async_set_preferred_item(self, item_id: str) -> None:
            self.preferred = item_id

    class Data:
        pipeline_store = Store()

    hass.data["assist_pipeline"] = Data()
    await _call(hass, "assist_preferred", {"pipeline_id": "other"})
    assert Data.pipeline_store.preferred == "other"
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "assist_preferred", {"pipeline_id": "nope"})
    assert err.value.translation_key == "admin_unknown_pipeline"

"""Updates ignored for good: skipped in Home Assistant, version after version, across restarts."""

from __future__ import annotations

import pytest
from homeassistant.components.update import UpdateEntity
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    MockEntityPlatform,
    mock_restore_cache,
)

from custom_components.system_hub.const import DOMAIN
from custom_components.system_hub.health_events import get as health_events
from custom_components.system_hub.marketplace.ignored import is_ignored
from custom_components.system_hub.panel import _ignored_updates, _marketplace_updates, _system_updates
from custom_components.system_hub.report import _updates as report_updates

DB = "update.db"


class Container(UpdateEntity):
    _attr_should_poll = False

    def __init__(self, uid: str = "db", auto_update: bool = False) -> None:
        self._attr_unique_id = uid
        self._attr_name = uid
        self._attr_installed_version = "1.0"
        self._attr_latest_version = "1.1"
        self._attr_auto_update = auto_update

    def release(self, version: str) -> None:
        self._attr_latest_version = version
        self.async_write_ha_state()


async def _add(hass: HomeAssistant, entity: Container, platform: str = "dockhand") -> Container:
    assert await async_setup_component(hass, "update", {})
    await MockEntityPlatform(hass, domain="update", platform_name=platform).async_add_entities([entity])
    await hass.async_block_till_done()
    return entity


async def _setup(hass: HomeAssistant, ignored: list[str] | None = None) -> MockConfigEntry:
    module = {"scan_interval": 0, **({"ignored_updates": ignored} if ignored else {})}
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=DOMAIN, options={"modules": ["marketplace"], "marketplace": module}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _ignored(entry: MockConfigEntry):
    return entry.runtime_data.marketplace.ignored


async def test_every_version_is_skipped_in_home_assistant(hass, fake_marketplace):
    container = await _add(hass, Container())
    entry = await _setup(hass)
    assert hass.states.get(DB).state == "on"

    assert _ignored(entry).async_ignore(DB, True) == [DB]
    await hass.async_block_till_done()
    state = hass.states.get(DB)
    assert (state.state, state.attributes["skipped_version"]) == ("off", "1.1")
    # Saved with the module's other settings, without a reload
    assert entry.options["marketplace"] == {"scan_interval": 0, "ignored_updates": [DB]}

    container.release("1.2")
    await hass.async_block_till_done()
    state = hass.states.get(DB)
    assert (state.state, state.attributes["skipped_version"]) == ("off", "1.2")
    assert _system_updates(hass) == {"available": [], "up_to_date": {"system": 0, "addon": 0, "device": 0}}
    (row,) = _ignored_updates(hass, _ignored(entry).entities)
    assert (row["entity_id"], row["kind"], row["installed"], row["latest"]) == (DB, "device", "1.0", "1.2")

    # Offered again once no longer ignored
    assert _ignored(entry).async_ignore(DB, False) == []
    await hass.async_block_till_done()
    assert hass.states.get(DB).state == "on"
    container.release("1.3")
    await hass.async_block_till_done()
    assert hass.states.get(DB).state == "on"


async def test_after_a_restart(hass, fake_marketplace):
    """The options hold the list: a version released meanwhile is skipped, whichever starts first."""
    mock_restore_cache(hass, [State(DB, "off", {"skipped_version": "1.0.5"})])
    entry = await _setup(hass, [DB])
    await _add(hass, Container())
    assert hass.states.get(DB).attributes["skipped_version"] == "1.1"
    assert hass.states.get(DB).state == "off"
    # Its settings changed (a reload), the update removed from the list: offered again
    hass.config_entries.async_update_entry(entry, options={"modules": ["marketplace"], "marketplace": {}})
    await hass.async_block_till_done()
    assert hass.states.get(DB).state == "on"


async def test_a_version_skipped_by_the_user_stays_skipped(hass, fake_marketplace):
    await _add(hass, Container())
    entry = await _setup(hass)
    await hass.services.async_call("update", "skip", {"entity_id": DB}, blocking=True)
    _ignored(entry).async_ignore(DB, True)
    _ignored(entry).async_ignore(DB, False)
    await hass.async_block_till_done()
    assert hass.states.get(DB).attributes["skipped_version"] == "1.1"


async def test_ignored_then_not_at_once(hass, fake_marketplace):
    """No longer ignored while its version is being skipped: offered again in the end."""
    await _add(hass, Container())
    entry = await _setup(hass)
    _ignored(entry).async_ignore(DB, True)
    _ignored(entry).async_ignore(DB, False)
    await hass.async_block_till_done()
    assert hass.states.get(DB).state == "on"


async def test_renamed_entity_stays_ignored(hass, fake_marketplace):
    container = await _add(hass, Container())
    entry = await _setup(hass, [DB])
    er.async_get(hass).async_update_entity(DB, new_entity_id="update.renamed")
    await hass.async_block_till_done()
    assert entry.options["marketplace"]["ignored_updates"] == ["update.renamed"]
    container.release("2.0")
    await hass.async_block_till_done()
    assert hass.states.get("update.renamed").state == "off"


async def test_auto_update_is_only_left_out_of_system_hub(hass, fake_marketplace, caplog):
    await _add(hass, Container(auto_update=True))
    entry = await _setup(hass, [DB])
    assert hass.states.get(DB).state == "on"
    assert _system_updates(hass)["available"] == []
    assert report_updates(hass, None) == ("good", "updates_none", {})
    assert _ignored_updates(hass, _ignored(entry).entities)[0]["auto_update"] is True
    assert "Could not" not in caplog.text


async def test_marketplace_update_is_not_counted_nor_announced(hass, fake_marketplace):
    repo = next(r for r in fake_marketplace.repositories.list_installed if r.pending_update)
    await _add(hass, Container(uid=str(repo.data.id)), "marketplace")
    entity_id = er.async_get(hass).async_get_entity_id("update", "marketplace", str(repo.data.id))
    entry = await _setup(hass, [entity_id])
    refresher = entry.runtime_data.marketplace
    refresher.async_start()
    await refresher.async_wait()
    assert refresher.updates == 0
    assert refresher.pending == []
    assert _marketplace_updates(hass, []) == []
    assert _ignored_updates(hass, {entity_id})[0]["kind"] == "repository"


async def test_no_health_event_for_an_ignored_update(hass, fake_marketplace):
    await _setup(hass, [DB])
    events = health_events(hass)
    old, new = State(DB, "off"), State(DB, "on")
    assert not events._update_wanted({"entity_id": DB, "old_state": old, "new_state": new})
    other = {
        "entity_id": "update.other",
        "old_state": State("update.other", "off"),
        "new_state": State("update.other", "on"),
    }
    assert events._update_wanted(other)


@pytest.mark.parametrize("ignore", [True, False])
async def test_command(hass, fake_marketplace, hass_ws_client, ignore):
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, "frontend", {})
    await _add(hass, Container())
    await _setup(hass, [] if ignore else [DB])
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/updates_ignore", "entity_id": DB, "ignore": ignore})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"] == {"ignored": [DB] if ignore else []}
    await hass.async_block_till_done()
    assert hass.states.get(DB).state == ("off" if ignore else "on")
    assert is_ignored(hass, DB) is ignore
    await client.send_json_auto_id({"type": "system_hub/updates_ignore", "entity_id": "light.lamp"})
    assert not (await client.receive_json())["success"]

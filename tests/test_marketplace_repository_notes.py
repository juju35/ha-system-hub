"""Updates: the administrators' notes on the repositories, and the last successful check apart from the last attempt."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.const import DOMAIN
from custom_components.system_hub.marketplace.refresher import STORAGE_KEY as CHECK_KEY
from custom_components.system_hub.marketplace.repository_notes import MAX_NOTE_LENGTH, STORAGE_KEY

from .conftest import make_repo

NOTE = "system_hub/marketplace_note"


async def _setup(hass: HomeAssistant, modules: tuple[str, ...] = ("marketplace",)) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=DOMAIN, options={"modules": list(modules), "marketplace": {"scan_interval": 0}}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _update(hass: HomeAssistant, repo_id: str, latest: str = "2", platform: str = "marketplace") -> str:
    entity_id = (
        er.async_get(hass).async_get_or_create("update", platform, repo_id, suggested_object_id="parcel").entity_id
    )
    hass.states.async_set(entity_id, "on", {"title": "Parcel", "installed_version": "1", "latest_version": latest})
    return entity_id


async def _ask(client, **msg) -> dict:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def _listed(client) -> list[dict]:
    return (await _ask(client, type="system_hub/state"))["result"]["marketplace"]["list"]


async def test_a_note_is_kept_by_repository(hass, fake_marketplace, hass_ws_client, hass_storage) -> None:
    entry = await _setup(hass)
    repo_id = fake_marketplace.repositories.list_installed[1].data.id
    update = _update(hass, repo_id)
    client = await hass_ws_client(hass)
    assert "note" not in (await _listed(client))[0]

    text = "Check the <b>groups</b>"
    answer = await _ask(client, type=NOTE, entity_id=update, text=f"  {text}\n")
    assert answer["result"] == {"note": text}
    assert hass_storage[STORAGE_KEY]["data"] == {"notes": {repo_id: text}}
    assert (await _listed(client))[0]["note"] == text

    # Another version, another entity ID, a restart: still there
    _update(hass, repo_id, latest="3")
    er.async_get(hass).async_update_entity(update, new_entity_id="update.renamed")
    hass.states.async_remove(update)
    _update(hass, repo_id, latest="3")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    listed = (await _listed(client))[0]
    assert (listed["entity_id"], listed["latest"], listed["note"]) == ("update.renamed", "3", text)

    # Cleared with an empty text
    assert (await _ask(client, type=NOTE, entity_id="update.renamed", text=" \n"))["result"] == {"note": ""}
    assert hass_storage[STORAGE_KEY]["data"] == {"notes": {}}
    assert "note" not in (await _listed(client))[0]


async def test_what_is_refused(hass, fake_marketplace, hass_ws_client, hass_read_only_access_token) -> None:
    entry = await _setup(hass)
    update = _update(hass, "12")
    other = _update(hass, "12", platform="zha")
    client = await hass_ws_client(hass)

    async def code(ws=client, **msg) -> str:
        return (await _ask(ws, **{"type": NOTE, "entity_id": update, "text": "x", **msg}))["error"]["code"]

    assert await code(text="x" * (MAX_NOTE_LENGTH + 1)) == "invalid_format"
    assert await code(text=None) == "invalid_format"
    assert await code(entity_id="light.lamp") == "invalid_format"
    assert await code(entity_id=other) == "not_found"
    assert await code(entity_id="update.gone") == "not_found"
    assert await code(await hass_ws_client(hass, hass_read_only_access_token)) == "unauthorized"
    assert entry.runtime_data.marketplace.notes.notes == {}
    assert (await _ask(client, type=NOTE, entity_id=update, text="x" * MAX_NOTE_LENGTH))["success"]


async def test_no_note_with_the_module_off(hass, hass_ws_client) -> None:
    await _setup(hass, ())
    update = _update(hass, "12")
    answer = await _ask(await hass_ws_client(hass), type=NOTE, entity_id=update, text="x")
    assert answer["error"]["code"] == "not_enabled"


async def test_damaged_notes_are_left_out_and_removed_with_the_integration(
    hass, fake_marketplace, hass_storage
) -> None:
    hass_storage[STORAGE_KEY] = {"version": 1, "key": STORAGE_KEY, "data": {"notes": {"1": "Kept", "2": None, "3": ""}}}
    entry = await _setup(hass)
    assert entry.runtime_data.marketplace.notes.notes == {"1": "Kept"}
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert STORAGE_KEY not in hass_storage


async def _check(hass: HomeAssistant, entry: MockConfigEntry):
    refresher = entry.runtime_data.marketplace
    refresher.async_start()
    await refresher.async_wait()
    await hass.async_block_till_done()
    return refresher


async def test_the_last_success_is_kept_when_a_check_fails(
    hass, fake_marketplace, hass_storage, hass_ws_client, freezer
) -> None:
    entry = await _setup(hass)
    refresher = await _check(hass, entry)
    success = refresher.last_success
    assert success is not None
    assert success == refresher.last_check

    freezer.tick(600)
    fake_marketplace.async_get_all_category_repositories.side_effect = RuntimeError("no network")
    await _check(hass, entry)
    assert refresher.state == "error"
    assert (refresher.last_success, refresher.last_check > success) == (success, True)
    stored = hass_storage[CHECK_KEY]["data"]
    assert stored["last_success"] == success.isoformat() != stored["last_check"]

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    told = (await _ask(await hass_ws_client(hass), type="system_hub/state"))["result"]["marketplace"]
    assert (told["last_success"], told["last_check"]) == (success.isoformat(), stored["last_check"])

    fake_marketplace.async_get_all_category_repositories.side_effect = None
    refresher = await _check(hass, entry)
    assert refresher.last_success == refresher.last_check > success


@pytest.mark.parametrize(
    ("github", "broken", "unreachable", "success"),
    [
        (True, 0, set(), True),
        # Some repositories not checked: named apart, the check is a successful one
        (True, 1, set(), True),
        # None of them answered, or a part of the catalog not read (the Marketplace raises nothing for it)
        (True, 3, set(), False),
        (True, 0, {"plugin"}, False),
        (False, 0, {"plugin"}, False),
        # No GitHub account: the catalog is all there is to read
        (False, 0, set(), True),
    ],
)
async def test_what_a_successful_check_is(hass, fake_marketplace, github, broken, unreachable, success) -> None:
    fake_marketplace.github_connected = github
    fake_marketplace.unreachable_categories = unreachable
    for repo in fake_marketplace.repositories.list_installed[:broken]:
        repo.update_repository = AsyncMock(side_effect=RuntimeError("GitHub down"))
    if not github:
        fake_marketplace.repositories.list_installed.append(make_repo("someone/custom", custom=True))
    refresher = await _check(hass, await _setup(hass))
    assert refresher.state == "idle"
    assert refresher.last_check is not None
    assert refresher.last_success == (refresher.last_check if success else None)


async def test_a_success_not_stored_is_unknown(hass, fake_marketplace, hass_storage) -> None:
    """Stored by an earlier version: its last check may have failed, nothing is made of it."""
    at = dt_util.utcnow().isoformat()
    hass_storage[CHECK_KEY] = {"version": 1, "key": CHECK_KEY, "data": {"since": at, "last_check": at, "updates": 1}}
    refresher = (await _setup(hass)).runtime_data.marketplace
    assert refresher.last_check is not None
    assert refresher.last_success is None

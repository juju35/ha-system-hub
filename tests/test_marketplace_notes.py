"""The release notes of a Marketplace update whose repository waits for a restart."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.const import DOMAIN
from custom_components.system_hub.marketplace.notes import async_pending_notes, compile_notes


def _release(tag: str, body: str | None) -> SimpleNamespace:
    return SimpleNamespace(tag_name=tag, name=tag, body=body)


RELEASES = [_release("v4", "Four"), _release("v3", "Three\n"), _release("v2", None), _release("v1", "One")]


@pytest.mark.parametrize(
    ("installed", "latest", "notes"),
    [
        ("v1", "v3", "# v3\n\nThree"),
        ("v2", "v4", "# v4\n\nFour\n\n# v3\n\nThree"),
        # The installed one is not among the releases: the latest one's only
        ("v0", "v4", "# v4\n\nFour"),
        ("v1", "v2", ""),
        ("v4", "v5", ""),
    ],
)
def test_notes_between_the_installed_version_and_the_latest(installed: str, latest: str, notes: str) -> None:
    assert compile_notes(RELEASES, installed, latest) == notes


async def test_notes_read_from_the_marketplace_then_github() -> None:
    data = SimpleNamespace(full_name="x/y", show_beta=True)
    repo = SimpleNamespace(data=data, releases=SimpleNamespace(objects=RELEASES), get_releases=AsyncMock())
    assert await async_pending_notes(repo, "v3", "v4") == "# v4\n\nFour"
    repo.get_releases.assert_not_awaited()
    repo.releases.objects = []
    repo.get_releases.return_value = RELEASES
    assert await async_pending_notes(repo, "v3", "v4") == "# v4\n\nFour"
    repo.get_releases.assert_awaited_once_with(prerelease=True)
    repo.get_releases.side_effect = RuntimeError("GitHub down")
    assert await async_pending_notes(repo, "v3", "v4") == ""


async def test_pending_notes_command(hass: HomeAssistant, hass_ws_client, fake_marketplace) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, options={"modules": []})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    repo = fake_marketplace.repositories.list_installed[0]
    repo.releases = SimpleNamespace(objects=RELEASES)
    registry = er.async_get(hass)
    update = registry.async_get_or_create("update", "marketplace", repo.data.id, suggested_object_id="git_sync")
    hass.states.async_set(update.entity_id, "on", {"installed_version": "v3", "latest_version": "v4"})
    other = registry.async_get_or_create("update", "zha", repo.data.id, suggested_object_id="lamp")
    hass.states.async_set(other.entity_id, "on", {"installed_version": "v3", "latest_version": "v4"})

    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/pending_notes", "entity_id": update.entity_id})
    assert (await client.receive_json())["result"] == {"release_notes": "# v4\n\nFour"}
    for entity_id in (other.entity_id, "update.gone"):
        await client.send_json_auto_id({"type": "system_hub/pending_notes", "entity_id": entity_id})
        assert (await client.receive_json())["error"]["code"] == "not_found"

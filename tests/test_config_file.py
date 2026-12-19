"""system_hub.yaml in the configuration folder, kept in sync both ways with the options."""

from __future__ import annotations

from pathlib import Path

import yaml
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import _async_sync_file, get_config_file
from custom_components.system_hub.config_file import FILE_NAME, ISSUE_FILE_INVALID
from custom_components.system_hub.const import CONF_MODULES, DOMAIN

OPTIONS = {
    CONF_MODULES: [],
    "logs": {"threshold": 10},
    "git_sync": {"repo_path": "", "github_token": "ghp_secret"},
}


def _entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options=OPTIONS)
    entry.add_to_hass(hass)
    return entry


async def test_created_with_the_options_but_no_secret(hass: HomeAssistant, config_file_dir: Path) -> None:
    entry = _entry(hass)
    await _async_sync_file(hass, entry, force=True)
    text = (config_file_dir / FILE_NAME).read_text(encoding="utf-8")
    assert text.startswith("# System Hub configuration")
    assert "ghp_secret" not in text
    doc = yaml.safe_load(text)
    assert doc["logs"] == {"threshold": 10}
    assert "github_token" not in doc["git_sync"]
    # Unchanged: nothing applied
    assert not await _async_sync_file(hass, entry)


async def test_edited_file_applied_and_secret_kept(hass: HomeAssistant, config_file_dir: Path) -> None:
    entry = _entry(hass)
    await _async_sync_file(hass, entry, force=True)
    path = config_file_dir / FILE_NAME
    path.write_text(path.read_text(encoding="utf-8").replace("threshold: 10", "threshold: 15  # mine"), "utf-8")
    assert await _async_sync_file(hass, entry, force=True)
    assert entry.options["logs"]["threshold"] == 15
    assert entry.options["git_sync"]["github_token"] == "ghp_secret"


async def test_saved_in_the_panel_written_back_with_comments(hass: HomeAssistant, config_file_dir: Path) -> None:
    entry = _entry(hass)
    path = config_file_dir / FILE_NAME
    path.write_text("# my notes\nmodules: []\nlogs:\n  threshold: 10  # keep\ngit_sync:\n  repo_path: ''\n", "utf-8")
    await _async_sync_file(hass, entry, force=True)
    new = {**OPTIONS, "logs": {"threshold": 20}}
    assert await get_config_file(hass).async_write(new)
    text = path.read_text(encoding="utf-8")
    assert "# my notes" in text
    assert "threshold: 20  # keep" in text
    assert "ghp_secret" not in text


async def test_invalid_file_left_alone(hass: HomeAssistant, config_file_dir: Path) -> None:
    entry = _entry(hass)
    path = config_file_dir / FILE_NAME
    path.write_text("logs: [1]\n", "utf-8")
    assert not await _async_sync_file(hass, entry, force=True)
    assert entry.options == OPTIONS
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_FILE_INVALID) is not None
    assert not await get_config_file(hass).async_write({**OPTIONS, "logs": {"threshold": 3}})
    assert path.read_text(encoding="utf-8") == "logs: [1]\n"
    path.write_text("modules: []\nlogs:\n  threshold: 11\n", "utf-8")
    assert await _async_sync_file(hass, entry, force=True)
    assert entry.options["logs"]["threshold"] == 11
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_FILE_INVALID) is None


async def test_under_the_domain_key(hass: HomeAssistant, config_file_dir: Path) -> None:
    entry = _entry(hass)
    (config_file_dir / FILE_NAME).write_text("system_hub:\n  modules: []\n  logs:\n    threshold: 9\n", "utf-8")
    assert await _async_sync_file(hass, entry, force=True)
    assert entry.options["logs"]["threshold"] == 9


async def test_saved_in_the_panel_then_reloaded_keeps_the_panel(hass: HomeAssistant, config_file_dir: Path) -> None:
    entry = _entry(hass)
    await _async_sync_file(hass, entry, force=True)
    # The options saved in the panel, the setup that follows reads the file again: the panel wins, written to it
    hass.config_entries.async_update_entry(entry, options={**OPTIONS, "logs": {"threshold": 30}})
    assert not await _async_sync_file(hass, entry, force=True)
    assert entry.options["logs"]["threshold"] == 30
    assert "threshold: 30" in (config_file_dir / FILE_NAME).read_text(encoding="utf-8")

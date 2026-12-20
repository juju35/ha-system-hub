"""Blueprint updates: only the version previewed is written, a copy of the old one kept, and Restore puts it back."""

from __future__ import annotations

import os
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.system_hub.marketplace import blueprints

OLD = """blueprint:
  name: Motion light
  domain: automation
  source_url: https://example.com/motion.yaml
  input:
    light: {}
triggers: []
actions: []
"""
NEW = OLD.replace("    light: {}\n", "    light: {}\n    delay: {}\n")


async def _imported(hass: HomeAssistant, raw: str):
    from homeassistant.components.blueprint.models import Blueprint  # noqa: PLC0415
    from homeassistant.components.blueprint.schemas import BLUEPRINT_SCHEMA  # noqa: PLC0415
    from homeassistant.util.yaml import parse_yaml  # noqa: PLC0415

    class Imported:
        raw_data = raw
        blueprint = Blueprint(parse_yaml(raw), expected_domain="automation", schema=BLUEPRINT_SCHEMA)

    return Imported()


@pytest.fixture
async def folder(hass: HomeAssistant):
    path = hass.config.path("blueprints", "automation", "me")

    def _write() -> None:
        import pathlib  # noqa: PLC0415

        pathlib.Path(path).mkdir(parents=True, exist_ok=True)
        (pathlib.Path(path) / "motion.yaml").write_text(OLD)

    await hass.async_add_executor_job(_write)
    assert await async_setup_component(hass, "automation", {})
    await hass.async_block_till_done()
    return path


async def test_update_keeps_a_copy_and_restores_it(hass: HomeAssistant, folder) -> None:
    fetch = AsyncMock(return_value=await _imported(hass, NEW))
    with patch("homeassistant.components.blueprint.importer.fetch_blueprint_from_url", fetch):
        # The source changed since the preview: nothing written
        with pytest.raises(blueprints.BlueprintError, match="changed"):
            await blueprints.async_update(hass, "automation", "me/motion.yaml", OLD)
        result = await blueprints.async_update(hass, "automation", "me/motion.yaml", NEW)
    assert result["backup"] == ".storage/system_hub_blueprints/automation/me/motion.yaml"
    text = await hass.async_add_executor_job(open, f"{folder}/motion.yaml")
    assert "delay" in await hass.async_add_executor_job(text.read)
    text.close()
    kept = await blueprints.async_backups(hass)
    assert [(b["domain"], b["path"]) for b in kept] == [("automation", "me/motion.yaml")]

    await blueprints.async_restore(hass, "automation", "me/motion.yaml")
    text = await hass.async_add_executor_job(open, f"{folder}/motion.yaml")
    assert "delay" not in await hass.async_add_executor_job(text.read)
    text.close()
    assert await blueprints.async_backups(hass) == []
    with pytest.raises(blueprints.BlueprintError, match="no_backup"):
        await blueprints.async_restore(hass, "automation", "me/motion.yaml")


async def test_paths_outside_the_folder_are_refused(hass: HomeAssistant) -> None:
    for path in ("../secrets.yaml", "/etc/x.yaml", "me/motion.txt"):
        with pytest.raises(blueprints.BlueprintError, match="not_found"):
            await blueprints.async_update(hass, "automation", path, "")
    with pytest.raises(blueprints.BlueprintError, match="not_found"):
        await blueprints.async_restore(hass, "light", "me/motion.yaml")


async def test_a_copy_kept_before_a_removal(hass: HomeAssistant, folder) -> None:
    result = await blueprints.async_keep(hass, "automation", "me/motion.yaml")
    assert result["backup"].endswith("automation/me/motion.yaml")
    await hass.async_add_executor_job(os.remove, f"{folder}/motion.yaml")
    # Removed meanwhile: Restore brings the file back
    await blueprints.async_restore(hass, "automation", "me/motion.yaml")
    assert await hass.async_add_executor_job(os.path.isfile, f"{folder}/motion.yaml")
    with pytest.raises(blueprints.BlueprintError, match="not_found"):
        await blueprints.async_keep(hass, "automation", "me/gone.yaml")

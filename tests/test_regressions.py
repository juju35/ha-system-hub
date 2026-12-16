"""Regression checks for cleanup, recovery and stale state handling."""

import json
import os
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import purge, report
from custom_components.system_hub.git_sync.export import export_dashboards
from custom_components.system_hub.marketplace.refresher import MarketplaceRefresher
from custom_components.system_hub.orphans import leftovers
from custom_components.system_hub.orphans.scanner import OrphanScanner
from custom_components.system_hub.watchdog.core import IntegrationWatchdog


def test_purge_parent(tmp_path):
    card = tmp_path / "www/community/demo/card.js"
    card.parent.mkdir(parents=True)
    card.write_text("demo")
    os.utime(card, (1, 1))
    root, refused = purge.resolve(str(tmp_path), "www")
    assert not refused
    assert purge.resolve(str(tmp_path), "www/community")[1]
    hidden = root / "demo/.git/data"
    hidden.parent.mkdir(parents=True)
    hidden.write_text("demo")
    old = root / "demo/old.js"
    old.write_text("old")
    for path in (old, hidden):
        os.utime(path, (1, 1))
    assert purge.browse(str(tmp_path), "www", 30)["current"]["old_files"] == 1
    assert purge.purge(root, 30, True)["old_files"] == 1
    assert purge.purge(root, 30, False)["deleted"] == 1
    assert card.exists() and hidden.exists() and not old.exists()


def test_export_existing_identical_yaml(tmp_path):
    source, target = tmp_path / "storage", tmp_path / "export"
    source.mkdir()
    target.mkdir()
    dashboard = source / "lovelace"
    dashboard.write_text(json.dumps({"data": {"config": {"views": []}}}))
    mine = target / "lovelace.yaml"
    mine.write_text("views: []\n")
    first = export_dashboards(str(source), str(target), "yaml")
    dashboard.unlink()
    export_dashboards(str(source), str(target), "yaml", first.managed)
    assert mine.exists()


async def test_watchdog_unknown_then_off(hass):
    watch = IntegrationWatchdog(hass, [], timedelta(), 2)
    plug = "switch.demo"
    watch.powered_off.add(plug)
    with patch.object(watch, "_save"), patch.object(watch, "_async_switch_on", new_callable=AsyncMock) as restore:
        hass.states.async_set(plug, "unknown")
        await watch._async_restore_power()
        hass.states.async_set(plug, "off")
        await watch._async_restore_power()
        restore.assert_awaited_once_with(plug)


async def test_backup_age_option(hass):
    hass.config.components.add("backup")
    entry = er.async_get(hass).async_get_or_create(
        "sensor", "backup", "demo", translation_key="last_successful_automatic_backup"
    )
    hass.states.async_set(entry.entity_id, (dt_util.utcnow() - timedelta(days=2)).isoformat())
    data = SimpleNamespace(backup_options={"max_age": 1})
    assert report._backups(hass, data)[0] == "warn"


async def test_yaml_scanner_reason(hass):
    hass.config.components.add("example_local.sensor")
    entity = er.async_get(hass).async_get_or_create("sensor", "example_local", "demo")
    scanner = OrphanScanner(hass, timedelta(), 0, False, [], [])
    assert scanner.async_scan(force=True)
    assert [(o.entity_id, o.reason) for o in scanner.orphans] == [(entity.entity_id, "not_provided")]


async def test_marketplace_started_elsewhere(hass):
    entry = MockConfigEntry(domain="system_hub")
    worker = MarketplaceRefresher(hass, entry, {})
    worker.installing = ["update.demo"]
    hass.states.async_set("update.demo", "on", {"in_progress": True})
    with patch.object(worker, "_async_install_one", new_callable=AsyncMock) as install:
        await worker._async_install(None)
        install.assert_not_awaited()


async def test_blueprint_reference_read_failed(hass, tmp_path):
    blueprint = tmp_path / "blueprints/automation/test/example.yaml"
    blueprint.parent.mkdir(parents=True)
    blueprint.write_text("blueprint: {}")
    with patch("homeassistant.components.automation.automations_with_blueprint", side_effect=RuntimeError):
        assert leftovers._blueprints(hass, tmp_path) == []


async def test_encoded_resource(hass, tmp_path):
    file = tmp_path / "www/my card.js"
    file.parent.mkdir()
    file.write_text("demo")
    collection = Mock(
        async_get_info=AsyncMock(), async_items=Mock(return_value=[{"url": "/local/my%20card.js", "id": "test"}])
    )
    with patch.object(leftovers, "_resources_collection", return_value=collection):
        _, missing = await leftovers._resources(hass, tmp_path)
    files, _ = leftovers._scan_files(tmp_path, "/local/my%20card.js", set())
    assert (missing, files) == ([], [])


async def test_battery_label(hass):
    label = lr.async_get(hass).async_create("Watch")
    entry = MockConfigEntry(domain="system_hub", options={"batteries": {"included_labels": [label.label_id]}})
    entry.add_to_hass(hass)
    with (
        patch.object(leftovers, "_resources", return_value=([], [])),
        patch.object(leftovers, "async_dashboards", return_value=[]),
    ):
        found = await leftovers.async_leftovers(hass, [], force=True, publish=False)
    assert label.label_id not in {row["id"] for row in found["label"]}


async def test_marketplace_install_started_before_retry(hass):
    worker = MarketplaceRefresher(hass, MockConfigEntry(domain="system_hub"), {})
    calls = []

    async def fail(call):
        calls.append(call.data["entity_id"])
        hass.states.async_set("update.demo", "on", {"in_progress": 0})
        raise RuntimeError("Busy")

    hass.states.async_set("update.demo", "on")
    hass.services.async_register("update", "install", fail)
    with (
        patch.object(worker, "_marketplace_available", return_value=True),
        patch("custom_components.system_hub.marketplace.refresher.INSTALL_RETRY_DELAYS", (0,)),
    ):
        await worker._async_install_one("update.demo", "Demo", None)
    assert calls == ["update.demo"]
    assert not worker.install_failed

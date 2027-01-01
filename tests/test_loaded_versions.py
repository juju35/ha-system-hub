"""What the Marketplace installed against what runs."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import IntegrationNotLoaded

from custom_components.system_hub.marketplace.loaded import async_versions

LOADED = "custom_components.system_hub.marketplace.loaded.async_get_loaded_integration"


def _repo(uid: str, name: str, category: str, **data) -> tuple[str, SimpleNamespace]:
    return uid, SimpleNamespace(data=SimpleNamespace(id=uid, full_name=name, category=category, **data))


async def test_integrations_and_cards(hass: HomeAssistant, tmp_path) -> None:
    """An integration against its manifest on disk, a card with the addresses of its resources."""

    def integration(domain: str, loaded: str | None, disk: str | None) -> SimpleNamespace:
        folder = tmp_path / domain
        folder.mkdir()
        if disk is not None:
            (folder / "manifest.json").write_text(disk if disk == "broken" else json.dumps({"version": disk}))
        return SimpleNamespace(domain=domain, version=loaded, file_path=folder)

    running = {
        "waiting": integration("waiting", "2.3.1", "2.4.0"),
        "fine": integration("fine", "1.0.0", "1.0.0"),
        "broken": integration("broken", "1.0.0", "broken"),
        "gone": integration("gone", "1.0.0", None),
    }

    def loaded(_hass: HomeAssistant, domain: str):
        if domain not in running:
            raise IntegrationNotLoaded(domain)
        return running[domain]

    entry = er.async_get(hass).async_get_or_create("update", "marketplace", "1", suggested_object_id="waiting")
    hass.states.async_set(
        entry.entity_id, "off", {"title": "Waiting", "installed_version": "v2.4.0", "latest_version": "v2.4.0"}
    )
    urls = ["/local/community/My-Card/my-card.js?tag=12", "/local/community/other/my-card.js", None]
    resources = SimpleNamespace(async_get_info=AsyncMock(), async_items=lambda: [{"url": url} for url in urls])
    hass.data["lovelace"] = SimpleNamespace(resource_mode="storage", resources=resources)
    repositories = dict(
        [
            _repo("1", "x/waiting", "integration", domain="waiting", installed_version="v2.4.0"),
            _repo("2", "x/fine", "integration", domain="fine", installed_version="1.0.0"),
            _repo("3", "x/broken", "integration", domain="broken"),
            _repo("4", "x/gone", "integration", domain="gone"),
            _repo("5", "x/not-set-up", "integration", domain="not_set_up"),
            _repo("6", "x/odd", "integration", domain="odd"),
            _repo("7", "x/my-card", "plugin", installed_version="v1.2"),
            _repo("8", "x/no-resource", "plugin"),
            _repo("9", "x/theme", "theme"),
        ]
    )
    with patch(LOADED, loaded), patch.object(hass.config, "components", {*running, "odd"}):
        rows = {r["name"]: r for r in await async_versions(hass, repositories)}
        # Resources in YAML: the cards can't be compared
        hass.data["lovelace"] = SimpleNamespace(resource_mode="yaml", resources=resources)
        assert all(r["kind"] == "integration" for r in await async_versions(hass, repositories))
    assert set(rows) == {"Waiting", "x/fine", "x/broken", "x/gone", "x/my-card"}
    assert rows["Waiting"] == {
        "kind": "integration",
        "integration": "waiting",
        "loaded": "2.3.1",
        "entity_id": "update.waiting",
        "name": "Waiting",
        "available": "v2.4.0",
        "installed": "v2.4.0",
        "restart": True,
    }
    assert [rows[name]["restart"] for name in ("x/fine", "x/broken", "x/gone")] == [False] * 3
    assert rows["x/my-card"]["urls"] == [urls[0]]
    assert rows["x/my-card"]["installed"] == "v1.2"

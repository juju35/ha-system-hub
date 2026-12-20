"""Cleanup → Dashboards: resources with their cards, missing pictures, public files of www/, restore points."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.system_hub.orphans import dashboards_review


class _Storage:
    def __init__(self, items):
        self.items = items
        self.async_get_info = AsyncMock()
        self.async_delete_item = AsyncMock(
            side_effect=lambda rid: self.items.remove(next(i for i in self.items if i["id"] == rid))
        )

    def async_items(self):
        return list(self.items)


_Storage.__name__ = "ResourceStorageCollection"


async def test_review_and_removal(hass: HomeAssistant, tmp_path: Path):
    hass.config.config_dir = str(tmp_path)
    www = tmp_path / "www"
    (www / "icons").mkdir(parents=True)
    (www / "icons" / "pump.svg").write_text("<svg/>")
    (www / "bills.pdf").write_bytes(b"%PDF")
    (www / "card-x.js").write_text("x")
    (www / "community" / "c").mkdir(parents=True)
    (www / "community" / "c" / "notes.txt").write_text("x")
    dashboards = [
        {
            "name": "Home",
            "path": "/lovelace",
            "text": '{"type": "custom:button-card", "icon": "/local/icons/pump.svg"} '
            '{"type": "custom:button-card"} {"image": "/local/gone.png"}',
        },
        {"name": "Garage", "path": "/garage", "text": '{"type": "custom:mushroom-light-card"}'},
    ]
    collection = _Storage(
        [
            {"id": "r1", "url": "/hacsfiles/button-card/button-card.js"},
            {"id": "r2", "url": "/hacsfiles/lovelace-mushroom/mushroom.js"},
            {"id": "r3", "url": "/local/mini-graph-card-bundle.js?v=2"},
            {"id": "r4", "url": "/hacsfiles/card-mod/card-mod.js"},
            {"id": "r5", "url": "/local/card-x.js"},
        ]
    )
    with (
        patch.object(dashboards_review, "async_dashboards", AsyncMock(return_value=dashboards)),
        patch.object(dashboards_review, "_resources_collection", return_value=collection),
        patch.object(
            dashboards_review,
            "async_restore_points",
            AsyncMock(
                return_value=[
                    {"id": "p1", "items": [{"kind": "dashboard"}]},
                    {"id": "p2", "items": [{"kind": "automation"}]},
                ]
            ),
        ),
    ):
        result = await dashboards_review.async_review(hass)
        by = {r["id"]: r for r in result["resources"]}
        assert (by["r1"]["verdict"], by["r1"]["cards"]) == ("used", 2)
        assert by["r2"]["verdict"] == "used"
        assert (by["r3"]["verdict"], by["r3"]["removable"]) == ("unused", True)
        # card-mod acts without a card of its own: only to check
        assert (by["r4"]["verdict"], by["r4"]["removable"]) == ("review", False)
        assert [m["url"] for m in result["missing"]] == ["/local/gone.png"]
        # The resource's own file and the Marketplace folder are not listed
        assert [f["path"] for f in result["public"]] == ["bills.pdf"]
        assert [p["id"] for p in result["restore_points"]] == ["p1"]
        await dashboards_review.async_remove_resource(hass, "r3")
        collection.async_delete_item.assert_awaited_once_with("r3")
        with pytest.raises(dashboards_review.DashboardsError, match="in_use"):
            await dashboards_review.async_remove_resource(hass, "r1")


def test_card_name():
    assert dashboards_review._card_name("/local/mini-graph-card-bundle.js?v=2") == "mini-graph-card"
    assert dashboards_review._card_name("/hacsfiles/button-card/button-card.js") == "button-card"

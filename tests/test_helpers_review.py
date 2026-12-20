"""Cleanup → Helpers: a source gone, members gone, a short window, no margin, an empty schedule; changes previewed."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.orphans import helpers_review


def _helper(hass, domain, title, options, entity_id):
    entry = MockConfigEntry(domain=domain, title=title, options=options)
    entry.add_to_hass(hass)
    platform, _, object_id = entity_id.partition(".")
    er.async_get(hass).async_get_or_create(
        platform, domain, entry.entry_id, config_entry=entry, suggested_object_id=object_id
    )
    return entry


async def test_review_and_chain(hass: HomeAssistant):
    hass.states.async_set("sensor.zlinky", "100", {"unit_of_measurement": "kWh", "state_class": "total_increasing"})
    meter = _helper(hass, "utility_meter", "Daily", {"source": "sensor.linky_gone"}, "sensor.daily")
    _helper(hass, "utility_meter", "Weekly", {"source": "sensor.daily"}, "sensor.weekly")
    hass.states.async_set("sensor.daily", "3", {"unit_of_measurement": "kWh"})
    hass.states.async_set("light.a", "on")
    _helper(hass, "group", "Lounge", {"entities": ["light.a", "light.b"]}, "light.lounge")
    _helper(hass, "threshold", "Humid", {"entity_id": "sensor.zlinky", "hysteresis": 0.0}, "binary_sensor.humid")
    hass.states.async_set("schedule.holidays", "off", {"friendly_name": "Holidays"})
    old = dt_util.utcnow() - timedelta(hours=1)
    hass.states.async_set("sensor.slow", "1")
    with patch.object(hass.states.get("sensor.slow"), "last_reported", old, create=True):
        _helper(hass, "statistics", "Mean", {"entity_id": "sensor.slow", "max_age": {"minutes": 1}}, "sensor.mean")
        result = helpers_review.async_review(hass)
    kinds = [(i["kind"], i["title"]) for i in result["items"]]
    assert kinds[:2] == [("source", "Daily"), ("members", "Lounge")]
    assert ("window", "Mean") in kinds and ("margin", "Humid") in kinds and ("empty", "Holidays") in kinds
    weekly = helpers_review.chain(hass, "sensor.weekly")
    assert [link["entity_id"] for link in weekly] == ["sensor.weekly", "sensor.daily", "sensor.linky_gone"]
    assert weekly[-1]["exists"] is False
    # A replacement checked, then applied through the helper's options
    assert helpers_review.preview_source(hass, meter.entry_id, "sensor.zlinky")["fits"] is True
    with patch.object(hass.config_entries, "async_reload", return_value=True):
        await helpers_review.async_replace_source(hass, meter.entry_id, "sensor.linky_gone", "sensor.zlinky")
        assert meter.options["source"] == "sensor.zlinky"
        with pytest.raises(helpers_review.HelpersError, match="changed"):
            await helpers_review.async_replace_source(hass, meter.entry_id, "sensor.linky_gone", "sensor.zlinky")


async def test_members_dropped_in_order(hass: HomeAssistant):
    hass.states.async_set("light.a", "on")
    hass.states.async_set("light.c", "on")
    group = _helper(hass, "group", "Lounge", {"entities": ["light.a", "light.b", "light.c"]}, "light.lounge")
    # Saved, then a reload that fails: said, the options kept
    with patch.object(hass.config_entries, "async_reload", side_effect=RuntimeError("boom")):
        result = await helpers_review.async_drop_members(hass, group.entry_id, ["light.b", "light.a"])
    assert result["reload_failed"] is True
    assert group.options["entities"] == ["light.a", "light.c"]
    lonely = _helper(hass, "group", "Gone", {"entities": ["light.x"]}, "light.gone")
    with pytest.raises(helpers_review.HelpersError, match="would_be_empty"):
        await helpers_review.async_drop_members(hass, lonely.entry_id, ["light.x"])


async def test_a_source_that_does_not_fit(hass: HomeAssistant):
    hass.states.async_set("sensor.temp", "20", {"unit_of_measurement": "°C"})
    meter = _helper(hass, "utility_meter", "Daily", {"source": "sensor.gone"}, "sensor.daily")
    hass.states.async_set("sensor.daily", "3", {"unit_of_measurement": "kWh"})
    check = helpers_review.preview_source(hass, meter.entry_id, "sensor.temp")
    assert check["fits"] is False
    with pytest.raises(helpers_review.HelpersError, match="not_compatible"):
        await helpers_review.async_replace_source(hass, meter.entry_id, "sensor.gone", "sensor.temp")

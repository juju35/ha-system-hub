"""Several sensors of one battery, grouped by hand: one battery everywhere, its most recent reading."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events

from custom_components.system_hub.batteries.const import (
    CONF_BATTERY_GROUPS,
    CONF_BATTERY_TYPES,
    EVENT_LOW,
    EVENT_REPLACED,
    MAX_SOURCES_TO_CHECK,
)
from custom_components.system_hub.batteries.flow import groups_options
from custom_components.system_hub.batteries.monitor import valid_groups

from .conftest import add_battery
from .test_batteries_types import LOW, _setup

LEVEL = {"device_class": "battery", "unit_of_measurement": "%"}


def _batteries(hass: HomeAssistant) -> dict[str, dict]:
    return {b["name"]: b for b in hass.states.get(LOW).attributes["batteries"]}


async def _say(hass: HomeAssistant, entry, entity_id: str, state: str) -> None:
    hass.states.async_set(entity_id, state, LEVEL)
    await hass.async_block_till_done()
    entry.runtime_data.batteries.async_refresh()
    await hass.async_block_till_done()


async def _camera(hass: HomeAssistant, freezer: FrozenDateTimeFactory, rtsp: str, cloud: str, **options):
    """The cloud's reading, then RTSP's ten minutes later."""
    second = add_battery(hass, "Camera cloud", cloud)
    freezer.tick(timedelta(minutes=10))
    first = add_battery(hass, "Camera RTSP", rtsp)
    group = {"name": "Garden camera", "entities": [first, second]}
    entry = await _setup(hass, **{CONF_BATTERY_GROUPS: [group], **options})
    return entry, first, second


async def test_one_battery_counted_once_with_its_latest_reading(hass: HomeAssistant, freezer) -> None:
    entry, first, second = await _camera(hass, freezer, "14", "18", **{CONF_BATTERY_TYPES: {}})
    add_battery(hass, "Door", "80")
    entry.runtime_data.batteries.async_refresh()
    found = _batteries(hass)
    assert set(found) == {"Garden camera", "Door"}
    assert hass.states.get(LOW).state == "1"
    camera = found["Garden camera"]
    assert (camera["entity_id"], camera["level"], camera["low"], camera["disagree"]) == (first, 14, True, False)
    assert [s["entity_id"] for s in camera["sources"]] == [first, second]
    # The time of a reading is not in the attributes of a sensor, which would change with every report
    assert "reported" not in camera["sources"][0]
    assert "sources" not in found["Door"]
    assert "reported" in entry.runtime_data.batteries.batteries[0].as_dict(reported=True)["sources"][0]
    assert entry.runtime_data.batteries.batteries[0].as_row()["sources"] == f"{first} {second}"
    freezer.tick(timedelta(minutes=10))
    await _say(hass, entry, second, "25")
    assert _batteries(hass)["Garden camera"]["level"] == 25


async def test_disagreement_old_and_unavailable_readings(hass: HomeAssistant, freezer) -> None:
    entry, first, second = await _camera(hass, freezer, "14", "61")
    assert _batteries(hass)["Garden camera"]["disagree"] is True
    # An old reading no longer contradicts a recent one, and never counts before it
    freezer.tick(timedelta(hours=25))
    await _say(hass, entry, first, "13")
    camera = _batteries(hass)["Garden camera"]
    assert (camera["level"], camera["disagree"], [s["old"] for s in camera["sources"]]) == (13, False, [False, True])
    # One of them away: the other one counts, however old; away only when they all are
    await _say(hass, entry, first, "unavailable")
    camera = _batteries(hass)["Garden camera"]
    assert (camera["level"], camera["unavailable"], camera["entity_id"]) == (61, False, first)
    await _say(hass, entry, second, "unknown")
    assert _batteries(hass)["Garden camera"]["unavailable"] is True
    assert hass.states.get(LOW).state == "0"


async def test_readings_that_take_turns_neither_replace_the_battery_nor_restart_the_count(
    hass: HomeAssistant, freezer
) -> None:
    low = async_capture_events(hass, EVENT_LOW)
    replaced = async_capture_events(hass, EVENT_REPLACED)
    entry, first, second = await _camera(hass, freezer, "60", "61")
    for n in range(4):
        freezer.tick(timedelta(hours=8))
        await _say(hass, entry, first, str(14 - n))
        since = _batteries(hass)["Garden camera"]["below_since"]
        freezer.tick(timedelta(minutes=5))
        await _say(hass, entry, second, str(61 + n))
        camera = _batteries(hass)["Garden camera"]
        assert (camera["low"], camera["below_since"], camera["due"]) == (False, None, False)
    assert (len(low), len(replaced)) == (1, 0), "told once, and no new battery"
    assert dt_util.utcnow() - dt_util.parse_datetime(since) > timedelta(hours=23), "still counted from the first time"
    # A new battery: both agree again
    await _say(hass, entry, first, "100")
    await _say(hass, entry, second, "99")
    assert len(replaced) == 1


async def test_other_batteries_of_a_grouped_device_are_not_listed_beside_it(hass: HomeAssistant, freezer) -> None:
    from homeassistant.helpers import entity_registry as er  # noqa: PLC0415

    registry = er.async_get(hass)
    entry, first, _second = await _camera(hass, freezer, "50", "50")
    device_id = registry.async_get(first).device_id
    other = registry.async_get_or_create("binary_sensor", "zha", "other", device_id=device_id).entity_id
    hass.states.async_set(other, "on", {"device_class": "battery"})
    entry.runtime_data.batteries.async_refresh()
    assert [b.name for b in entry.runtime_data.batteries.batteries] == ["Garden camera"]


async def test_the_settings_step(hass: HomeAssistant, freezer) -> None:
    first, second = add_battery(hass, "A", "50"), add_battery(hass, "B", "60")
    entry = await _setup(hass)

    async def step(user_input: dict):
        options = hass.config_entries.options
        result = await options.async_init(entry.entry_id, context={"source": "system_hub_panel"})
        result = await options.async_configure(result["flow_id"], {"next_step_id": "batteries_groups"})
        return await options.async_configure(result["flow_id"], user_input)

    result = await step({"sensors": [first]})
    assert result["errors"] == {"sensors": "two_sensors_required"}
    result = await step({"sensors": [first, second], "name": " Camera "})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["batteries"][CONF_BATTERY_GROUPS] == [{"name": "Camera", "entities": [first, second]}]
    assert set(_batteries(hass)) == {"Camera"}
    # Unticked: removed
    await step({"set": []})
    await hass.async_block_till_done()
    assert set(_batteries(hass)) == {"A", "B"}


def test_a_sensor_is_in_one_group_only() -> None:
    current = {CONF_BATTERY_GROUPS: [{"name": "A", "entities": ["a", "b", "c"]}, {"entities": ["d", "e"]}]}
    groups, errors = groups_options(current, {"set": ["a", "d"], "sensors": ["c", "d", "c"]})
    assert (groups, errors) == ([{"name": "A", "entities": ["a", "b"]}, {"entities": ["c", "d"]}], {})


@pytest.mark.parametrize(
    "groups", [None, "x", {}, [None], [{"entities": "ab"}], [{"entities": ["a"]}], [{"entities": [1, 2]}]]
)
def test_groups_written_by_hand_that_are_none(groups) -> None:
    assert valid_groups(groups) == []


async def test_the_lowest_recent_reading_counts_when_asked(hass: HomeAssistant, freezer) -> None:
    """9 % then 18 %, the alert under 10 %: the most recent one hides it, the lowest one tells it."""
    low = async_capture_events(hass, EVENT_LOW)
    replaced = async_capture_events(hass, EVENT_REPLACED)
    cloud = add_battery(hass, "Camera cloud", "9")
    freezer.tick(timedelta(minutes=10))
    rtsp = add_battery(hass, "Camera RTSP", "18")
    group = {"name": "Garden camera", "entities": [rtsp, cloud]}
    entry = await _setup(hass, **{CONF_BATTERY_GROUPS: [group], "threshold": 10})
    camera = _batteries(hass)["Garden camera"]
    assert (camera["level"], camera["low"], camera["disagree"]) == (18, False, False)

    monitor = entry.runtime_data.batteries
    monitor.groups[rtsp] = {**group, "reading": "lowest"}
    monitor.async_refresh()
    camera = _batteries(hass)["Garden camera"]
    assert (camera["level"], camera["low"], camera["entity_id"]) == (9, True, rtsp)
    assert camera["sources"][0]["entity_id"] == cloud, "the one that counts comes first"
    assert len(low) == 1

    # The lowest one away: the other one counts, and its higher level is not a new battery
    await _say(hass, entry, rtsp, "40")
    await _say(hass, entry, cloud, "unavailable")
    camera = _batteries(hass)["Garden camera"]
    assert (camera["level"], camera["low"], camera["unavailable"]) == (40, False, False)
    assert [s["unavailable"] for s in camera["sources"]] == [False, True]
    assert replaced == []
    # Old, it no longer counts either
    await _say(hass, entry, cloud, "9")
    freezer.tick(timedelta(hours=25))
    await _say(hass, entry, rtsp, "39")
    assert _batteries(hass)["Garden camera"]["level"] == 39
    assert replaced == []


def test_the_reading_that_counts_is_set_per_group() -> None:
    a, b = {"name": "A", "entities": ["a", "b"]}, {"entities": ["c", "d"], "reading": "lowest"}
    current = {CONF_BATTERY_GROUPS: [a, b]}
    groups, _ = groups_options(current, {"set": ["a", "c"], "lowest_set": ["a"]})
    assert groups == [{**a, "reading": "lowest"}, {"entities": ["c", "d"]}]
    groups, _ = groups_options(current, {"set": [], "sensors": ["e", "f"], "lowest": True})
    assert groups == [{"entities": ["e", "f"], "reading": "lowest"}]


async def test_a_source_to_check(hass: HomeAssistant, freezer) -> None:
    """One sensor away while the other answers: told apart, still one battery at its level, never low for that."""
    low = async_capture_events(hass, EVENT_LOW)
    entry, first, second = await _camera(hass, freezer, "70", "71")
    add_battery(hass, "Door", "unavailable")
    entry.runtime_data.batteries.async_refresh()

    def told() -> tuple[int, list[dict]]:
        attributes = hass.states.get(LOW).attributes
        return attributes["source_to_check"], attributes["source_to_check_batteries"]

    # A battery of its own that is unavailable is not a source of a group
    assert told() == (0, [])
    for away in ("unavailable", "unknown"):
        await _say(hass, entry, second, away)
        assert told() == (1, [{"name": "Garden camera", "entity_id": first, "sources": [second]}])
        camera = _batteries(hass)["Garden camera"]
        assert (camera["level"], camera["low"], camera["unavailable"]) == (70, False, False)
        assert (hass.states.get(LOW).state, hass.states.get(LOW).attributes["unavailable"]) == ("0", 1)
    # Both lost: the battery is unavailable, and no longer a source to check
    await _say(hass, entry, first, "unavailable")
    assert told() == (0, [])
    assert _batteries(hass)["Garden camera"]["unavailable"] is True
    await _say(hass, entry, second, "69")
    assert told()[1][0]["sources"] == [first]
    await _say(hass, entry, first, "70")
    assert told() == (0, [])
    assert not low


async def test_sources_to_check_are_bounded_and_not_recorded(hass: HomeAssistant) -> None:
    count = MAX_SOURCES_TO_CHECK + 2
    groups = [
        {
            "name": f"Camera {i:02}",
            "entities": [add_battery(hass, f"A{i}", "50"), add_battery(hass, f"B{i}", "unavailable")],
        }
        for i in reversed(range(count))
    ]
    await _setup(hass, **{CONF_BATTERY_GROUPS: groups})
    attributes = hass.states.get(LOW).attributes
    assert attributes["source_to_check"] == count
    names = [b["name"] for b in attributes["source_to_check_batteries"]]
    assert names == [f"Camera {i:02}" for i in range(MAX_SOURCES_TO_CHECK)]
    assert "source_to_check_batteries" in hass.states.get(LOW).state_info["unrecorded_attributes"]

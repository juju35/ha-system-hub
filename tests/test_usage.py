"""Cleanup → Without observed use: unused only on complete sources, the rest to check or used indirectly."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.core import HomeAssistant

from custom_components.system_hub.orphans import usage


def _graph(incomplete=()):
    node = lambda kind, name: {"kind": kind, "name": name, "path": f"/{name}"}  # noqa: E731
    return {
        "nodes": {
            "entity:input_boolean.holidays": node("helper", "Holidays"),
            "entity:sensor.pump_power": node("helper", "Pump power"),
            "entity:script.watering": node("script", "Watering"),
            "entity:light.spot": node("entity", "Spot"),
            "entity:scene.evening": node("scene", "Evening"),
            "entity:input_number.meter": node("helper", "Meter"),
            "entity:input_select.mode": node("helper", "Mode"),
            "entity:input_text.used": node("helper", "Used"),
            "entity:automation.heat": node("automation", "Heat"),
            "entity:group.lounge": node("group", "Lounge"),
            "area:lounge": node("area", "Lounge"),
            "entity:sensor.template": node("helper", "Template"),
        },
        "links": [
            ("entity:input_text.used", "entity:automation.heat", "direct"),
            ("entity:sensor.pump_power", "entity:sensor.template", "possible"),
            ("area:lounge", "entity:group.lounge", "registered"),
            ("area:lounge", "entity:automation.heat", "direct"),
        ],
        "incomplete": bool(incomplete),
        "incomplete_kinds": list(incomplete),
    }


async def _run(hass, graph, yaml=None, settings=({}, "")):
    hass.data.pop(usage.CACHE_KEY, None)
    with (
        patch.object(usage, "async_dependencies", return_value=graph),
        patch.object(usage, "_yaml_text_by_file", return_value=yaml or {}),
        patch.object(usage, "_read_settings", return_value=settings),
    ):
        return await usage.async_usage(hass, force=True)


async def test_verdicts(hass: HomeAssistant):
    yaml = {"packages/garden.yaml": "script:\n  - service: script.watering_zone\n  target: script.watering\n"}
    settings = (
        {"e1": "Utility meter\x00" + '[{"source": "input_number.meter"}]'},
        '{"stat_energy_from": "input_select.mode"}',
    )
    result = await _run(hass, _graph(), yaml, settings)
    by_id = {i["id"]: i for i in result["items"]}
    # Used directly: left out; not a helper, script, scene or group: left out
    assert "input_text.used" not in by_id
    assert "light.spot" not in by_id
    assert "automation.heat" not in by_id
    assert by_id["input_boolean.holidays"]["verdict"] == "unused"
    assert by_id["scene.evening"]["verdict"] == "unused"
    assert [r["code"] for r in by_id["sensor.pump_power"]["reasons"]] == ["dynamic"]
    assert by_id["sensor.pump_power"]["reasons"][0]["detail"] == "Template"
    # Named in a YAML file (word bounded: watering_zone is not watering)
    assert by_id["script.watering"]["reasons"] == [{"code": "yaml", "detail": "packages/garden.yaml"}]
    assert by_id["group.lounge"]["reasons"] == [{"code": "area", "detail": "Lounge · Heat"}]
    assert by_id["input_number.meter"]["verdict"] == "indirect"
    assert by_id["input_number.meter"]["reasons"] == [{"code": "integration", "detail": "Utility meter"}]
    assert by_id["input_select.mode"]["reasons"] == [{"code": "energy", "detail": ""}]
    assert result["totals"] == {"unused": 3, "review": 3, "indirect": 2}
    assert [i["verdict"] for i in result["items"]] == sorted(
        (i["verdict"] for i in result["items"]), key=("unused", "review", "indirect").index
    )


async def test_incomplete_sources_hold_every_verdict(hass: HomeAssistant):
    result = await _run(hass, _graph(incomplete=("dashboard",)))
    holidays = next(i for i in result["items"] if i["id"] == "input_boolean.holidays")
    assert holidays["verdict"] == "review"
    assert holidays["reasons"] == [{"code": "inventory", "detail": "dashboard"}]
    assert result["totals"]["unused"] == 0


async def test_marked_as_checked_until_the_reasons_change(hass: HomeAssistant):
    graph = _graph()
    await _run(hass, graph)
    with (
        patch.object(usage, "async_dependencies", return_value=graph),
        patch.object(usage, "_yaml_text_by_file", return_value={}),
        patch.object(usage, "_read_settings", return_value=({}, "")),
    ):
        assert await usage.async_mark(hass, "sensor.pump_power", True)
        result = await usage.async_usage(hass)
    pump = next(i for i in result["items"] if i["id"] == "sensor.pump_power")
    assert (pump["verdict"], pump["marked"]) == ("unused", True)
    # Another template now names it: to check again
    graph["nodes"]["entity:sensor.other"] = {"kind": "helper", "name": "Other", "path": None}
    graph["links"].append(("entity:sensor.pump_power", "entity:sensor.other", "possible"))
    result = await _run(hass, graph)
    pump = next(i for i in result["items"] if i["id"] == "sensor.pump_power")
    assert (pump["verdict"], pump["marked"]) == ("review", False)
    assert not await usage.async_mark(hass, "sensor.nope", True)

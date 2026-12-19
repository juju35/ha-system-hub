"""Reliability → Outages: offline spells from the recorder, grouped into incidents."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import outages


def test_spells_need_every_entity_down():
    devices = {"plug": ["switch.a", "sensor.a_power"], "lamp": ["light.b"]}
    events = [
        ("switch.a", 100, True),  # one of two: still online
        ("sensor.a_power", 160, True),  # both: offline from 160
        ("switch.a", 400, False),  # one back: online again
        ("light.b", 170, True),
    ]
    found = outages.spells(events, devices, {}, since=0, now=1000)
    assert found == {"plug": [(160, 400)], "lamp": [(170, None)]}


def test_spells_down_before_the_period_and_unchanged():
    devices = {"old": ["sensor.old"]}
    found = outages.spells([], devices, {"sensor.old": -50}, since=0, now=1000)
    assert found == {"old": [(0, None)]}
    # Down before the period: not an incident of it
    assert outages.group(found, [], since=0) == []


def test_group_chains_by_window_and_skips_startups():
    found = {
        "a": [(1000, 1300)],
        "b": [(1040, 1310)],
        "c": [(1090, None)],  # within 60 s of b, not of a: chained
        "d": [(5000, 5100)],  # alone
        "e": [(9010, 9020)],  # 10 s after a start: Home Assistant loading
    }
    groups = outages.group(found, starts=[9000], since=0)
    assert [[m[0] for m in g] for g in groups] == [["d"], ["a", "b", "c"]]


def _device(hass, entry, name, via=None, entities=1):
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("demo", name)}, name=name)
    if via is not None:
        # via_device_id: the via_device parameter is deprecated in newer releases
        device = devices.async_update_device(device.id, via_device_id=via.id)
    registry = er.async_get(hass)
    ids = [
        registry.async_get_or_create("sensor", "demo", f"{name}-{i}", device_id=device.id, config_entry=entry).entity_id
        for i in range(entities)
    ]
    return device, ids


async def test_incidents_from_the_recorder(recorder_mock, hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

    entry = MockConfigEntry(domain="demo", title="Zigbee")
    entry.add_to_hass(hass)
    hub, _ = _device(hass, entry, "Coordinator")
    router, router_ids = _device(hass, entry, "Kitchen plug", via=hub, entities=2)
    _, bulb_ids = _device(hass, entry, "Hall bulb", via=router)
    alone, alone_ids = _device(hass, entry, "Garage sensor")
    for entity_id in [*router_ids, *bulb_ids, *alone_ids]:
        hass.states.async_set(entity_id, "1")
    await async_wait_recording_done(hass)
    # Past the minutes after the test's start (the recorder's run)
    freezer.tick(timedelta(minutes=10))
    for entity_id in router_ids:
        hass.states.async_set(entity_id, "unavailable")
    freezer.tick(timedelta(seconds=20))
    hass.states.async_set(bulb_ids[0], "unavailable")
    await async_wait_recording_done(hass)
    freezer.tick(timedelta(minutes=5))
    for entity_id in [*router_ids, *bulb_ids]:
        hass.states.async_set(entity_id, "2")
    freezer.tick(timedelta(hours=2))
    hass.states.async_set(alone_ids[0], "unavailable")
    await async_wait_recording_done(hass)

    result = await outages.async_outages(hass, force=True)
    assert result["available"]
    single, shared = result["incidents"]
    assert single["kind"] == "single" and single["ongoing"] and single["first"] == alone.id
    assert shared["kind"] == "shared" and not shared["ongoing"]
    assert [d["name"] for d in shared["devices"]] == ["Kitchen plug", "Hall bulb"]
    assert shared["spread"] == 20
    assert shared["upstream"]["name"] == "Coordinator" and shared["upstream"]["count"] == 2
    assert shared["integration"] == {"domain": "demo", "title": "Zigbee", "count": 2, "total": 4}
    assert shared["sentinel"]["on"] is False

    history = await outages.async_device_history(hass, router.id)
    assert history["disconnects"] == 1
    assert history["first_times"] == 1
    assert [p["name"] for p in history["peers"]] == ["Hall bulb"]
    assert history["peers"][0]["after"] == 20
    assert 99 < history["availability"] < 100
    assert hub.id not in {d["id"] for i in result["incidents"] for d in i["devices"]}


async def test_logs_and_sentinel_explain_an_incident(hass: HomeAssistant):
    entry = MockConfigEntry(domain="zha", title="Zigbee")
    entry.add_to_hass(hass)
    plug, _ = _device(hass, entry, "Kitchen plug")
    now = dt_util.utcnow().timestamp()
    record = SimpleNamespace(
        name="homeassistant.components.zha.core",
        first_occurred=now - 30,
        timestamp=now + 20,
        count=3,
        level="ERROR",
        message=["Failed to deliver message: MAC_NO_ACK"],
    )
    hass.data["system_log"] = SimpleNamespace(records={"k": record})
    cycle = SimpleNamespace(device_id=plug.id, switch="switch.kitchen", delay=timedelta(minutes=15), min_devices=4)
    watchdog = SimpleNamespace(
        history=[
            {"kind": "reloaded", "at": dt_util.utc_from_timestamp(now + 60).isoformat(), "entry_id": entry.entry_id}
        ],
        power_cycles=[cycle],
        paused=False,
    )
    hub = MockConfigEntry(domain="system_hub")
    hub.add_to_hass(hass)
    hub.runtime_data = SimpleNamespace(watchdog=watchdog)
    snap = {
        "available": True,
        "now": now + 120,
        "since": now - 86400,
        "spells": {plug.id: [(now, None)]},
        "starts": [],
        "plug_of": {},
        "plug_history": {},
    }
    with patch.object(outages, "async_snapshot", return_value=snap):
        result = await outages.async_outages(hass)
    incident = result["incidents"][0]
    assert incident["logs"][0]["count"] == 3
    assert incident["logs"][0]["message"].startswith("Failed to deliver")
    sentinel = incident["sentinel"]
    assert [a["kind"] for a in sentinel["actions"]] == ["reloaded"]
    rule = sentinel["rules"][0]
    assert (rule["delay"], rule["threshold"], rule["offline"]) == (900, 4, 1)
    assert rule["due"] == dt_util.utc_from_timestamp(now + 900).isoformat()


async def test_a_plug_off_on_purpose_is_no_outage(hass: HomeAssistant):
    entry = MockConfigEntry(domain="demo")
    entry.add_to_hass(hass)
    tv, _ = _device(hass, entry, "TV")
    now = dt_util.utcnow().timestamp()
    off = SimpleNamespace(state="off", last_changed=dt_util.utc_from_timestamp(now - 5))
    snap = {
        "available": True,
        "now": now + 60,
        "since": now - 86400,
        "spells": {tv.id: [(now, None)]},
        "starts": [],
        "plug_of": {tv.id: "switch.tv"},
        "plug_history": {"switch.tv": [off]},
    }
    with patch.object(outages, "async_snapshot", return_value=snap):
        incident = (await outages.async_outages(hass))["incidents"][0]
    assert incident["kind"] == "powered_off"
    assert incident["plug"]["switch"] == "switch.tv"
    assert incident["logs"] == []


async def test_without_the_recorder(hass: HomeAssistant):
    result = await outages.async_outages(hass, force=True)
    assert result == {"available": False, "days": 7, "window": 60, "incidents": [], "total": 0}

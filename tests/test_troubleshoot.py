"""Targeted troubleshooting: the steps offered per integration, a step run, an outcome kept."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.system_hub import troubleshoot


def _device(hass, domain, name, entry=None, unique_ids=("state",)):
    entry = entry or MockConfigEntry(domain=domain)
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(domain, name)}, name=name
    )
    registry = er.async_get(hass)
    ids = []
    for uid in unique_ids:
        platform_domain = "button" if uid.endswith(".ping") else "sensor"
        ids.append(
            registry.async_get_or_create(
                platform_domain, domain, f"{name}-{uid}", device_id=device.id, config_entry=entry
            ).entity_id
        )
    return entry, device, ids


def _ids(steps):
    return [s["id"] for s in steps]


async def test_steps_per_integration(hass: HomeAssistant):
    _, matter, _ = _device(hass, "matter", "lamp")
    steps, _ = troubleshoot.async_steps(hass, matter.id)
    assert _ids(steps) == ["matter_ping", "matter_interview"]
    assert steps[0]["ws"] == {"type": "matter/ping_node", "device_id": matter.id}

    _, zwave, _ = _device(hass, "zwave_js", "lock", unique_ids=("state", "1.5.ping"))
    steps, _ = troubleshoot.async_steps(hass, zwave.id)
    assert _ids(steps) == ["zwave_ping", "zwave_interview"]
    assert steps[1]["subscribe"]["type"] == "zwave_js/refresh_node_info"

    entry = MockConfigEntry(domain="zha")
    entry.add_to_hass(hass)
    zigbee = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("zha", "00:11:22:33:44:55:66:77")}, name="plug"
    )
    steps, shared = troubleshoot.async_steps(hass, zigbee.id)
    assert (_ids(steps), shared) == (["zha_read", "zha_reconfigure"], 0)
    assert steps[0]["zha"] == {"ieee": "00:11:22:33:44:55:66:77"}
    assert steps[1]["subscribe"] == {"type": "zha/devices/reconfigure", "ieee": "00:11:22:33:44:55:66:77"}
    with pytest.raises(troubleshoot.TroubleshootError, match="not_offered"):
        await troubleshoot.async_run(hass, zigbee.id, "zha_read")
    kept = await troubleshoot.async_record(hass, zigbee.id, "zha_reconfigure", "ok")
    assert kept["step"] == "zha_reconfigure"

    # One device in its entry: the reload is offered; shared with two more: it is not, and the count says why
    _, alone, _ = _device(hass, "esphome", "sensor-1")
    steps, shared = troubleshoot.async_steps(hass, alone.id)
    assert (_ids(steps), shared) == (["refresh", "reload"], 0)
    hub, first, _ = _device(hass, "hue", "bulb-1")
    _device(hass, "hue", "bulb-2", entry=hub)
    _device(hass, "hue", "bulb-3", entry=hub)
    steps, shared = troubleshoot.async_steps(hass, first.id)
    assert (_ids(steps), shared) == (["refresh"], 2)

    with pytest.raises(troubleshoot.TroubleshootError, match="not_found"):
        troubleshoot.async_steps(hass, "nope")


async def test_zha_address_beside_longer_identifiers(hass: HomeAssistant):
    entry = MockConfigEntry(domain="zha")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("other", "a", 1, 48, 1), ("zha", "00:11:22:33:44:55:66:77", 1)},
        name="plug",
    )
    steps, _ = troubleshoot.async_steps(hass, device.id)
    assert steps[0]["zha"] == {"ieee": "00:11:22:33:44:55:66:77"}


async def test_refresh_reads_the_entities_again(hass: HomeAssistant):
    _, device, ids = _device(hass, "esphome", "plug", unique_ids=("power", "switch"))
    hass.states.async_set(ids[0], "unavailable")
    hass.states.async_set(ids[1], "unavailable")

    def answer(call: ServiceCall) -> None:
        assert sorted(call.data["entity_id"]) == sorted(ids)
        for entity_id in ids:
            hass.states.async_set(entity_id, "on")

    hass.services.async_register("homeassistant", "update_entity", answer)
    outcome = await troubleshoot.async_run(hass, device.id, "refresh", settle=0)
    assert (outcome["result"], outcome["before"], outcome["after"], outcome["total"]) == ("recovered", 2, 0, 2)

    plan = await troubleshoot.async_plan(hass, device.id)
    assert [h["result"] for h in plan["history"]] == ["recovered"]
    assert plan["down"] == 0


async def test_zwave_ping_presses_the_button(hass: HomeAssistant):
    _, device, ids = _device(hass, "zwave_js", "lock", unique_ids=("state", "1.5.ping"))
    hass.states.async_set(ids[0], "unavailable")
    calls = async_mock_service(hass, "button", "press")
    outcome = await troubleshoot.async_run(hass, device.id, "zwave_ping", settle=0)
    assert calls[0].data["entity_id"] == ids[1]
    assert outcome["result"] == "still_down"


async def test_reload_and_its_failure_are_kept(hass: HomeAssistant):
    entry, device, _ = _device(hass, "esphome", "plug")
    with patch.object(hass.config_entries, "async_reload", return_value=False) as reload:
        outcome = await troubleshoot.async_run(hass, device.id, "reload", settle=0)
    reload.assert_called_once_with(entry.entry_id)
    assert (outcome["result"], outcome["error"]) == ("failed", "reload_failed")
    with patch.object(hass.config_entries, "async_reload", side_effect=RuntimeError("busy")):
        outcome = await troubleshoot.async_run(hass, device.id, "reload", settle=0)
    assert outcome["error"] == "busy"
    history = (await troubleshoot.async_plan(hass, device.id))["history"]
    assert [h["error"] for h in history] == ["busy", "reload_failed"]


async def test_a_step_not_offered_is_refused(hass: HomeAssistant):
    hub, first, _ = _device(hass, "hue", "bulb-1")
    _device(hass, "hue", "bulb-2", entry=hub)
    with pytest.raises(troubleshoot.TroubleshootError, match="not_offered"):
        await troubleshoot.async_run(hass, first.id, "reload", settle=0)
    _, matter, _ = _device(hass, "matter", "lamp")
    # A Matter step runs through the integration's own command, from the panel: only its outcome comes here
    with pytest.raises(troubleshoot.TroubleshootError, match="not_offered"):
        await troubleshoot.async_run(hass, matter.id, "matter_ping", settle=0)
    with pytest.raises(troubleshoot.TroubleshootError, match="not_offered"):
        await troubleshoot.async_record(hass, first.id, "refresh", "ok")
    with pytest.raises(troubleshoot.TroubleshootError, match="bad_result"):
        await troubleshoot.async_record(hass, matter.id, "matter_ping", "great")


async def test_history_keeps_the_last_ten(hass: HomeAssistant):
    _, matter, _ = _device(hass, "matter", "lamp")
    for i in range(12):
        await troubleshoot.async_record(hass, matter.id, "matter_ping", "no_answer" if i % 2 else "ok", error="x" * 300)
    history = (await troubleshoot.async_plan(hass, matter.id))["history"]
    assert len(history) == troubleshoot.KEEP
    assert history[0]["result"] == "no_answer"
    assert len(history[0]["error"]) == 200


async def test_websocket_commands(hass: HomeAssistant, hass_ws_client):
    from homeassistant.setup import async_setup_component

    from custom_components.system_hub import panel_insights

    assert await async_setup_component(hass, "websocket_api", {})
    panel_insights.async_register(hass)
    _, matter, _ = _device(hass, "matter", "lamp")
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/troubleshoot", "device_id": matter.id})
    reply = await client.receive_json()
    assert [s["id"] for s in reply["result"]["steps"]] == ["matter_ping", "matter_interview"]
    await client.send_json(
        {
            "id": 2,
            "type": "system_hub/troubleshoot_record",
            "device_id": matter.id,
            "step": "matter_interview",
            "result": "started",
        }
    )
    assert (await client.receive_json())["result"]["result"] == "started"
    await client.send_json(
        {"id": 3, "type": "system_hub/troubleshoot_run", "device_id": matter.id, "step": "matter_ping"}
    )
    assert (await client.receive_json())["error"]["code"] == "not_offered"
    await client.send_json({"id": 4, "type": "system_hub/troubleshoot", "device_id": "nope"})
    assert (await client.receive_json())["error"]["code"] == "not_found"


async def test_reach_opens_a_connection_to_the_device(hass: HomeAssistant):
    entry = MockConfigEntry(domain="shelly", data={"host": "192.168.1.40", "port": 80})
    _, shelly, _ = _device(hass, "shelly", "plug", entry=entry)
    steps, _ = troubleshoot.async_steps(hass, shelly.id)
    assert _ids(steps) == ["reach", "refresh", "reload"]
    assert steps[0]["address"] == "192.168.1.40:80"

    with patch.object(troubleshoot, "_reach", return_value=(True, 12)) as reach:
        kept = await troubleshoot.async_run(hass, shelly.id, "reach")
    reach.assert_called_once_with("192.168.1.40", 80)
    assert (kept["result"], kept["address"], kept["ms"]) == ("ok", "192.168.1.40:80", 12)
    with patch.object(troubleshoot, "_reach", return_value=(False, None)):
        kept = await troubleshoot.async_run(hass, shelly.id, "reach")
    assert kept["result"] == "no_answer" and "ms" not in kept


async def test_reach_only_for_the_device_own_local_address(hass: HomeAssistant):
    # A cloud host says nothing about the device
    _, cloud, _ = _device(
        hass, "netatmo", "station", entry=MockConfigEntry(domain="netatmo", data={"host": "api.netatmo.com"})
    )
    assert "reach" not in _ids(troubleshoot.async_steps(hass, cloud.id)[0])
    # A hub's host, with several devices on its entry, is not the device's
    hub = MockConfigEntry(domain="hue", data={"host": "192.168.1.2"})
    _, bulb, _ = _device(hass, "hue", "bulb", entry=hub)
    _device(hass, "hue", "other", entry=hub)
    assert "reach" not in _ids(troubleshoot.async_steps(hass, bulb.id)[0])
    # Its configuration URL on the local network
    registry = dr.async_get(hass)
    registry.async_update_device(bulb.id, configuration_url="https://camera.local:8443/setup")
    steps, _ = troubleshoot.async_steps(hass, bulb.id)
    assert steps[0] == {"id": "reach", "kind": "check", "address": "camera.local:8443"}
    registry.async_update_device(bulb.id, configuration_url="homeassistant://config/devices")
    assert "reach" not in _ids(troubleshoot.async_steps(hass, bulb.id)[0])


@pytest.mark.parametrize(
    ("host", "local"),
    [
        ("192.168.1.4", True),
        ("10.0.0.2", True),
        ("fe80::1", True),
        ("printer", True),
        ("nas.lan", True),
        ("8.8.8.8", False),
        ("127.0.0.1", False),
        ("example.com", False),
        ("http://192.168.1.4", False),
        ("homeassistant:8123", False),
    ],
)
def test_local_addresses(host, local):
    assert troubleshoot._local(host) is local


async def test_reach_answers_even_when_the_port_is_closed():
    writer = MagicMock(wait_closed=AsyncMock())
    with patch("asyncio.open_connection", AsyncMock(return_value=(None, writer))):
        assert (await troubleshoot._reach("192.168.1.4", 80))[0] is True
    writer.close.assert_called_once()
    # Refused: the device answered, its port is closed
    with patch("asyncio.open_connection", AsyncMock(side_effect=ConnectionRefusedError)):
        assert (await troubleshoot._reach("192.168.1.4", 80))[0] is True
    with patch("asyncio.open_connection", AsyncMock(side_effect=OSError("no route"))):
        assert await troubleshoot._reach("192.168.1.4", 80) == (False, None)
    with patch("asyncio.open_connection", AsyncMock(side_effect=TimeoutError)):
        assert await troubleshoot._reach("192.168.1.4", 80) == (False, None)


async def test_reach_after_an_ipv6_host_in_brackets(hass: HomeAssistant):
    entry = MockConfigEntry(domain="shelly", data={"host": "[fe80::12]", "port": 80})
    _, shelly, _ = _device(hass, "shelly", "plug6", entry=entry)
    steps, _ = troubleshoot.async_steps(hass, shelly.id)
    assert steps[0]["address"] == "fe80::12:80"

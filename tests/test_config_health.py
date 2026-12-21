"""Configuration tab: automations and scripts not loaded, integrations to sign in again, retrying or failed."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import config_health
from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.watchdog.core import IntegrationWatchdog


async def test_configuration(hass: HomeAssistant, hass_ws_client) -> None:
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {"id": "fine", "alias": "Fine", "triggers": [{"trigger": "event", "event_type": "x"}], "actions": []},
                {"id": "wake", "alias": "Wake up", "triggers": [{"trigger": "nope"}], "actions": []},
            ]
        },
    )
    retrying = MockConfigEntry(domain="tuya", title="Tuya")
    retrying.add_to_hass(hass)
    retrying.mock_state(hass, ConfigEntryState.SETUP_RETRY, "Timeout connecting")
    failed = MockConfigEntry(domain="broken", title="Broken")
    failed.add_to_hass(hass)
    failed.mock_state(hass, ConfigEntryState.SETUP_ERROR)
    disabled = MockConfigEntry(domain="off", title="Off", disabled_by=ConfigEntryDisabler.USER)
    disabled.add_to_hass(hass)
    disabled.mock_state(hass, ConfigEntryState.SETUP_ERROR)
    # A discovery ignored stays not loaded, on purpose: not a problem
    ignored = MockConfigEntry(domain="hue", title="Ignored bridge", source="ignore")
    ignored.add_to_hass(hass)
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: []})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    state = config_health.async_state(hass)
    assert [a["name"] for a in state["automations"]] == ["Wake up"]
    assert state["automations"][0]["edit"] == "/config/automation/edit/wake"
    assert state["automations"][0]["error"]
    problems = {i["title"]: (i["problem"], i["reason"]) for i in state["integrations"]}
    assert problems == {"Tuya": ("retrying", "Timeout connecting"), "Broken": ("setup_error", None)}
    assert state["tone"] == "bad"
    watchdog = IntegrationWatchdog(hass, ["tuya", "broken"], timedelta(minutes=5), 3)
    assert [i["problem"] for i in config_health.async_state(hass, watchdog)["integrations"]] == ["setup_error"]
    # A reauthentication waiting comes first
    with patch.object(
        MockConfigEntry,
        "async_get_active_flows",
        lambda self, _hass, sources: iter([{"flow_id": "x"}] if self is retrying else []),
    ):
        assert config_health.async_state(hass, watchdog)["integrations"][0] == {
            "entry_id": retrying.entry_id,
            "domain": "tuya",
            "title": "Tuya",
            "problem": "reauth",
            "reason": "Timeout connecting",
        }
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/state"})
    result = (await client.receive_json())["result"]
    assert [a["name"] for a in result["configuration"]["automations"]] == ["Wake up"]


async def test_watchdog_ignored_retries(hass: HomeAssistant) -> None:
    tv = MockConfigEntry(domain="androidtv_remote", title="TV")
    bridge = MockConfigEntry(domain="hue", title="Bridge")
    other = MockConfigEntry(domain="hue", title="Other bridge")
    for entry in (tv, bridge):
        entry.add_to_hass(hass)
        entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    watchdog = IntegrationWatchdog(hass, [tv.domain], timedelta(minutes=5), 3, ignored_entries=[bridge.entry_id])
    assert config_health.async_state(hass, watchdog)["tone"] == "good"
    assert len(config_health.async_state(hass)["integrations"]) == 2
    other.add_to_hass(hass)
    other.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    state = config_health.async_state(hass, watchdog)
    assert [i["entry_id"] for i in state["integrations"]] == [other.entry_id]
    assert state["tone"] == "warn"


async def test_panel_watchdog_exclusions(hass: HomeAssistant, hass_ws_client) -> None:
    assert await async_setup_component(hass, "frontend", {})
    tv = MockConfigEntry(domain="androidtv_remote", title="TV")
    bridge = MockConfigEntry(domain="hue", title="Bridge")
    for entry in (tv, bridge):
        entry.add_to_hass(hass)
        entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    hub = MockConfigEntry(
        domain=DOMAIN,
        options={
            CONF_MODULES: ["watchdog"],
            "watchdog": {"ignored_integrations": [tv.domain], "ignored_entries": [bridge.entry_id]},
        },
    )
    hub.add_to_hass(hass)
    assert await hass.config_entries.async_setup(hub.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/state"})
    configuration = (await client.receive_json())["result"]["configuration"]
    assert configuration["integrations"] == []
    assert configuration["tone"] == "good"

    bridge.mock_state(hass, ConfigEntryState.SETUP_ERROR)
    await client.send_json_auto_id({"type": "system_hub/state"})
    configuration = (await client.receive_json())["result"]["configuration"]
    assert [(i["entry_id"], i["problem"]) for i in configuration["integrations"]] == [(bridge.entry_id, "setup_error")]
    assert configuration["tone"] == "bad"

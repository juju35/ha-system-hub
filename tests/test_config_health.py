"""Configuration tab: automations and scripts not loaded, integrations to sign in again, retrying or failed."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import config_health
from custom_components.system_hub.const import CONF_MODULES, DOMAIN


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
    # A reauthentication waiting comes first
    with patch.object(
        MockConfigEntry,
        "async_get_active_flows",
        lambda self, _hass, sources: iter([{"flow_id": "x"}] if self is retrying else []),
    ):
        assert config_health.async_state(hass)["integrations"][0] == {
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

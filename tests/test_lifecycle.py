"""4.20.0: the life of a Cleanup finding: snoozed, excluded by a rule, new, back, cleared, notified."""

from __future__ import annotations

import time
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import alerts
from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.orphans import lifecycle

AUTOMATIONS = [
    {
        "id": "evening",
        "alias": "Evening",
        "triggers": [{"trigger": "state", "entity_id": "light.kitchen"}],
        "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.salon"}}],
    },
    {
        "id": "test_lamp",
        "alias": "Test lamp",
        "triggers": [{"trigger": "state", "entity_id": "light.kitchen"}],
        "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.attic"}}],
    },
]


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    assert await async_setup_component(hass, "light", {})
    hass.states.async_set("light.kitchen", "on")
    assert await async_setup_component(hass, "automation", {"automation": AUTOMATIONS})
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["orphans"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def test_alert_defaults() -> None:
    chosen = alerts.settings({})
    assert chosen["cleanup_appeared"] == {"persistent": True}
    assert chosen["cleanup_cleared"] == {"persistent": False}
    assert alerts.settings({"cleanup_cleared": {"persistent": True}})["cleanup_cleared"] == {"persistent": True}


async def test_snooze_rules_and_hidden(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    client = await hass_ws_client(hass)

    async def ws(msg: dict) -> dict:
        await client.send_json_auto_id(msg)
        return await client.receive_json()

    result = (await ws({"type": "system_hub/references", "force": True}))["result"]
    keys = {r["key"]: r for i in result["items"] for r in i["refs"]}
    assert set(keys) == {"automation.evening|light.salon", "automation.test_lamp|light.attic"}
    assert result["hidden"] == []

    # Snoozed for 7 days: hidden with its end, back once that passed
    salon = keys["automation.evening|light.salon"]
    assert (await ws({"type": "system_hub/references_snooze", "key": salon["key"], "fp": salon["fp"], "days": 7}))[
        "success"
    ]
    result = (await ws({"type": "system_hub/references"}))["result"]
    [hidden] = result["hidden"]
    assert hidden["key"] == salon["key"]
    assert hidden["reason"] == "snoozed"
    assert hidden["until"] > time.time() + 6 * 86400
    assert result["count"] == 1
    with patch("custom_components.system_hub.orphans.lifecycle.time.time", return_value=time.time() + 8 * 86400):
        assert (await ws({"type": "system_hub/references"}))["result"]["count"] == 2

    # Until it changes: hidden while its fingerprint holds
    await ws({"type": "system_hub/references_snooze", "key": salon["key"], "fp": salon["fp"], "days": None})
    assert (await ws({"type": "system_hub/references"}))["result"]["hidden"][0]["until"] is None
    await ws({"type": "system_hub/references_snooze", "key": salon["key"], "fp": "something else", "days": None})
    assert (await ws({"type": "system_hub/references"}))["result"]["hidden"] == []
    # Woken up
    await ws({"type": "system_hub/references_snooze", "key": salon["key"], "fp": salon["fp"], "days": 30})
    await ws({"type": "system_hub/references_snooze", "key": salon["key"], "snooze": False})
    assert (await ws({"type": "system_hub/references"}))["result"]["hidden"] == []

    # A rule by source (wildcards), then by label, then by type
    response = await ws(
        {"type": "system_hub/references_rule", "rule": {"type": "source", "value": "automation.test_*"}}
    )
    assert response["result"]["rules"] == [{"type": "source", "value": "automation.test_*"}]
    result = (await ws({"type": "system_hub/references"}))["result"]
    assert [(h["key"], h["reason"], h["rule"]) for h in result["hidden"]] == [
        ("automation.test_lamp|light.attic", "rule", {"type": "source", "value": "automation.test_*"})
    ]
    assert result["rules"] == [{"type": "source", "value": "automation.test_*"}]
    await ws(
        {"type": "system_hub/references_rule", "rule": {"type": "source", "value": "automation.test_*"}, "add": False}
    )
    label = lr.async_get(hass).async_create("Testing")
    er.async_get(hass).async_update_entity("automation.evening", labels={label.label_id})
    await ws({"type": "system_hub/references_rule", "rule": {"type": "label", "value": "testing"}})
    hidden = (await ws({"type": "system_hub/references"}))["result"]["hidden"]
    assert [h["key"] for h in hidden] == ["automation.evening|light.salon"]
    await ws({"type": "system_hub/references_rule", "rule": {"type": "check", "value": "entity"}})
    assert (await ws({"type": "system_hub/references"}))["result"]["count"] == 0
    state = (await ws({"type": "system_hub/state"}))["result"]
    assert state["orphans"]["broken"] == 0
    # Kept by the settings of the module saved from the options flow
    assert entry.options["orphans"][lifecycle.CONF_RULES][-1] == {"type": "check", "value": "entity"}


async def test_followed_new_back_cleared(hass: HomeAssistant) -> None:
    fired = []
    hass.bus.async_listen(alerts.EVENT_ALERT, fired.append)
    # The first scan only records what is there
    states = await lifecycle.async_follow(hass, {"a": "Evening · light.salon"})
    assert states == {"a": {"new": False, "times": 1}}
    await hass.async_block_till_done()
    assert fired == []
    states = await lifecycle.async_follow(hass, {"a": "Evening · light.salon", "b": "Night · light.hall"})
    assert states["b"] == {"new": True, "times": 1}
    await hass.async_block_till_done()
    assert [e.data["kind"] for e in fired] == ["cleanup_appeared"]
    assert fired[0].data["names"] == ["Night · light.hall"]
    assert fired[0].data["persistent"] is True
    # b fixed, a snoozed (hidden on purpose): only b is cleared, and the cleared alert goes nowhere by default
    await lifecycle.async_follow(hass, {}, {"a"})
    await hass.async_block_till_done()
    assert fired[-1].data["kind"] == "cleanup_cleared"
    assert fired[-1].data["names"] == ["Night · light.hall"]
    assert fired[-1].data["persistent"] is False
    # Both back
    states = await lifecycle.async_follow(hass, {"a": "Evening · light.salon", "b": "Night · light.hall"})
    assert states["a"]["times"] == 2
    await hass.async_block_till_done()
    assert fired[-1].data["kind"] == "cleanup_returned"
    assert sorted(fired[-1].data["names"]) == ["Evening · light.salon", "Night · light.hall"]

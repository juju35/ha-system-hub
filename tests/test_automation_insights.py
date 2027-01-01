"""Automations tab: why an automation did not run, a dry run, and the audit of what is written."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.automations.insights import audit_config
from custom_components.system_hub.const import CONF_MODULES, DOMAIN

AUTOMATIONS = [
    {
        "id": "hall_night",
        "alias": "Hall at night",
        "triggers": [{"trigger": "state", "entity_id": "binary_sensor.motion", "to": "on"}],
        "conditions": [{"condition": "state", "entity_id": "sun.sun", "state": "above_horizon"}],
        "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.hall"}}],
    },
    {
        "id": "leaving",
        "alias": "Leaving home",
        "triggers": [{"trigger": "event", "event_type": "leave"}],
        "conditions": [{"condition": "state", "entity_id": "person.alex", "state": "not_home"}],
        "actions": [
            {"action": "light.turn_off", "target": {"entity_id": ["light.hall", "light.kitchen"]}},
            {"delay": 5},
            {"action": "notify.phone", "data": {"message": "{{ 'Home closed' }}"}},
        ],
    },
    {
        "id": "frost",
        "alias": "Frost alert",
        "triggers": [{"trigger": "state", "entity_id": "sensor.outside", "to": 0}],
        "conditions": [{"condition": "template", "value_template": "{{ is_state('sensor.outside', 0) }}"}],
        "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.hall"}}],
    },
]


async def _setup(hass: HomeAssistant) -> None:
    assert await async_setup_component(hass, "light", {})
    hass.states.async_set("sun.sun", "below_horizon")
    hass.states.async_set("person.alex", "not_home")
    hass.states.async_set("light.hall", "on")
    hass.states.async_set("light.kitchen", "off")
    hass.states.async_set("binary_sensor.motion", "off")
    hass.services.async_register("notify", "phone", lambda call: None)
    assert await async_setup_component(hass, "automation", {"automation": AUTOMATIONS})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["automations"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_why(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    for _ in range(2):
        hass.states.async_set("binary_sensor.motion", "on")
        await hass.async_block_till_done()
        hass.states.async_set("binary_sensor.motion", "off")
        await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/automation_why", "entity_id": "automation.hall_at_night"})
    result = (await client.receive_json())["result"]
    assert result["runs"] == 2
    assert result["counts"] == {"failed_conditions": 2}
    assert result["blocked"][0]["condition"]["path"] == "condition/0"
    assert result["enabled"] is True
    await client.send_json_auto_id({"type": "system_hub/automation_why", "entity_id": "light.hall"})
    assert (await client.receive_json())["error"]["code"] == "not_found"


async def test_dry_run(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/automation_dry_run", "entity_id": "automation.leaving_home"})
    result = (await client.receive_json())["result"]
    assert result["passes"] is True
    assert result["conditions"][0]["passed"] is True
    assert result["conditions"][0]["read"] == "not_home"
    first, delay, notify = result["steps"]
    assert first["action"] == "light.turn_off"
    assert (first["entities"], first["changes"], first["unchanged"]) == (2, 1, 1)
    assert delay == {"index": 1, "kind": "delay", "skipped": True}
    assert notify["message"] == "Home closed"
    assert notify["exists"] is True
    # Nothing was run
    assert hass.states.get("light.hall").state == "on"
    await client.send_json_auto_id({"type": "system_hub/automation_dry_run", "entity_id": "automation.hall_at_night"})
    result = (await client.receive_json())["result"]
    assert result["passes"] is False
    assert result["idempotent"] is False


async def test_audit(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/automation_audit"})
    items = (await client.receive_json())["result"]["items"]
    assert [i["name"] for i in items] == ["Frost alert"]
    assert {f["code"] for f in items[0]["findings"]} == {"is_state_number", "numeric_state"}
    assert items[0]["edit"] == "/config/automation/edit/frost"


def test_audit_config() -> None:
    raw = {
        "conditions": [{"condition": "template", "value_template": "{{ states('sensor.office') < 19 }}"}],
        "actions": [{"if": [{"condition": "state", "entity_id": "sensor.sun_elevation", "state": 30}], "then": []}],
    }
    assert audit_config(raw) == [
        {"code": "text_vs_number", "snippet": "states('sensor.office') < 19"},
        {"code": "numeric_state", "snippet": "state: 30"},
    ] or sorted(f["code"] for f in audit_config(raw)) == ["numeric_state", "text_vs_number"]
    # Filtered to a number: fine
    assert audit_config({"x": "{{ states('sensor.office') | float(0) < 19 }}"}) == []


async def test_why_timeline(recorder_mock, hass: HomeAssistant, freezer) -> None:
    """4.22.0: runs, turned off and on, trigger changes that started nothing (and why), targets reaching nothing."""
    from datetime import timedelta  # noqa: PLC0415

    from pytest_homeassistant_custom_component.components.recorder.common import (  # noqa: PLC0415
        async_wait_recording_done,
    )

    from custom_components.system_hub.automations.insights import async_why  # noqa: PLC0415

    await _setup(hass)
    hass.states.async_set("sun.sun", "above_horizon")
    await async_wait_recording_done(hass)
    freezer.tick(timedelta(minutes=1))
    hass.states.async_set("binary_sensor.motion", "on")  # runs
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=1))
    hass.states.async_set("binary_sensor.motion", "off")
    await hass.services.async_call("automation", "turn_off", {"entity_id": "automation.hall_at_night"}, blocking=True)
    await async_wait_recording_done(hass)
    freezer.tick(timedelta(minutes=1))
    hass.states.async_set("binary_sensor.motion", "on")  # off: started nothing
    await async_wait_recording_done(hass)
    freezer.tick(timedelta(minutes=1))
    await hass.services.async_call("automation", "turn_on", {"entity_id": "automation.hall_at_night"}, blocking=True)
    await async_wait_recording_done(hass)
    hass.states.async_remove("light.hall")

    result = await async_why(hass, "automation.hall_at_night")
    kinds = [r["kind"] for r in result["timeline"]]
    assert kinds.count("run") == 1
    assert "turned_off" in kinds and "turned_on" in kinds
    [missed] = [r for r in result["timeline"] if r["kind"] == "missed"]
    assert (missed["entity_id"], missed["to"], missed["reason"]) == ("binary_sensor.motion", "on", "off")
    assert result["missed"] == 1
    assert result["invalid_targets"] == [{"index": 0, "action": "light.turn_on", "reason": "no_entity"}]


async def test_nested_preview(hass):
    from unittest.mock import patch

    from custom_components.system_hub.automations.insights import async_dry_run

    hass.states.async_set("light.hall", "off")
    branch = {
        "if": [{"condition": "state", "entity_id": "light.hall", "state": "on"}],
        "then": [{"action": "light.turn_off", "target": {"entity_id": "light.hall"}}],
        "else": [{"action": "light.turn_on"}],
    }
    raw = {
        "actions": [
            {
                "choose": [{"conditions": [{"condition": "trigger", "id": "motion"}], "sequence": [branch]}],
                "default": [{"stop": "done"}],
            }
        ]
    }
    with patch("custom_components.system_hub.automations.insights._raw", return_value=raw):
        result = await async_dry_run(hass, "automation.test", "motion", {"light.hall": "on"})
        assert [s.get("branch") for s in result["steps"]] == ["choose #1", "then", None]
        assert result["steps"][-1]["changes"] == 1
        assert hass.states.get("light.hall").state == "off"
        result = await async_dry_run(hass, "automation.test", "other")
        assert result["steps"][0]["branch"] == "default"


def test_opposing_commands():
    from datetime import UTC, datetime, timedelta

    from custom_components.system_hub.automations.conflicts import Conflicts

    log = Conflicts()
    now = datetime.now(UTC)
    log.start("a", "automation.hall")
    log.start("b", "automation.home")
    log.command("a", "turn_on", ["light.a", "light.b"], now)
    log.command("a", "turn_off", "light.b", now)
    log.command("b", "turn_off", "light.a", now + timedelta(seconds=5))
    log.command("b", "turn_on", "light.b", now + timedelta(seconds=6))
    assert [row["target"] for row in log.items] == ["light.a"]


async def test_conflict_audit(hass, hass_ws_client):
    from homeassistant.core import Context

    await _setup(hass)
    for name, action in (("hall_at_night", "turn_on"), ("leaving_home", "turn_off")):
        context = Context()
        hass.bus.async_fire("automation_triggered", {"entity_id": f"automation.{name}"}, context=context)
        await hass.services.async_call("light", action, {"entity_id": "light.hall"}, blocking=True, context=context)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/automation_audit"})
    conflicts = (await client.receive_json())["result"]["conflicts"]
    assert [(c["target"], c["before"], c["after"]) for c in conflicts] == [("light.hall", "turn_on", "turn_off")]
    assert set(conflicts[0]["automations"]) == {"automation.hall_at_night", "automation.leaving_home"}
    key = conflicts[0]["key"]

    async def act(action, key=key):
        await client.send_json_auto_id({"type": "system_hub/conflict", "key": key, "action": action})
        return await client.receive_json()

    entry = hass.config_entries.async_entries("system_hub")[0]
    # Normal: told apart, kept in the options, no reload
    result = (await act("normal"))["result"]
    assert (result["conflicts"], [c["key"] for c in result["normal"]]) == ([], [key])
    assert entry.options["automations"]["normal_conflicts"] == [key]
    # Watched again: what was seen meanwhile is back
    result = (await act("watch"))["result"]
    assert ([c["key"] for c in result["conflicts"]], result["normal"]) == ([key], [])
    # Dealt with: gone until it happens again
    assert (await act("done"))["result"]["conflicts"] == []
    assert entry.options["automations"]["normal_conflicts"] == []
    for bad in ("light.hall", "light.hall|automation.a|script.b", "light.hall|automation.a|<b>"):
        assert (await act("normal", bad))["error"]["code"] == "invalid_format"


async def test_unknown_condition_shows_the_steps(hass):
    """A condition that cannot be told with pretended states does not pass for one that stops the run."""
    from unittest.mock import patch

    from custom_components.system_hub.automations.insights import async_dry_run

    hass.states.async_set("light.hall", "on")
    raw = {
        "conditions": [{"condition": "numeric_state", "entity_id": "sensor.lux", "below": 10}],
        "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.hall"}}],
    }
    with patch("custom_components.system_hub.automations.insights._raw", return_value=raw):
        result = await async_dry_run(hass, "automation.test", None, {"person.alex": "home"})
    assert result["conditions"][0]["passed"] is None
    assert result["passes"] is True
    assert result["steps"][0]["changes"] == 0
    assert result["idempotent"] is False


def test_opposing_commands_are_grouped():
    """One line per entity and pair, whichever came first: two automations in a fight hide no other."""
    from datetime import UTC, datetime, timedelta

    from custom_components.system_hub.automations.conflicts import MAX_ITEMS, Conflicts

    log = Conflicts()
    now = datetime.now(UTC)
    log.start("a", "automation.hall")
    log.start("b", "automation.home")
    log.command("a", "lock", "lock.door", now)
    log.command("b", "unlock", "lock.door", now)
    for n in range(40):
        on = n % 2 == 0
        log.command("a" if on else "b", "turn_on" if on else "turn_off", "light.a", now + timedelta(seconds=n))
    assert [(row["target"], row["count"]) for row in log.items] == [("light.a", 39), ("lock.door", 1)]
    assert log.items[0]["at"] == (now + timedelta(seconds=39)).isoformat()
    for n in range(MAX_ITEMS + 5):
        log.command("a", "turn_on", f"light.l{n}", now)
        log.command("b", "turn_off", f"light.l{n}", now)
    assert len(log.items) == MAX_ITEMS
    assert log.items[0]["target"] == f"light.l{MAX_ITEMS + 4}"


def test_command_from_elsewhere_between_two_is_no_conflict():
    from datetime import UTC, datetime

    from custom_components.system_hub.automations.conflicts import Conflicts

    now = datetime.now(UTC)
    for service in ("turn_off", "toggle"):
        log = Conflicts()
        log.start("a", "automation.hall")
        log.start("b", "automation.home")
        log.command("a", "turn_on", "light.a", now)
        log.command("person", service, "light.a", now)
        log.command("b", "turn_off", "light.a", now)
        assert log.items == []


async def _simulate(hass, raw, *args):
    from unittest.mock import patch

    from custom_components.system_hub.automations.insights import async_dry_run

    with patch("custom_components.system_hub.automations.insights._raw", return_value=raw):
        return await async_dry_run(hass, "automation.test", *args)


async def test_condition_turned_off_is_ignored(hass):
    hass.states.async_set("light.hall", "off")
    off = {"condition": "state", "entity_id": "light.hall", "state": "on", "enabled": False}
    templated = {**off, "enabled": "{{ false }}"}
    act = {"action": "light.turn_on", "target": {"entity_id": "light.hall"}}
    for condition in (off, templated):
        result = await _simulate(
            hass, {"conditions": [condition], "actions": [condition, {"if": [condition], "then": [act], "else": []}]}
        )
        assert result["conditions"] == []
        assert result["passes"] is True
        assert [s.get("branch", s["kind"]) for s in result["steps"]] == ["then", "action"]


async def test_false_condition_among_the_actions_ends_its_sequence(hass):
    hass.states.async_set("light.hall", "off")
    check = {"condition": "state", "entity_id": "light.hall", "state": "on"}
    act = {"action": "light.turn_on", "target": {"entity_id": "light.hall"}}
    result = await _simulate(hass, {"actions": [check, act]})
    assert [(s["kind"], s.get("passed")) for s in result["steps"]] == [("condition", False)]
    result = await _simulate(hass, {"actions": ["{{ false }}", act]})
    assert [s["kind"] for s in result["steps"]] == ["condition"]
    # Pretended on: it goes on
    result = await _simulate(hass, {"actions": [check, act]}, None, {"light.hall": "on"})
    assert [s["kind"] for s in result["steps"]] == ["condition", "action"]
    # In a branch, only the branch ends there
    result = await _simulate(hass, {"actions": [{"if": ["{{ true }}"], "then": [check, act]}, act]})
    assert [s["kind"] for s in result["steps"]] == ["branch", "condition", "action"]
    # Not told: the steps are shown, nothing promised
    result = await _simulate(
        hass,
        {"actions": [{"condition": "numeric_state", "entity_id": "sensor.lux", "below": 1}, act]},
        None,
        {"a.b": "c"},
    )
    assert result["steps"][0]["skipped"] is True
    assert result["steps"][1]["kind"] == "action"
    assert result["idempotent"] is False

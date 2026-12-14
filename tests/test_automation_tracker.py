"""Automations module: failed automations read from their traces, unavailable linked entities, settings taken over."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events, async_fire_time_changed

from custom_components.system_hub.automations import conditions, runs
from custom_components.system_hub.automations import references as refs
from custom_components.system_hub.automations.takeover import mapped
from custom_components.system_hub.const import CONF_MODULES, DOMAIN

FAILED = "sensor.system_hub_automations_failed_automations"
LINKED = "sensor.system_hub_automations_unavailable_linked_entities"


# ----- how a run ended -----


def _trace(execution: str, steps: dict | None = None, last: str | None = None, error: str | None = None) -> dict:
    return {"script_execution": execution, "trace": steps or {}, "last_step": last, "error": error}


@pytest.mark.parametrize(
    ("trace", "expected"),
    [
        (_trace("error", last="action/0", error="boom"), ("action/0", "boom")),
        (_trace("disallowed_recursion_detected", last="action/1"), ("action/1", "Aborted at step: action/1")),
        # A condition action not met: its step has no error
        (_trace("aborted", {"action/0": [{"error": None}]}, "action/0"), None),
        # A stop with error: true keeps its error on the step
        (_trace("aborted", {"action/0": [{"error": "stopped"}]}, "action/0"), ("action/0", "stopped")),
        (_trace("finished", {"action/0": [{}], "action/1": [{}]}, "action/1"), None),
        # continue_on_error swallowed an error on the way
        (
            _trace("finished", {"action/0": [{"error": "no answer"}], "action/1": [{}]}, "action/1"),
            ("action/0", "no answer"),
        ),
        (_trace("cancelled"), None),
        (_trace("failed_single"), None),
        (_trace("failed_max_runs"), None),
        (_trace("failed_conditions"), None),
        (_trace("something_new"), None),
    ],
)
def test_failure(trace: dict, expected: tuple | None) -> None:
    assert runs.failure(trace) == expected


def test_trigger_of() -> None:
    assert runs.trigger_of({"trace": {"trigger/1": [{"changed_variables": {"trigger": {"id": "1"}}}]}}) == "1"
    assert runs.trigger_of({"trace": {"trigger/0": [{"changed_variables": {"trigger": {"id": "motion"}}}]}}) == "motion"
    assert runs.trigger_of({"trace": {"trigger": [{}]}}) == runs.MANUAL
    assert runs.trigger_of({}) == runs.MANUAL


def test_latest_run() -> None:
    class Trace:
        def __init__(self, name: str, not_triggered: bool = False) -> None:
            self.name, self.not_triggered = name, not_triggered

    class Buckets:
        def all_traces(self):
            return [Trace("a"), Trace("b"), Trace("c", True)]

    assert runs.latest_run(None) is None
    assert runs.latest_run({"1": Trace("x"), "2": Trace("y")}).name == "y"
    assert runs.latest_run(Buckets()).name == "b"


def test_targets_in_repeat() -> None:
    """A device or an area targeted inside a repeat is found too."""
    sequence = [
        {"repeat": {"count": 2, "sequence": [{"action": "light.turn_on", "target": {"area_id": "hall"}}]}},
        {"if": [], "then": [{"action": "switch.turn_off", "target": {"device_id": "plug"}}]},
    ]
    areas, devices = refs.targets(sequence)
    assert areas == [("light", "hall")]
    assert devices == [("switch", "plug")]


def test_run_of() -> None:
    """The run classified is the one the event told of, not the latest (two runs kept at once)."""

    class Context:
        def __init__(self, id_: str) -> None:
            self.id = id_

    class Trace:
        def __init__(self, name: str) -> None:
            self.name, self.context = name, Context(f"ctx-{name}")

    stored = {"1": Trace("first"), "2": Trace("second")}
    assert runs.run_of(stored, "ctx-first").name == "first"
    assert runs.run_of(stored, "ctx-none") is None
    assert runs.run_of(stored, None) is None
    assert runs.run_of(None, "ctx-first") is None


# ----- conditional labels -----


def test_conditions() -> None:
    rules = conditions.rules_of(
        {"away": {"entity_id": "binary_sensor.home", "states": "on, home"}, "bad": {"states": []}}
    )
    assert rules == {"away": {"entity_id": "binary_sensor.home", "states": ["on", "home"]}}
    assert conditions.entities(rules) == ["binary_sensor.home"]
    assert conditions.met("off", ["on"]) is False
    # Not known, or no states: met (the monitoring is never turned off for good)
    assert conditions.met("unavailable", ["on"]) and conditions.met(None, ["on"]) and conditions.met("off", [])
    assert conditions.changes(rules, "binary_sensor.home", "on", "off") == (set(), {"away"})
    assert conditions.changes(rules, "binary_sensor.home", "off", "on") == ({"away"}, set())
    # Between two allowed states: no change
    assert conditions.changes(rules, "binary_sensor.home", "on", "home") == (set(), set())
    now = dt_util.utcnow()
    assert conditions.holding({"away"}, rules, {"binary_sensor.home": "off"}, now) == {"away"}
    assert conditions.holding({"away"}, rules, {"binary_sensor.home": "on"}, now) == set()
    since = {"away": now - timedelta(minutes=2)}
    assert conditions.holding({"away"}, rules, {"binary_sensor.home": "on"}, now, 5, since) == {"away"}
    assert conditions.holding({"away"}, rules, {"binary_sensor.home": "on"}, now, 1, since) == set()


def test_settings_taken_over() -> None:
    assert mapped(
        {
            "unavailable_threshold_minutes": 30,
            "ignored_entities": ["light.porch"],
            "notify_failed_automations": True,
            "notify_linked_entities_unavailable": False,
            "excluded_automations": {
                "automation.a": ["failed_automations"],
                "automation.b": ["failed_automations", "linked_entities_unavailable"],
            },
            "failure_streak_threshold": 2,
            "unknown": 1,
        }
    ) == {
        "unavailable_threshold_minutes": 30,
        "failure_streak_threshold": 2,
        "repairs_failed": True,
        "repairs_linked": False,
        "exclude_entities": ["light.porch"],
        "excluded_from_failures": ["automation.a", "automation.b"],
        "excluded_from_linked": ["automation.b"],
    }


# ----- with Home Assistant -----


@pytest.fixture(autouse=True)
def _fast_poll():
    with patch("custom_components.system_hub.automations.tracker.POLL_SECONDS", 0):
        yield


async def _setup(hass: HomeAssistant, settings: dict | None = None, automations: list | None = None) -> MockConfigEntry:
    assert await async_setup_component(hass, "frontend", {})

    async def fail(call: ServiceCall) -> None:
        raise HomeAssistantError(call.data.get("message", "device did not respond"))

    hass.services.async_register("test", "fail", fail)
    hass.services.async_register("test", "ok", lambda _call: None)
    assert await async_setup_component(hass, "automation", {"automation": automations or []})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="System Hub",
        options={CONF_MODULES: ["automations"], "automations": settings or {}},
        minor_version=3,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _automation(ident: str, action: list, event: str = "go") -> dict:
    return {"id": ident, "alias": ident, "triggers": [{"trigger": "event", "event_type": event}], "actions": action}


async def _fire(hass: HomeAssistant, event: str = "go", data: dict | None = None) -> None:
    hass.bus.async_fire(event, data or {})
    await hass.async_block_till_done()
    await hass.async_block_till_done()


async def test_failed_then_fine(hass: HomeAssistant) -> None:
    flip = {"fail": True}

    async def maybe(_call: ServiceCall) -> None:
        if flip["fail"]:
            raise HomeAssistantError("timeout")

    events = async_capture_events(hass, f"{DOMAIN}_automation_failed")
    back = async_capture_events(hass, f"{DOMAIN}_automation_recovered")
    await _setup(hass, automations=[_automation("flaky", [{"action": "test.maybe"}])])
    hass.services.async_register("test", "maybe", maybe)
    await _fire(hass)
    state = hass.states.get(FAILED)
    assert state.state == "1"
    [item] = state.attributes["automations"]
    assert item["entity_id"] == "automation.flaky"
    assert item["error_message"] == "timeout"
    assert item["error_step"] == "action/0"
    assert item["consecutive_failures"] == 1
    assert [e.data["entity_id"] for e in events] == ["automation.flaky"]
    flip["fail"] = False
    await _fire(hass)
    assert hass.states.get(FAILED).state == "0"
    assert [e.data["entity_id"] for e in back] == ["automation.flaky"]


async def test_streak_and_ignored_errors(hass: HomeAssistant) -> None:
    await _setup(
        hass,
        {"failure_streak_threshold": 2, "ignored_error_texts": ["SONOS"]},
        [
            _automation("lamp", [{"action": "test.fail"}]),
            _automation("speaker", [{"action": "test.fail", "data": {"message": "SONOS connection lost"}}], "speak"),
        ],
    )
    await _fire(hass)
    # One failure: not two in a row yet
    assert hass.states.get(FAILED).state == "0"
    await _fire(hass)
    assert hass.states.get(FAILED).attributes["automations"][0]["consecutive_failures"] == 2
    for _ in range(3):
        await _fire(hass, "speak")
    assert [a["entity_id"] for a in hass.states.get(FAILED).attributes["automations"]] == ["automation.lamp"]


async def test_stop_and_condition_actions(hass: HomeAssistant) -> None:
    await _setup(
        hass,
        automations=[
            _automation("stop", [{"stop": "nope", "error": True}], "a"),
            _automation("cond", [{"condition": "template", "value_template": "{{ false }}"}], "b"),
        ],
    )
    for event in ("a", "b"):
        await _fire(hass, event)
    # The condition action not met is no failure; the stop with error: true is
    assert [a["entity_id"] for a in hass.states.get(FAILED).attributes["automations"]] == ["automation.stop"]


async def test_excluded_automation_and_label(hass: HomeAssistant) -> None:
    await _setup(
        hass,
        {"excluded_from_failures": ["automation.one"], "excluded_labels": ["quiet"]},
        [_automation("one", [{"action": "test.fail"}], "a"), _automation("two", [{"action": "test.fail"}], "b")],
    )
    er.async_get(hass).async_update_entity("automation.two", labels={"quiet"})
    await _fire(hass, "a")
    await _fire(hass, "b")
    assert hass.states.get(FAILED).state == "0"


async def test_clear_action_and_repairs(hass: HomeAssistant) -> None:
    await _setup(hass, {"repairs_failed": True}, [_automation("lamp", [{"action": "test.fail"}])])
    await _fire(hass)
    issues = ir.async_get(hass)
    assert [i for d, i in issues.issues if d == DOMAIN and i.startswith("automation_failed:")] == [
        "automation_failed:automation.lamp"
    ]
    await hass.services.async_call(DOMAIN, "automations_clear", {"entity_id": "automation.lamp"}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(FAILED).state == "0"
    assert not [i for d, i in issues.issues if d == DOMAIN and i.startswith("automation_failed:")]


async def test_counted_per_automation(hass: HomeAssistant) -> None:
    """Failing on two triggers: followed per trigger, but one automation counted, listed, raised and told."""
    events = async_capture_events(hass, f"{DOMAIN}_automation_failed")
    automation = _automation("lamp", [{"action": "test.fail"}])
    automation["triggers"] = [
        {"trigger": "event", "event_type": "a", "id": "a"},
        {"trigger": "event", "event_type": "b", "id": "b"},
    ]
    await _setup(hass, {"repairs_failed": True}, [automation])
    await _fire(hass, "a")
    await _fire(hass, "b")
    state = hass.states.get(FAILED)
    assert state.state == "1"
    assert [a["entity_id"] for a in state.attributes["automations"]] == ["automation.lamp"]
    issues = [i for d, i in ir.async_get(hass).issues if d == DOMAIN and i.startswith("automation_failed:")]
    assert issues == ["automation_failed:automation.lamp"]
    assert len(events) == 1


async def test_area_target_leaves_entities_moved_elsewhere(hass: HomeAssistant) -> None:
    from homeassistant.helpers import area_registry as ar
    from homeassistant.helpers import device_registry as dr

    owner = MockConfigEntry(domain="test")
    owner.add_to_hass(hass)
    hall = ar.async_get(hass).async_create("Hall").id
    kitchen = ar.async_get(hass).async_create("Kitchen").id
    device = dr.async_get(hass).async_get_or_create(config_entry_id=owner.entry_id, identifiers={("test", "lamp")})
    dr.async_get(hass).async_update_device(device.id, area_id=hall)
    entities = er.async_get(hass)
    stays = entities.async_get_or_create("light", "test", "stays", device_id=device.id, config_entry=owner)
    moved = entities.async_get_or_create("light", "test", "moved", device_id=device.id, config_entry=owner)
    entities.async_update_entity(moved.entity_id, name="Moved lamp", area_id=kitchen)
    await _setup(hass, {}, [_automation("hall", [{"action": "light.turn_on", "target": {"area_id": hall}}])])
    assert refs.used_by(hass, "automation.hall") == {stays.entity_id}


async def test_linked_entity_unavailable(hass: HomeAssistant) -> None:
    hass.states.async_set("light.hall", "on")
    away = async_capture_events(hass, f"{DOMAIN}_linked_unavailable")
    await _setup(
        hass,
        {"unavailable_threshold_minutes": 5, "repairs_linked": True},
        [_automation("hall", [{"action": "light.turn_on", "target": {"entity_id": "light.hall"}}])],
    )
    hass.states.async_set("light.hall", "unavailable")
    await hass.async_block_till_done()
    # Not long enough yet
    assert hass.states.get(LINKED).state == "0"
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=6))
    await hass.async_block_till_done()
    state = hass.states.get(LINKED)
    assert state.state == "1"
    [item] = state.attributes["entities"]
    assert item["entity_id"] == "light.hall"
    assert item["referenced_by"] == ["automation.hall"]
    assert [e.data["entity_id"] for e in away] == ["light.hall"]
    assert (DOMAIN, "linked_unavailable:light.hall") in ir.async_get(hass).issues
    hass.states.async_set("light.hall", "on")
    await hass.async_block_till_done()
    assert hass.states.get(LINKED).state == "0"
    assert (DOMAIN, "linked_unavailable:light.hall") not in ir.async_get(hass).issues


async def test_linked_entity_already_unavailable_and_ignored(hass: HomeAssistant) -> None:
    hass.states.async_set("light.hall", "unavailable")
    hass.states.async_set("light.porch", "unavailable")
    hass.states.async_set("switch.pump", "unknown")
    # Unavailable for an hour already: listed at once, not after the minutes counted again
    hass.states.async_set("light.hall", "on")
    hass.states.async_set("light.hall", "unavailable", timestamp=(dt_util.utcnow() - timedelta(hours=1)).timestamp())
    await _setup(
        hass,
        {"exclude_entities": ["light.porch"]},
        [
            _automation(
                "hall",
                [{"action": "light.turn_on", "target": {"entity_id": ["light.hall", "light.porch", "switch.pump"]}}],
            )
        ],
    )
    # Unknown doesn't count; an ignored entity is not watched
    assert [e["entity_id"] for e in hass.states.get(LINKED).attributes["entities"]] == ["light.hall"]


async def test_rebuild_action(hass: HomeAssistant) -> None:
    entry = await _setup(hass, automations=[_automation("hall", [{"action": "test.ok"}])])
    hass.states.async_set("light.new", "unavailable")
    tracker = entry.runtime_data.automations
    tracker.settings = type(tracker.settings)(lambda: {"unavailable_threshold_minutes": 1})
    with patch("custom_components.system_hub.automations.references.used_by", return_value={"light.new"}):
        await hass.services.async_call(DOMAIN, "automations_rebuild", {}, blocking=True)
        await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=2))
    await hass.async_block_till_done()
    assert [e["entity_id"] for e in hass.states.get(LINKED).attributes["entities"]] == ["light.new"]


async def test_conditional_label(hass: HomeAssistant) -> None:
    hass.states.async_set("binary_sensor.home", "off")
    await _setup(
        hass,
        {
            "conditional_labels": {"home": {"entity_id": "binary_sensor.home", "states": ["on"]}},
            "condition_grace_minutes": 5,
        },
        [_automation("speaker", [{"action": "test.fail"}])],
    )
    er.async_get(hass).async_update_entity("automation.speaker", labels={"home"})
    # Nobody home: not checked
    await _fire(hass)
    assert hass.states.get(FAILED).state == "0"
    hass.states.async_set("binary_sensor.home", "on")
    await hass.async_block_till_done()
    # Just back: the grace
    await _fire(hass)
    assert hass.states.get(FAILED).state == "0"
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=6))
    await hass.async_block_till_done()
    with patch("homeassistant.util.dt.utcnow", return_value=dt_util.utcnow() + timedelta(minutes=6)):
        await _fire(hass)
    assert hass.states.get(FAILED).state == "1"
    # Everyone leaves: the failure is dropped
    hass.states.async_set("binary_sensor.home", "off")
    await hass.async_block_till_done()
    assert hass.states.get(FAILED).state == "0"


async def test_former_settings_taken_over(hass: HomeAssistant) -> None:
    former = MockConfigEntry(
        domain="automation_monitor",
        title="Former",
        options={
            "unavailable_threshold_minutes": 30,
            "ignored_entities": ["light.porch"],
            "notify_failed_automations": True,
        },
    )
    former.add_to_hass(hass)
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="System Hub",
        options={CONF_MODULES: ["automations"], "automations": {"exclude_entities": ["sensor.a"], "inactive_days": 90}},
        minor_version=2,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.minor_version == 3
    assert entry.options["automations"] == {
        "exclude_entities": ["sensor.a", "light.porch"],
        "inactive_days": 90,
        "unavailable_threshold_minutes": 30,
        "repairs_failed": True,
    }
    # Nothing asks to remove it
    assert not [i for d, i in ir.async_get(hass).issues if d == DOMAIN]


def test_logbook_lines() -> None:
    from custom_components.system_hub import logbook

    found = {}
    logbook.async_describe_events(None, lambda domain, event, describe: found.__setitem__(event, describe))
    assert set(found) == {
        f"{DOMAIN}_automation_failed",
        f"{DOMAIN}_automation_recovered",
        f"{DOMAIN}_linked_unavailable",
        f"{DOMAIN}_linked_available",
    }

    event = SimpleNamespace(data={"entity_id": "automation.a", "name": "A", "error_message": "boom"})
    assert found[f"{DOMAIN}_automation_failed"](event) == {
        "name": "A",
        "message": "failed: boom",
        "entity_id": "automation.a",
    }

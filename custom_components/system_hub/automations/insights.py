"""Automations tab: why an automation did not run, what it would do right now, and what its code gets wrong.

- **Why**: the runs Home Assistant traced over a period, counted by how they ended (done, stopped by a condition,
  skipped because one was running in mode single, failed), with the condition that stopped them and what it read.
  No run at all: the automation was off, or its triggers never fired (the traces kept hold the last runs only).
  A timeline (4.22.0) puts together, newest first, the runs (with the error of a failed or stopped one), when the
  automation was turned off or on, and the changes of its state triggers' entities (from the recorder) that should
  have started it but did not — said why when it can be told: it was off, or a run was going on in mode single.
  The targets of its actions that reach nothing are listed too.
- **Dry run**: its conditions tested now, then each step of its actions walked without running any: the action, the
  entities it reaches, whether a turn on / off would change them, a notification's text rendered. Steps that wait,
  branch or call scripts are named, not walked. Nothing is ever called.
- **Audit**: written mistakes that make an automation or a script silently do nothing — a state read as text
  compared with a number, `is_state()` with a number (a state is always text), a state trigger or condition given a
  number where `above` / `below` is meant.

Read on demand from Home Assistant's memory and traces; a template is never guessed at beyond rendering it.
"""

from __future__ import annotations

import logging
import re
from datetime import timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from ..orphans.broken import _walk

_LOGGER = logging.getLogger(__name__)

# A state read as text, compared with a number: '{{ states("sensor.x") < 19 }}'
TEXT_VS_NUMBER: Final = re.compile(r"states\(\s*['\"][\w.]+['\"]\s*\)\s*(<=|>=|<|>)\s*-?\d")
# is_state with a number: never true, a state is text
IS_STATE_NUMBER: Final = re.compile(r"is_state\(\s*['\"][\w.]+['\"]\s*,\s*-?\d[\d.]*\s*\)")
# The services whose effect on an entity can be told from its state
TURN: Final = {"turn_on": "on", "turn_off": "off"}
SKIPPED_STEPS: Final = ("choose", "if", "repeat", "parallel", "sequence", "wait_template", "wait_for_trigger", "delay")


def _raw(hass: HomeAssistant, domain: str, entity_id: str) -> Any:
    component = hass.data.get(domain)
    entity = component.get_entity(entity_id) if component is not None and hasattr(component, "get_entity") else None
    return getattr(entity, "raw_config", None)


def _list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


# ── Why ──


def _failed_condition(extended: dict[str, Any]) -> dict[str, Any] | None:
    """The first condition of a run that read false, with what it read."""
    for path, items in (extended.get("trace") or {}).items():
        if not path.startswith("condition"):
            continue
        for item in items:
            result = item.get("result") or {}
            if result.get("result") is False:
                details = {k: v for k, v in result.items() if k in ("entity_id", "state", "wanted_state", "message")}
                return {"path": path, **details}
    return None


async def async_why(hass: HomeAssistant, entity_id: str, hours: int = 24) -> dict[str, Any]:
    """How the runs of an automation ended over the last `hours`, and what stopped them."""
    from homeassistant.components.trace.util import async_get_trace, async_list_traces  # noqa: PLC0415

    state = hass.states.get(entity_id)
    if state is None or state.domain != "automation":
        raise ValueError(f"Not an automation: {entity_id}")
    item_id = state.attributes.get("id")
    since = dt_util.utcnow() - timedelta(hours=hours)
    traces = []
    if item_id and "trace" in hass.config.components:
        key = f"automation.{item_id}"
        for trace in await async_list_traces(hass, "automation", key):
            start = dt_util.parse_datetime(str((trace.get("timestamp") or {}).get("start") or ""))
            if start is not None and start >= since:
                traces.append((start, trace))
    counts: dict[str, int] = {}
    blocked: list[dict[str, Any]] = []
    for start, trace in sorted(traces, key=lambda t: t[0], reverse=True):
        ending = str(trace.get("script_execution") or trace.get("state") or "unknown")
        counts[ending] = counts.get(ending, 0) + 1
        if ending == "failed_conditions" and len(blocked) < 5:
            extended = await async_get_trace(hass, f"automation.{item_id}", trace["run_id"])
            blocked.append(
                {
                    "at": start.isoformat(),
                    "trigger": trace.get("trigger"),
                    "condition": _failed_condition(extended),
                    "run_id": trace["run_id"],
                }
            )
    triggered = [
        {"at": start.isoformat(), "trigger": t.get("trigger")}
        for start, t in sorted(traces, key=lambda x: x[0], reverse=True)[:5]
    ]
    raw = _raw(hass, "automation", entity_id) or {}
    timeline, missed = await _timeline(hass, entity_id, raw, traces, since)
    return {
        "entity_id": entity_id,
        "name": state.name,
        "item_id": item_id,
        "enabled": state.state == "on",
        "hours": hours,
        "runs": len(traces),
        "counts": counts,
        "blocked": blocked,
        "triggered": triggered,
        "mode": (_raw(hass, "automation", entity_id) or {}).get("mode", "single"),
        "traced": "trace" in hass.config.components,
        "timeline": timeline,
        "missed": missed,
        "invalid_targets": _invalid_targets(hass, raw),
    }


def _state_triggers(raw: Any) -> list[dict[str, Any]]:
    """The state triggers whose firing can be told from history: literal entities, a literal `to` and/or `from`,
    no `for`, no attribute, no template."""
    found = []
    for trigger in _list(raw.get("triggers", raw.get("trigger")) if isinstance(raw, dict) else None):
        if not isinstance(trigger, dict) or trigger.get("trigger", trigger.get("platform")) != "state":
            continue
        if any(k in trigger for k in ("for", "attribute", "not_to", "not_from")):
            continue
        entities = [e for e in _list(trigger.get("entity_id")) if isinstance(e, str) and "{{" not in e]
        to, frm = trigger.get("to"), trigger.get("from")
        if not entities or (to is None and frm is None):
            continue
        if any(isinstance(v, (list, dict)) or (isinstance(v, str) and "{{" in v) for v in (to, frm)):
            continue
        found.append(
            {"entities": entities, "to": None if to is None else str(to), "from": None if frm is None else str(frm)}
        )
    return found


async def _history(hass: HomeAssistant, since: Any, entity_ids: list[str]) -> dict[str, list[Any]]:
    if not entity_ids or "recorder" not in hass.config.components:
        return {}
    from functools import partial  # noqa: PLC0415

    from homeassistant.components.recorder import get_instance, history  # noqa: PLC0415

    try:
        return await get_instance(hass).async_add_executor_job(
            partial(
                history.get_significant_states,
                hass,
                since,
                entity_ids=entity_ids,
                significant_changes_only=False,
                no_attributes=True,
            )
        )
    except Exception:  # noqa: BLE001 - no history: the timeline has the runs only
        _LOGGER.debug("Could not read the history of %s", entity_ids, exc_info=True)
        return {}


async def _timeline(
    hass: HomeAssistant, entity_id: str, raw: Any, traces: list[tuple[Any, dict[str, Any]]], since: Any
) -> tuple[list[dict[str, Any]], int]:
    """The runs, the automation turned off or on, and the trigger changes that started nothing, newest first."""
    rows: list[dict[str, Any]] = []
    spans: list[tuple[Any, Any]] = []
    for start, trace in traces:
        ending = str(trace.get("script_execution") or trace.get("state") or "unknown")
        finish = dt_util.parse_datetime(str((trace.get("timestamp") or {}).get("finish") or "")) or start
        spans.append((start, finish))
        row = {"at": start.isoformat(), "kind": "run", "ending": ending, "trigger": trace.get("trigger")}
        if trace.get("error"):
            row["error"] = str(trace["error"])[:200]
        rows.append(row)
    triggers = _state_triggers(raw)
    watched = sorted({e for t in triggers for e in t["entities"]})
    states = await _history(hass, since, [entity_id, *watched])
    previous = None
    for state in states.get(entity_id, []):
        if previous is not None and state.state != previous.state and state.state in ("on", "off"):
            rows.append({"at": state.last_changed.isoformat(), "kind": "turned_" + state.state})
        previous = state

    def was_off(at: Any) -> bool:
        current = None
        for state in states.get(entity_id, []):
            if state.last_changed <= at:
                current = state.state
        return current == "off"

    starts = sorted(start for start, _finish in spans)
    mode = (raw or {}).get("mode", "single") if isinstance(raw, dict) else "single"
    missed = 0
    for trigger in triggers:
        for watched_id in trigger["entities"]:
            before = None
            for state in states.get(watched_id, []):
                old, before = before, state
                if old is None or old.state == state.state or state.last_changed < since:
                    continue
                if trigger["to"] is not None and state.state != trigger["to"]:
                    continue
                if trigger["from"] is not None and old.state != trigger["from"]:
                    continue
                at = state.last_changed
                if any(abs((start - at).total_seconds()) <= 10 for start in starts):
                    continue
                if was_off(at):
                    reason = "off"
                elif mode == "single" and any(start <= at <= finish for start, finish in spans):
                    reason = "running"
                else:
                    reason = "unexplained"
                missed += 1
                rows.append(
                    {
                        "at": at.isoformat(),
                        "kind": "missed",
                        "entity_id": watched_id,
                        "from": old.state,
                        "to": state.state,
                        "reason": reason,
                    }
                )
    rows.sort(key=lambda r: r["at"], reverse=True)
    return rows[:60], missed


def _invalid_targets(hass: HomeAssistant, raw: Any) -> list[dict[str, Any]]:
    """The actions written out whose target reaches nothing, or that no integration offers (top-level steps)."""
    found = []
    if not isinstance(raw, dict):
        return found
    for index, step in enumerate(_list(raw.get("actions", raw.get("action")))):
        if not isinstance(step, dict):
            continue
        action = step.get("action", step.get("service"))
        if not isinstance(action, str) or "." not in action or "{{" in action:
            continue
        domain, service = action.split(".", 1)
        if not hass.services.has_service(domain, service):
            found.append({"index": index, "action": action, "reason": "no_action"})
            continue
        has_target = bool(step.get("target")) or "entity_id" in step or "entity_id" in (step.get("data") or {})
        if not has_target or domain in ("notify", "homeassistant", "script", "scene", "persistent_notification"):
            continue
        entities, templated = _targets(hass, step, domain)
        registry = er.async_get(hass)
        live = [e for e in entities if hass.states.get(e) is not None or registry.async_get(e) is not None]
        if not live and not templated:
            found.append({"index": index, "action": action, "reason": "no_entity"})
    return found


# ── Dry run ──


def _targets(hass: HomeAssistant, step: dict[str, Any], domain: str) -> tuple[list[str], bool]:
    """The entities a step reaches (its entity_id, areas, devices, labels), of the action's domain; and whether a
    template made it unknowable."""
    target = {**(step.get("target") or {}), **{k: v for k, v in step.items() if k == "entity_id"}}
    data = step.get("data") or {}
    if "entity_id" in data:
        target.setdefault("entity_id", data["entity_id"])
    templated = any(isinstance(v, str) and "{{" in v for v in [*target.values(), *_list(target.get("entity_id"))])
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    found: set[str] = {e for e in _list(target.get("entity_id")) if isinstance(e, str) and "{{" not in e}
    device_ids = set(_list(target.get("device_id")))
    for area_id in _list(target.get("area_id")):
        if ar.async_get(hass).async_get_area(area_id) is None:
            continue
        found.update(e.entity_id for e in er.async_entries_for_area(entities, area_id))
        device_ids.update(d.id for d in dr.async_entries_for_area(devices, area_id))
    for label_id in _list(target.get("label_id")):
        found.update(e.entity_id for e in er.async_entries_for_label(entities, label_id))
        device_ids.update(d.id for d in dr.async_entries_for_label(devices, label_id))
    for device_id in device_ids:
        found.update(e.entity_id for e in er.async_entries_for_device(entities, device_id))
    if "all" in found:
        found = {s.entity_id for s in hass.states.async_all(domain)}
    return sorted(e for e in found if e.split(".", 1)[0] == domain or domain == "homeassistant"), templated


def _render(hass: HomeAssistant, value: Any, variables: dict[str, Any]) -> Any:
    from homeassistant.helpers.template import Template  # noqa: PLC0415

    if isinstance(value, str) and "{{" in value:
        try:
            return Template(value, hass).async_render(variables, parse_result=False)
        except Exception as err:  # noqa: BLE001 - shown as the step's error
            return f"⚠ {err}"
    return value


async def _conditions(hass: HomeAssistant, raw: Any, variables: dict[str, Any], states=None) -> list[dict[str, Any]]:
    from homeassistant.helpers import condition as cond  # noqa: PLC0415
    from homeassistant.helpers import config_validation as cv  # noqa: PLC0415

    results = []
    for index, conf in enumerate(_list(raw)):
        entry: dict[str, Any] = {"index": index, "condition": conf if isinstance(conf, str) else conf.get("condition")}
        try:
            config = conf if isinstance(conf, dict) else {"condition": "template", "value_template": conf}
            # Home Assistant skips one turned off: it neither passes nor fails
            if config.get("enabled", True) is False:
                continue
            if config.get("condition") == "trigger" and "trigger" in variables:
                entry["passed"] = variables["trigger"]["id"] in _list(config.get("id"))
                results.append(entry)
                continue
            if states and config.get("condition") == "state" and isinstance(config.get("entity_id"), str):
                target = config["entity_id"]
                if target in states:
                    entry.update(entity_id=target, read=states[target], state=config.get("state"))
                    entry["passed"] = (
                        None
                        if "for" in config or "attribute" in config
                        else states[target] in _list(config.get("state"))
                    )
                    results.append(entry)
                    continue
            if states and config.get("condition") not in ("state", "trigger", "time", "sun"):
                entry["passed"] = None
                results.append(entry)
                continue
            if states and config.get("condition") == "state" and not isinstance(config.get("entity_id"), str):
                entry["passed"] = None
                results.append(entry)
                continue
            # The schema first: it makes templates of the strings
            validated = await cond.async_validate_condition_config(hass, cv.CONDITION_SCHEMA(config))
            checker = await cond.async_from_config(hass, validated)
            passed = checker(hass, variables)
            # Turned off by a template
            if passed is None:
                continue
            entry["passed"] = bool(passed)
        except Exception as err:  # noqa: BLE001 - one that can't be tested is said so
            entry["passed"] = None
            entry["error"] = str(err)[:200]
        for key in ("entity_id", "state"):
            if isinstance(conf, dict) and key in conf:
                entry[key] = conf[key]
        if isinstance(conf, dict) and isinstance(conf.get("entity_id"), str):
            current = hass.states.get(conf["entity_id"])
            entry["read"] = current.state if current else None
        results.append(entry)
    return results


async def _preview(hass, actions, variables, states, depth=0):
    """Expand only branches with a known outcome. Never execute an action."""
    for step in _list(actions):
        if isinstance(step, str) or (isinstance(step, dict) and "condition" in step):
            # False, it ends this sequence, and only it: the one around a branch goes on, as in Home Assistant
            for check in await _conditions(hass, [step], variables, states):
                yield {"_condition": check}
                if check["passed"] is False:
                    return
            continue
        if not isinstance(step, dict) or not step.get("enabled", True):
            continue
        if depth >= 12 or not ("choose" in step or "if" in step):
            yield step
            if "stop" in step:
                return
            continue
        choose = "choose" in step
        options = _list(step["choose"]) if choose else [{"conditions": step["if"], "sequence": step.get("then")}]
        label = "default" if choose else "else"
        sequence = step.get(label, [])
        for i, option in enumerate(options):
            checks = await _conditions(hass, option.get("conditions"), variables, states)
            if any(c["passed"] is False for c in checks):
                continue
            if any(c["passed"] is None for c in checks):
                label, sequence = "?", []
                break
            label = f"choose #{i + 1}" if choose else "then"
            sequence = option.get("sequence", [])
            break
        yield {"_branch": label}
        async for child in _preview(hass, sequence, variables, states, depth + 1):
            yield child
            if "stop" in child:
                return


async def async_dry_run(hass: HomeAssistant, entity_id: str, trigger=None, states=None) -> dict[str, Any]:
    """What the automation or script would do right now, nothing run."""
    domain = entity_id.split(".", 1)[0]
    if domain not in ("automation", "script"):
        raise ValueError(f"Not an automation or a script: {entity_id}")
    raw = _raw(hass, domain, entity_id)
    if not isinstance(raw, dict):
        raise ValueError(f"No configuration for {entity_id}")
    variables = {"this": hass.states.get(entity_id).as_dict() if hass.states.get(entity_id) else {}}
    states = states or {}
    if trigger:
        variables["trigger"] = {"id": trigger}
    conditions = (
        await _conditions(hass, raw.get("conditions", raw.get("condition")), variables, states)
        if domain == "automation"
        else []
    )
    actions = raw.get("actions", raw.get("action", raw.get("sequence"))) or []
    steps: list[dict[str, Any]] = []
    async for step in _preview(hass, actions, variables, states):
        index = len(steps)
        if "_branch" in step:
            steps.append(
                {"index": index, "kind": "branch", "branch": step["_branch"], "skipped": step["_branch"] == "?"}
            )
            continue
        if "_condition" in step:
            check = step["_condition"]
            # Not told: what follows may not run
            steps.append({**check, "index": index, "kind": "condition", "skipped": check["passed"] is None})
            continue
        action = step.get("action", step.get("service"))
        if isinstance(action, str) and "." in action and "{{" not in action:
            service_domain, service = action.split(".", 1)
            entities, templated = _targets(hass, step, service_domain)
            item: dict[str, Any] = {"index": index, "kind": "action", "action": action, "entities": len(entities)}
            if templated:
                item["templated"] = True
            if service in TURN or service == "toggle":
                wanted = TURN.get(service)
                changes = [
                    e
                    for e in entities
                    if (e in states or hass.states.get(e) is not None)
                    and (wanted is None or (states[e] if e in states else hass.states.get(e).state) != wanted)
                ]
                item["changes"] = len(changes)
                item["unchanged"] = len(entities) - len(changes)
            if service_domain == "notify" or (step.get("data") or {}).get("message") is not None:
                item["message"] = str(_render(hass, (step.get("data") or {}).get("message"), variables) or "")[:300]
            item["exists"] = hass.services.has_service(service_domain, service)
            steps.append(item)
            continue
        kind = next((k for k in (*SKIPPED_STEPS, "event", "stop", "variables") if k in step), "other")
        steps.append({"index": index, "kind": kind, "skipped": kind in SKIPPED_STEPS})
    # One that cannot be tested stops nothing: it is said unknown, and the steps are shown
    passes = all(c.get("passed") is not False for c in conditions)
    known = [s for s in steps if "changes" in s]
    idempotent = (
        all(c.get("passed") is True for c in conditions)
        and bool(known)
        and all(s["changes"] == 0 for s in known)
        and not any(s.get("skipped") for s in steps)
    )
    return {
        "entity_id": entity_id,
        "name": hass.states.get(entity_id).name if hass.states.get(entity_id) else entity_id,
        "conditions": conditions,
        "passes": passes,
        "steps": steps,
        "idempotent": idempotent,
    }


# ── Audit ──


def _strings(node: Any):
    stack = [node]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            yield item
        elif isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def audit_config(raw: Any) -> list[dict[str, Any]]:
    """The written mistakes of one configuration: [{code, snippet}]."""
    found: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def add(code: str, snippet: str) -> None:
        if (code, snippet) not in seen:
            seen.add((code, snippet))
            found.append({"code": code, "snippet": snippet[:160]})

    for text in _strings(raw):
        if "{{" not in text and "{%" not in text:
            continue
        for match in TEXT_VS_NUMBER.finditer(text):
            add("text_vs_number", match.group(0))
        for match in IS_STATE_NUMBER.finditer(text):
            add("is_state_number", match.group(0))
    for item in _walk(raw):
        is_state = item.get("trigger", item.get("platform")) == "state" or item.get("condition") == "state"
        if not is_state:
            continue
        for key in ("state", "to", "from"):
            value = item.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                add("numeric_state", f"{key}: {value}")
    return found


def async_audit(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Every automation and script with a written mistake, the worst first (never true, then the rest)."""
    items = []
    for state in hass.states.async_all(("automation", "script")):
        raw = _raw(hass, state.domain, state.entity_id)
        if not isinstance(raw, dict):
            continue
        findings = audit_config(raw)
        if not findings:
            continue
        object_id = state.entity_id.split(".", 1)[1]
        config_id = state.attributes.get("id")
        edit = (
            f"/config/automation/edit/{config_id}"
            if state.domain == "automation" and config_id
            else f"/config/script/edit/{object_id}"
            if state.domain == "script"
            else None
        )
        items.append(
            {"entity_id": state.entity_id, "name": state.name, "kind": state.domain, "edit": edit, "findings": findings}
        )
    rank = {"is_state_number": 0, "text_vs_number": 1, "numeric_state": 2}
    items.sort(key=lambda i: (min(rank[f["code"]] for f in i["findings"]), str(i["name"]).casefold()))
    return items

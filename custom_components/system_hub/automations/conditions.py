"""Conditional labels: what carries such a label is watched only while an entity is in one of the states set.

A rule is `{label_id: {"entity_id": "binary_sensor.home_occupied", "states": ["on"]}}`. While its condition is not met,
an automation, entity or device with the label is left out as if it were ignored: its runs are not checked, it is not a
source of linked entities, and an entity with it is not watched. Once the condition is met again, the automations with
the label are still left alone for the grace period (devices turned back on take a moment to come back).

No Home Assistant import. An entity missing, unavailable or unknown counts as met: a broken presence sensor must not
turn the monitoring off for good. A rule without states is met too.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta
from typing import Any, Final

ENTITY: Final = "entity_id"
STATES: Final = "states"
_NOT_KNOWN: Final = frozenset({"unavailable", "unknown"})


def states_of(value: Any) -> list[str]:
    """The states of a rule: a list, or a text with commas ("on, home"); blanks dropped, case kept."""
    if value is None:
        return []
    items = value.split(",") if isinstance(value, str) else list(value) if isinstance(value, (list, tuple)) else []
    return [item.strip() for item in items if isinstance(item, str) and item.strip()]


def rules_of(value: Any) -> dict[str, dict[str, Any]]:
    """The valid rules of the settings: a label, an entity and its states."""
    if not isinstance(value, Mapping):
        return {}
    rules = {}
    for label, rule in value.items():
        if isinstance(rule, Mapping) and isinstance(rule.get(ENTITY), str) and rule.get(ENTITY):
            rules[str(label)] = {ENTITY: rule[ENTITY], STATES: states_of(rule.get(STATES))}
    return rules


def met(state: str | None, allowed: Iterable[str]) -> bool:
    allowed = set(allowed)
    return state is None or state in _NOT_KNOWN or not allowed or state in allowed


def entities(rules: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """The entities the rules depend on."""
    return sorted({rule[ENTITY] for rule in rules.values() if rule.get(ENTITY)})


def changes(
    rules: Mapping[str, Mapping[str, Any]], entity_id: str, old: str | None, new: str | None
) -> tuple[set[str], set[str]]:
    """The labels whose condition became met, and those whose condition stopped being met, for one state change.

    A change between two states on the same side (home → holiday_home, both allowed) is neither: it doesn't start the
    grace period again.
    """
    now_met: set[str] = set()
    now_unmet: set[str] = set()
    if old == new:
        return now_met, now_unmet
    for label, rule in rules.items():
        if rule.get(ENTITY) != entity_id:
            continue
        before, after = met(old, rule.get(STATES) or []), met(new, rule.get(STATES) or [])
        if after and not before:
            now_met.add(label)
        elif before and not after:
            now_unmet.add(label)
    return now_met, now_unmet


def holding(
    labels: Iterable[str],
    rules: Mapping[str, Mapping[str, Any]],
    states: Mapping[str, str | None],
    now: datetime,
    grace_minutes: float = 0,
    met_since: Mapping[str, datetime] | None = None,
) -> set[str]:
    """The labels that hold the monitoring back now: condition not met, or met again less than the grace ago.

    Something with several conditional labels is held back as soon as one of them holds it.
    """
    met_since = met_since or {}
    held = set()
    for label in labels:
        rule = rules.get(label)
        if not rule:
            continue
        if not met(states.get(rule.get(ENTITY)), rule.get(STATES) or []) or (
            grace_minutes
            and (since := met_since.get(label)) is not None
            and now - since < timedelta(minutes=grace_minutes)
        ):
            held.add(label)
    return held

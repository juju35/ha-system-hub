"""The Automations module's settings for the failed automations and the unavailable linked entities.

Read fresh at each use, so a change applies at the next run without waiting for the reload.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from . import CONF_EXCLUDE_DEVICES, CONF_EXCLUDE_ENTITIES, _values, entity_matcher
from .conditions import rules_of

# Minutes an entity used by an automation, a script or a scene stays unavailable before it is listed
CONF_UNAVAILABLE_MINUTES: Final = "unavailable_threshold_minutes"
DEFAULT_UNAVAILABLE_MINUTES: Final = 15
# Automations turned off are not sources of linked entities (scripts and scenes have no such state)
CONF_SKIP_OFF: Final = "exclude_off_automations"
# Labels: an automation with one is never checked nor a source; an entity or a device with one is not watched
CONF_EXCLUDED_LABELS: Final = "excluded_labels"
# Failures in a row before an automation is listed, and the higher counts of the automations using some entities
CONF_STREAK: Final = "failure_streak_threshold"
DEFAULT_STREAK: Final = 1
CONF_STREAK_OVERRIDES: Final = "entity_streak_overrides"
# Automations left out of one list only: their failures, or their linked entities
CONF_NOT_FAILURES: Final = "excluded_from_failures"
CONF_NOT_SOURCES: Final = "excluded_from_linked"
# Entities allowed to be unavailable: still followed, listed apart and counted nowhere
CONF_IGNORED_LINKED: Final = "ignored_linked"
# Opposing commands that are normal (conflicts.pair_key); set from the tab only
CONF_NORMAL_CONFLICTS: Final = "normal_conflicts"
# Error texts (plain parts of the message, case kept) whose runs are ignored
CONF_IGNORED_ERRORS: Final = "ignored_error_texts"
# Conditional labels (see conditions.py) and their grace after the condition is met again
CONF_CONDITIONAL: Final = "conditional_labels"
CONF_GRACE: Final = "condition_grace_minutes"
DEFAULT_GRACE: Final = 5
# One Repairs issue per failed automation, per unavailable linked entity: off by default
CONF_REPAIRS_FAILED: Final = "repairs_failed"
CONF_REPAIRS_LINKED: Final = "repairs_linked"


def _int(value: Any, default: int, low: int) -> int:
    try:
        return max(low, int(value))
    except (TypeError, ValueError):
        return default


def _float(value: Any, default: float) -> float:
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return default


def streak_overrides(value: Any) -> dict[str, int]:
    if not isinstance(value, Mapping):
        return {}
    found = {}
    for entity_id, count in value.items():
        number = _int(count, 0, 0)
        if isinstance(entity_id, str) and "." in entity_id and number >= 1:
            found[entity_id] = number
    return found


class Settings:
    """The settings, read from the module's options (a callable, so that the latest ones are read)."""

    def __init__(self, read: Callable[[], dict[str, Any]]) -> None:
        self._read = read

    @property
    def raw(self) -> dict[str, Any]:
        return self._read() or {}

    @property
    def unavailable_minutes(self) -> int:
        return _int(self.raw.get(CONF_UNAVAILABLE_MINUTES), DEFAULT_UNAVAILABLE_MINUTES, 1)

    @property
    def skip_off(self) -> bool:
        return bool(self.raw.get(CONF_SKIP_OFF, False))

    @property
    def excluded_labels(self) -> set[str]:
        return set(_values(self.raw.get(CONF_EXCLUDED_LABELS)))

    @property
    def streak(self) -> int:
        return _int(self.raw.get(CONF_STREAK), DEFAULT_STREAK, 1)

    @property
    def overrides(self) -> dict[str, int]:
        return streak_overrides(self.raw.get(CONF_STREAK_OVERRIDES))

    @property
    def not_failures(self) -> set[str]:
        return set(_values(self.raw.get(CONF_NOT_FAILURES)))

    @property
    def not_sources(self) -> set[str]:
        return set(_values(self.raw.get(CONF_NOT_SOURCES)))

    @property
    def ignored_linked(self) -> set[str]:
        return set(_values(self.raw.get(CONF_IGNORED_LINKED)))

    @property
    def normal_conflicts(self) -> set[str]:
        return set(_values(self.raw.get(CONF_NORMAL_CONFLICTS)))

    @property
    def ignored_errors(self) -> list[str]:
        return _values(self.raw.get(CONF_IGNORED_ERRORS))

    @property
    def conditional(self) -> dict[str, dict[str, Any]]:
        return rules_of(self.raw.get(CONF_CONDITIONAL))

    @property
    def grace(self) -> float:
        return _float(self.raw.get(CONF_GRACE, DEFAULT_GRACE), DEFAULT_GRACE)

    @property
    def repairs_failed(self) -> bool:
        return bool(self.raw.get(CONF_REPAIRS_FAILED, False))

    @property
    def repairs_linked(self) -> bool:
        return bool(self.raw.get(CONF_REPAIRS_LINKED, False))

    @property
    def excluded_devices(self) -> list[str]:
        return _values(self.raw.get(CONF_EXCLUDE_DEVICES))

    def entity_matcher(self) -> Callable[[str], bool] | None:
        return entity_matcher(self.raw.get(CONF_EXCLUDE_ENTITIES))

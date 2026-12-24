"""Settings of the Automations module: devices and entities left out (as the Automations card's options), how the
failed automations and the unavailable linked entities are found, and the inactive automations."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.helpers.selector import (
    BooleanSelector,
    DeviceSelector,
    DeviceSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    LabelSelector,
    LabelSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    ObjectSelector,
    TextSelector,
    TextSelectorConfig,
)

from . import CONF_EXCLUDE_DEVICES, CONF_EXCLUDE_ENTITIES, _values
from .conditions import rules_of
from .inactive import CONF_IGNORED_INACTIVE, CONF_INACTIVE_DAYS, ignored, inactive_days
from .settings import (
    CONF_CONDITIONAL,
    CONF_EXCLUDED_LABELS,
    CONF_GRACE,
    CONF_IGNORED_ERRORS,
    CONF_IGNORED_LINKED,
    CONF_NOT_FAILURES,
    CONF_NOT_SOURCES,
    CONF_REPAIRS_FAILED,
    CONF_REPAIRS_LINKED,
    CONF_SKIP_OFF,
    CONF_STREAK,
    CONF_STREAK_OVERRIDES,
    CONF_UNAVAILABLE_MINUTES,
    Settings,
    streak_overrides,
)


def _box(low: int, high: int, unit: str | None = None) -> NumberSelector:
    config = NumberSelectorConfig(min=low, max=high, step=1, mode=NumberSelectorMode.BOX)
    if unit:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


def settings_schema(current: dict[str, Any]) -> vol.Schema:
    read = Settings(lambda: current)
    # Lists that can be emptied: a suggested value, not a default that would come back once emptied.
    return vol.Schema(
        {
            vol.Optional(
                CONF_EXCLUDE_DEVICES, description={"suggested_value": _values(current.get(CONF_EXCLUDE_DEVICES))}
            ): DeviceSelector(DeviceSelectorConfig(multiple=True)),
            vol.Optional(
                CONF_EXCLUDE_ENTITIES, description={"suggested_value": _values(current.get(CONF_EXCLUDE_ENTITIES))}
            ): TextSelector(TextSelectorConfig(multiple=True)),
            vol.Optional(
                CONF_EXCLUDED_LABELS, description={"suggested_value": sorted(read.excluded_labels)}
            ): LabelSelector(LabelSelectorConfig(multiple=True)),
            vol.Required(CONF_UNAVAILABLE_MINUTES, default=read.unavailable_minutes): _box(1, 1440, "min"),
            vol.Required(CONF_SKIP_OFF, default=read.skip_off): BooleanSelector(),
            vol.Optional(CONF_NOT_SOURCES, description={"suggested_value": sorted(read.not_sources)}): EntitySelector(
                EntitySelectorConfig(domain="automation", multiple=True)
            ),
            vol.Required(CONF_STREAK, default=read.streak): _box(1, 100),
            vol.Optional(CONF_STREAK_OVERRIDES, description={"suggested_value": read.overrides}): ObjectSelector(),
            vol.Optional(CONF_NOT_FAILURES, description={"suggested_value": sorted(read.not_failures)}): EntitySelector(
                EntitySelectorConfig(domain="automation", multiple=True)
            ),
            vol.Optional(CONF_IGNORED_ERRORS, description={"suggested_value": read.ignored_errors}): TextSelector(
                TextSelectorConfig(multiple=True)
            ),
            vol.Optional(CONF_CONDITIONAL, description={"suggested_value": read.conditional}): ObjectSelector(),
            vol.Required(CONF_GRACE, default=int(read.grace)): _box(0, 240, "min"),
            vol.Required(CONF_REPAIRS_FAILED, default=read.repairs_failed): BooleanSelector(),
            vol.Required(CONF_REPAIRS_LINKED, default=read.repairs_linked): BooleanSelector(),
            vol.Optional(
                CONF_IGNORED_LINKED, description={"suggested_value": sorted(read.ignored_linked)}
            ): EntitySelector(EntitySelectorConfig(multiple=True)),
            vol.Required(CONF_INACTIVE_DAYS, default=inactive_days(current)): _box(1, 3650, "d"),
            vol.Optional(CONF_IGNORED_INACTIVE, description={"suggested_value": ignored(current)}): EntitySelector(
                EntitySelectorConfig(domain="automation", multiple=True)
            ),
        }
    )


def settings_options(user_input: dict[str, Any]) -> dict[str, Any]:
    read = Settings(lambda: user_input)
    return {
        CONF_EXCLUDE_DEVICES: _values(user_input.get(CONF_EXCLUDE_DEVICES)),
        CONF_EXCLUDE_ENTITIES: _values(user_input.get(CONF_EXCLUDE_ENTITIES)),
        CONF_EXCLUDED_LABELS: sorted(read.excluded_labels),
        CONF_UNAVAILABLE_MINUTES: read.unavailable_minutes,
        CONF_SKIP_OFF: read.skip_off,
        CONF_NOT_SOURCES: sorted(read.not_sources),
        CONF_STREAK: read.streak,
        CONF_STREAK_OVERRIDES: streak_overrides(user_input.get(CONF_STREAK_OVERRIDES)),
        CONF_NOT_FAILURES: sorted(read.not_failures),
        CONF_IGNORED_ERRORS: read.ignored_errors,
        CONF_CONDITIONAL: rules_of(user_input.get(CONF_CONDITIONAL)),
        CONF_GRACE: int(read.grace),
        CONF_REPAIRS_FAILED: read.repairs_failed,
        CONF_REPAIRS_LINKED: read.repairs_linked,
        CONF_IGNORED_LINKED: sorted(read.ignored_linked),
        CONF_INACTIVE_DAYS: inactive_days(user_input),
        CONF_IGNORED_INACTIVE: _values(user_input.get(CONF_IGNORED_INACTIVE)),
    }

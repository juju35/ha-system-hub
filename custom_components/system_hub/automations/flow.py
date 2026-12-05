"""Settings of the Automations module: devices and entities left out, as the Automation Monitor card's options."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.helpers.selector import (
    DeviceSelector,
    DeviceSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

from . import CONF_EXCLUDE_DEVICES, CONF_EXCLUDE_ENTITIES, _values
from .inactive import CONF_IGNORED_INACTIVE, CONF_INACTIVE_DAYS, ignored, inactive_days


def settings_schema(current: dict[str, Any]) -> vol.Schema:
    # Lists that can be emptied: a suggested value, not a default that would come back once emptied.
    return vol.Schema(
        {
            vol.Optional(
                CONF_EXCLUDE_DEVICES, description={"suggested_value": _values(current.get(CONF_EXCLUDE_DEVICES))}
            ): DeviceSelector(DeviceSelectorConfig(multiple=True)),
            vol.Optional(
                CONF_EXCLUDE_ENTITIES, description={"suggested_value": _values(current.get(CONF_EXCLUDE_ENTITIES))}
            ): TextSelector(TextSelectorConfig(multiple=True)),
            vol.Required(CONF_INACTIVE_DAYS, default=inactive_days(current)): NumberSelector(
                NumberSelectorConfig(min=1, max=3650, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="d")
            ),
            vol.Optional(CONF_IGNORED_INACTIVE, description={"suggested_value": ignored(current)}): EntitySelector(
                EntitySelectorConfig(domain="automation", multiple=True)
            ),
        }
    )


def settings_options(user_input: dict[str, Any]) -> dict[str, Any]:
    return {
        CONF_EXCLUDE_DEVICES: _values(user_input.get(CONF_EXCLUDE_DEVICES)),
        CONF_EXCLUDE_ENTITIES: _values(user_input.get(CONF_EXCLUDE_ENTITIES)),
        CONF_INACTIVE_DAYS: inactive_days(user_input),
        CONF_IGNORED_INACTIVE: _values(user_input.get(CONF_IGNORED_INACTIVE)),
    }

"""Settings of the Marketplace module: interval of the automatic check, backup before installing, stale days, updates
ignored."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .const import CONF_BACKUP_BEFORE_INSTALL, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, MAX_SCAN_INTERVAL
from .health import CONF_STALE_DAYS, DEFAULT_STALE_DAYS, MAX_STALE_DAYS
from .ignored import CONF_IGNORED_UPDATES, ignored_updates


def settings_schema(current: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_SCAN_INTERVAL, default=int(current.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
            ): NumberSelector(
                NumberSelectorConfig(
                    min=0, max=MAX_SCAN_INTERVAL, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="h"
                )
            ),
            vol.Required(
                CONF_BACKUP_BEFORE_INSTALL, default=bool(current.get(CONF_BACKUP_BEFORE_INSTALL, False))
            ): BooleanSelector(),
            vol.Required(
                CONF_STALE_DAYS, default=int(current.get(CONF_STALE_DAYS, DEFAULT_STALE_DAYS))
            ): NumberSelector(
                NumberSelectorConfig(
                    min=0, max=MAX_STALE_DAYS, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="d"
                )
            ),
            # A list that can be emptied: a suggested value, not a default that would come back once emptied
            vol.Optional(
                CONF_IGNORED_UPDATES, description={"suggested_value": ignored_updates(current)}
            ): EntitySelector(EntitySelectorConfig(domain="update", multiple=True)),
        }
    )


def settings_options(user_input: dict[str, Any]) -> dict[str, Any]:
    return {
        CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
        CONF_BACKUP_BEFORE_INSTALL: bool(user_input.get(CONF_BACKUP_BEFORE_INSTALL, False)),
        CONF_STALE_DAYS: int(user_input.get(CONF_STALE_DAYS, DEFAULT_STALE_DAYS)),
        CONF_IGNORED_UPDATES: ignored_updates(user_input),
    }

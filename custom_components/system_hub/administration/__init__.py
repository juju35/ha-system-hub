"""Administration actions: change Home Assistant itself from an automation, a script or the developer tools.

Every action is for administrators only (a call with no user, from an automation, is allowed). Each family lives in its
own module, which gives its actions as `Action`s; they are registered once, at the integration's setup, whatever the
modules turned on: they don't depend on any of them.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse

from ..admin import admin_only
from ..const import DOMAIN


@dataclass(frozen=True)
class Action:
    """An action: its schema, what it does, and whether it answers (OPTIONAL: on demand, ONLY: always)."""

    schema: vol.Schema
    handler: Callable[[HomeAssistant, ServiceCall], Awaitable[dict[str, Any] | None]]
    response: SupportsResponse = SupportsResponse.NONE


def async_setup_administration(hass: HomeAssistant) -> None:
    """Register every administration action."""
    from . import operations, registries, system

    for family in (registries, system, operations):
        for name, action in family.ACTIONS.items():
            hass.services.async_register(
                DOMAIN,
                name,
                admin_only(hass, _handler(hass, action)),
                schema=action.schema,
                supports_response=action.response,
            )


def _handler(hass: HomeAssistant, action: Action) -> Callable[[ServiceCall], Awaitable[ServiceResponse]]:
    async def run(call: ServiceCall) -> ServiceResponse:
        result = await action.handler(hass, call)
        if action.response is SupportsResponse.NONE or not call.return_response:
            return None
        return result

    return run

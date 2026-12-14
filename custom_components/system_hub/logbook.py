"""The logbook lines of the Automations module's events: an automation failed or recovered, an entity it uses became
unavailable or came back."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.components.logbook import (
    LOGBOOK_ENTRY_ENTITY_ID,
    LOGBOOK_ENTRY_MESSAGE,
    LOGBOOK_ENTRY_NAME,
    LazyEventPartialState,
)
from homeassistant.core import HomeAssistant, callback

from .automations.tracker import EVENT_AVAILABLE, EVENT_FAILED, EVENT_RECOVERED, EVENT_UNAVAILABLE
from .const import DOMAIN

# Built at run time: in English, as the error messages they carry
MESSAGES: dict[str, Callable[[dict[str, Any]], str]] = {
    EVENT_FAILED: lambda data: f"failed: {data.get('error_message') or 'unknown error'}",
    EVENT_RECOVERED: lambda _data: "recovered",
    EVENT_UNAVAILABLE: lambda _data: "became unavailable (used by an automation, a script or a scene)",
    EVENT_AVAILABLE: lambda _data: "became available again",
}


@callback
def async_describe_events(
    hass: HomeAssistant,
    async_describe_event: Callable[[str, str, Callable[[LazyEventPartialState], dict[str, Any]]], None],
) -> None:
    for event_type, message in MESSAGES.items():

        @callback
        def describe(
            event: LazyEventPartialState, message: Callable[[dict[str, Any]], str] = message
        ) -> dict[str, Any]:
            data = event.data
            return {
                LOGBOOK_ENTRY_NAME: data.get("name"),
                LOGBOOK_ENTRY_MESSAGE: message(data),
                LOGBOOK_ENTRY_ENTITY_ID: data.get("entity_id"),
            }

        async_describe_event(DOMAIN, event_type, describe)

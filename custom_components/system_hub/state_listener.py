"""One state_changed listener for every module, filtered by domain before Home Assistant creates any job.

A module subscribes with the domains it cares about and a callback; the bus listener is registered with the first
subscriber and removed with the last. Its `event_filter` runs inline in the bus for every state change and only
looks the domain up in a set, so a state change of a domain nobody follows costs one lookup, and the modules no longer
each wake on every state change of the house.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Final

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback

DATA_KEY: Final = "system_hub_state_listener"

StateCallback = Callable[[Event[EventStateChangedData]], None]


class SharedStateListener:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._by_domain: dict[str, list[StateCallback]] = {}
        self._unsub: CALLBACK_TYPE | None = None

    @callback
    def _wanted(self, data: EventStateChangedData) -> bool:
        return data["entity_id"].split(".", 1)[0] in self._by_domain

    @callback
    def _dispatch(self, event: Event[EventStateChangedData]) -> None:
        for target in tuple(self._by_domain.get(event.data["entity_id"].split(".", 1)[0], ())):
            target(event)

    @callback
    def async_subscribe(self, domains: Iterable[str], target: StateCallback) -> CALLBACK_TYPE:
        wanted = tuple(dict.fromkeys(domains))
        for domain in wanted:
            self._by_domain.setdefault(domain, []).append(target)
        if self._unsub is None:
            self._unsub = self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._dispatch, event_filter=self._wanted)

        @callback
        def unsubscribe() -> None:
            for domain in wanted:
                targets = self._by_domain.get(domain, [])
                if target in targets:
                    targets.remove(target)
                if not targets:
                    self._by_domain.pop(domain, None)
            if not self._by_domain and self._unsub is not None:
                self._unsub()
                self._unsub = None

        return unsubscribe


@callback
def async_subscribe(hass: HomeAssistant, domains: Iterable[str], target: StateCallback) -> CALLBACK_TYPE:
    """Calls `target` (a callback) on each state change of an entity of one of `domains`; returns the unsubscribe."""
    listener = hass.data.get(DATA_KEY)
    if listener is None:
        listener = hass.data[DATA_KEY] = SharedStateListener(hass)
    return listener.async_subscribe(domains, target)

"""Updates ignored for good: whatever version comes next, in Home Assistant as a whole and not only in System Hub.

Home Assistant only skips one version (update.skip): the next one shows again. An ignored update has each new version
skipped as soon as its entity reports it, so its state stays "off" everywhere (Settings, dashboards, automations).
The list is saved in the options (`marketplace.ignored_updates`, system_hub.yaml included) and Home Assistant restores
the version skipped, so both survive a restart. The versions skipped here are remembered: once an update is no longer
ignored, its version is offered again, unless the user skipped it themselves.

An entity that updates by itself (`auto_update`) can't be skipped: it is only left out of System Hub.
"""

from __future__ import annotations

import logging
from typing import Any, Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store

from .. import state_listener
from ..const import DOMAIN, MODULE_MARKETPLACE
from ..orphans.services import NO_RELOAD_KEY

_LOGGER = logging.getLogger(__name__)

CONF_IGNORED_UPDATES: Final = "ignored_updates"
STORAGE_KEY: Final = f"{DOMAIN}.ignored_updates"
STORAGE_VERSION: Final = 1
DATA_KEY: Final = "ignored_updates"


def ignored_updates(options: dict[str, Any]) -> list[str]:
    """The update entities ignored, from the module's options."""
    value = options.get(CONF_IGNORED_UPDATES)
    return sorted({str(v) for v in value}) if isinstance(value, list) else []


@callback
def is_ignored(hass: HomeAssistant, entity_id: str) -> bool:
    """Whether this update is ignored (never with the Updates module turned off)."""
    return entity_id in hass.data.get(DOMAIN, {}).get(DATA_KEY, ())


class IgnoredUpdates:
    """Keeps the ignored updates skipped, version after version."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, options: dict[str, Any]) -> None:
        self.hass = hass
        self.entry = entry
        self.entities = set(ignored_updates(options))
        # The version skipped here, by entity
        self._skipped: dict[str, str] = {}
        self._store: Store[dict[str, str]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        # The entities being skipped or offered again now
        self._busy: set[str] = set()

    async def async_setup(self) -> None:
        self._skipped = dict(await self._store.async_load() or {})
        data = self.hass.data.setdefault(DOMAIN, {})
        data[DATA_KEY] = self.entities

        @callback
        def unload() -> None:
            data.pop(DATA_KEY, None)

        @callback
        def update_changed(event: Event[EventStateChangedData]) -> None:
            self._sync(event.data["entity_id"])

        @callback
        def sync_all(_hass: HomeAssistant) -> None:
            for entity_id in self.entities | set(self._skipped):
                self._sync(entity_id)

        self.entry.async_on_unload(unload)
        self.entry.async_on_unload(state_listener.async_subscribe(self.hass, ("update",), update_changed))
        self.entry.async_on_unload(self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._registry_updated))
        self.entry.async_on_unload(async_at_started(self.hass, sync_all))

    @callback
    def async_ignore(self, entity_id: str, ignore: bool) -> list[str]:
        """Ignore an update, or offer it again: saved in the options without a reload."""
        if ignore:
            self.entities.add(entity_id)
        else:
            self.entities.discard(entity_id)
        self._save_options()
        self._sync(entity_id)
        return sorted(self.entities)

    @callback
    def _save_options(self) -> None:
        current = self.entry.options.get(MODULE_MARKETPLACE)
        module = {**(current if isinstance(current, dict) else {}), CONF_IGNORED_UPDATES: sorted(self.entities)}
        options = {**self.entry.options, MODULE_MARKETPLACE: module}
        if options == self.entry.options:
            return
        self.hass.data.setdefault(DOMAIN, {})[NO_RELOAD_KEY] = options
        self.hass.config_entries.async_update_entry(self.entry, options=options)

    @callback
    def _registry_updated(self, event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        """An ignored entity renamed stays ignored."""
        old = event.data.get("old_entity_id")
        if not isinstance(old, str):
            return
        new = event.data["entity_id"]
        if old in self._skipped:
            self._skipped[new] = self._skipped.pop(old)
            self._save_skipped()
        if old in self.entities:
            self.entities.discard(old)
            self.entities.add(new)
            self._save_options()

    @callback
    def _save_skipped(self) -> None:
        self._store.async_delay_save(lambda: dict(self._skipped), 0)

    @callback
    def _sync(self, entity_id: str) -> None:
        """Skip the version an ignored update offers; offer again the one skipped here once it is not ignored."""
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE or entity_id in self._busy:
            return
        attrs = state.attributes
        if entity_id in self.entities:
            # Being installed (asked for from elsewhere): left alone until it ends
            installing = attrs.get("in_progress") not in (None, False)
            if state.state != STATE_ON or installing or attrs.get("auto_update") or not attrs.get("latest_version"):
                return
            self._call("skip", entity_id, str(attrs["latest_version"]))
        elif (version := self._skipped.get(entity_id)) is not None:
            if attrs.get("skipped_version") == version:
                self._call("clear_skipped", entity_id, None)
            else:
                del self._skipped[entity_id]
                self._save_skipped()

    @callback
    def _call(self, service: str, entity_id: str, version: str | None) -> None:
        self._busy.add(entity_id)
        self.entry.async_create_task(self.hass, self._async_call(service, entity_id, version))

    async def _async_call(self, service: str, entity_id: str, version: str | None) -> None:
        try:
            await self.hass.services.async_call("update", service, {ATTR_ENTITY_ID: entity_id}, blocking=True)
        except Exception as err:  # noqa: BLE001 - tried again when the entity changes; left out of System Hub anyway
            _LOGGER.warning("Could not %s the version of %s: %s", service.replace("_", " "), entity_id, err)
            return
        finally:
            self._busy.discard(entity_id)
        if version is None:
            self._skipped.pop(entity_id, None)
        else:
            self._skipped[entity_id] = version
        self._save_skipped()
        # Ignored or not ignored any more, or a newer version, during the call
        state = self.hass.states.get(entity_id)
        if (entity_id in self.entities) == (version is None) or (
            state is not None and version is not None and state.attributes.get("latest_version") != version
        ):
            self._sync(entity_id)

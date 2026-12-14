"""Since when an entity is unavailable (or unknown), kept across restarts.

Home Assistant cannot tell: at every start each entity starts over, an unavailable one gets `last_changed` = the start.
So an entity that has been down for weeks looks down for a few minutes after each restart, and never reaches a
"stale after 24 h" threshold when Home Assistant restarts every day.

The tracker writes the moment down itself, when a scan sees the entity down, and keeps it in a store. Nothing listens
to the state machine: the moments are read and noted by the scans that need them (Cleanup every 15 minutes), so the
cost is one dictionary lookup per down entity and a delayed write of a small file.

The rule, for an entity down in state S:
- its `last_changed` is a real change made since the tracker started (later than the start plus a margin): that is the
  moment, noted;
- else (the state may be the one a start gives every entity): the moment noted before, if it was for S, else
  `last_changed`, noted — but only once the margin is over: until then the entity may only be late to answer (fixed
  while Home Assistant was off), so its own `last_changed` is used and nothing noted is changed.
An entity seen up again, or no longer in the entity registry, is forgotten.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

STORAGE_KEY: Final = "system_hub.unavailable"
STORAGE_VERSION: Final = 1
SAVE_DELAY: Final = 60
# A state changed this soon after the tracker started may be the one the start gave the entity.
START_MARGIN: Final = timedelta(minutes=5)


class UnavailableTracker:
    """{entity_id: (state, since)} of the down entities, read and noted by the scans, stored across restarts."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._seen: dict[str, tuple[str, datetime]] = {}
        self.started = dt_util.utcnow()

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        for entity_id, item in (data.get("entities") or {}).items():
            since = dt_util.parse_datetime(str(item.get("since") or ""))
            if since is not None and isinstance(item.get("state"), str):
                self._seen[entity_id] = (item["state"], since)

    @callback
    def since(self, state: State) -> datetime:
        """Since when `state` (unavailable or unknown) has held, restarts included; noted for the next start."""
        changed = state.last_changed
        noted = self._seen.get(state.entity_id)
        settled = self.started + START_MARGIN
        # Right after a start, an entity still down may only be late to answer (a device fixed while Home Assistant
        # was off): it is judged once the margin is over, the moment noted before kept untouched until then.
        if changed <= settled and dt_util.utcnow() < settled:
            return changed
        new = changed > settled or noted is None or noted[0] != state.state
        moment = changed if new else min(noted[1], changed)
        if noted != (state.state, moment):
            self._seen[state.entity_id] = (state.state, moment)
            self._save()
        return moment

    @callback
    def noted(self, state: State) -> datetime | None:
        """The moment noted for `state`'s entity in this same state (restarts included), read only; None if none."""
        noted = self._seen.get(state.entity_id)
        return noted[1] if noted is not None and noted[0] == state.state else None

    @callback
    def forget(self, entity_id: str) -> None:
        """The entity is up again: the next time it goes down starts a new moment."""
        if self._seen.pop(entity_id, None) is not None:
            self._save()

    @callback
    def prune(self, keep: set[str]) -> None:
        """Forget the entities that are no longer in the registry."""
        gone = [e for e in self._seen if e not in keep]
        for entity_id in gone:
            del self._seen[entity_id]
        if gone:
            self._save()

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(self._data, SAVE_DELAY)

    @callback
    def _data(self) -> dict[str, Any]:
        return {"entities": {e: {"state": s, "since": t.isoformat()} for e, (s, t) in self._seen.items()}}


async def async_remove_store(hass: HomeAssistant) -> None:
    """The entry is removed: the moments go with it."""
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_remove()

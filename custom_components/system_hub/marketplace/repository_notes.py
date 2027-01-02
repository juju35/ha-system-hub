"""A short personal note per Marketplace repository, shown with its update ("check the battery groups afterwards").

Stored by repository id, so that it outlives versions, restarts and a renamed update entity.
"""

from __future__ import annotations

from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from ..const import DOMAIN

STORAGE_KEY: Final = f"{DOMAIN}.marketplace_notes"
STORAGE_VERSION: Final = 1
MAX_NOTE_LENGTH: Final = 300


class RepositoryNotes:
    """The notes, by repository id."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.notes: dict[str, str] = {}

    async def async_load(self) -> None:
        stored = (await self._store.async_load() or {}).get("notes")
        if isinstance(stored, dict):
            self.notes = {str(k): v for k, v in stored.items() if isinstance(v, str) and v}

    async def async_set(self, repository_id: str, text: str) -> str:
        """Save a note, or clear it with an empty text; written at once, a reload right after reads it again."""
        text = text.strip()
        if text:
            self.notes[repository_id] = text
        else:
            self.notes.pop(repository_id, None)
        await self._store.async_save({"notes": dict(self.notes)})
        return text

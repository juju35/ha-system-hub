"""Deleted entities the options of an integration still name (Cleanup → Broken references).

An integration's options have no common shape, so a text that looks like an entity ID proves nothing. Only the entities
the entity registry remembers as deleted are looked for, as a whole value or a whole key: an ID that never existed is
not reported. What is found is told by its path in the options (`rooms[0].sensor`), never by the values around it, and
nothing is offered to change it. Home Assistant forgets a deleted entity after 30 days without a config entry (its
integration removed, or set up in YAML).
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from typing import TYPE_CHECKING, Any, Final

from homeassistant.config_entries import SOURCE_IGNORE
from homeassistant.core import HomeAssistant

from ..const import DOMAIN
from .broken import HELPER_SOURCES

if TYPE_CHECKING:
    from .broken import Checker

# Read elsewhere (the helpers here, HomeKit and Proximity in checks.py), and System Hub's own lists of what to ignore
SKIPPED: Final = frozenset({*HELPER_SOURCES, "homekit", "proximity", DOMAIN})
# A key shown in a path: a field's name or an entity ID. Another one may be something the user typed: "…"
_KEY: Final = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}(\.[a-z0-9_]{1,190})?")
# The places told for an entity, then how many more
MAX_PATHS: Final = 5


def _texts(node: Any, path: str = "") -> Iterator[tuple[str, str]]:
    """Every text of the options, keys included, with its path."""
    if isinstance(node, str):
        yield node, path
    elif isinstance(node, Mapping):
        for key, value in node.items():
            name = str(key)
            here = name if _KEY.fullmatch(name) else "…"
            here = f"{path}.{here}" if path else here
            yield name, here
            yield from _texts(value, here)
    elif isinstance(node, (list, tuple)):
        for position, value in enumerate(node):
            yield from _texts(value, f"{path}[{position}]")
    elif isinstance(node, (set, frozenset)):
        for value in node:
            yield from _texts(value, f"{path}[]")


def deleted_in_options(hass: HomeAssistant, checker: Checker) -> list[dict[str, Any]]:
    """The integrations whose options name an entity known to be deleted, and where."""
    deleted = {
        entry.entity_id for entry in checker.entities.deleted_entities.values() if checker.entity_gone(entry.entity_id)
    }
    if not deleted:
        return []
    items = []
    for entry in hass.config_entries.async_entries():
        if entry.domain in SKIPPED or entry.disabled_by is not None or entry.source == SOURCE_IGNORE:
            continue
        found: dict[str, list[str]] = {}
        for text, path in _texts(entry.options):
            if text in deleted:
                found.setdefault(text, []).append(path)
        if found:
            items.append(
                {
                    "kind": "integration",
                    "id": entry.entry_id,
                    "name": entry.title,
                    "domain": entry.domain,
                    "edit": f"/config/integrations/integration/{entry.domain}",
                    "refs": [
                        {
                            "type": "option",
                            "id": entity_id,
                            "suggestion": None,
                            "paths": sorted(paths)[:MAX_PATHS],
                            **({"more": len(paths) - MAX_PATHS} if len(paths) > MAX_PATHS else {}),
                        }
                        for entity_id, paths in sorted(found.items())
                    ],
                }
            )
    return items

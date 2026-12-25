"""Cleanup's recycle bin: what a bulk removal took out of the registries, kept for a number of days to restore.

Before Cleanup removes an orphaned entity or device, its registry entry is copied here (its ID, platform and unique
ID, its config entry and device, the name, icon, area, labels and aliases the user gave it, whether it was disabled or
hidden). Restore puts it back in the registry with those settings; a device needs one of its config entries to still
exist (Home Assistant attaches a device to an entry), and its entities come back on it. Nothing else is kept: neither
the states, nor the history, nor the statistics, which Home Assistant's own recorder keeps or drops as it always does.
An item expires after the days set (30 by default; 0 turns the bin off) and is checked every hour.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterable
from datetime import timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from ..registry_compat import device_attr, full_device

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY: Final = f"{DOMAIN}.recycle_bin"
STORAGE_VERSION: Final = 1
CONF_RECYCLE_DAYS: Final = "recycle_days"
DEFAULT_RECYCLE_DAYS: Final = 30
MAX_RECYCLE_DAYS: Final = 365
# The bin keeps at most this many items, the oldest going first
MAX_ITEMS: Final = 5000
SAVE_DELAY: Final = 5

# Why an item could not be restored
FAIL_GONE: Final = "not_in_bin"
FAIL_TAKEN: Final = "already_registered"
FAIL_NO_ENTRY: Final = "no_config_entry"
FAIL_ERROR: Final = "error"


def _value(value: Any) -> Any:
    """An enum's value (disabled_by, hidden_by, entity_category), else the value."""
    return getattr(value, "value", value)


def _entity(entry: er.RegistryEntry) -> dict[str, Any]:
    return {
        "entity_id": entry.entity_id,
        "platform": entry.platform,
        "unique_id": str(entry.unique_id),
        "config_entry_id": entry.config_entry_id,
        "device_id": entry.device_id,
        "name": entry.name,
        "original_name": entry.original_name,
        "icon": entry.icon,
        "area_id": entry.area_id,
        "labels": sorted(entry.labels or ()),
        "aliases": sorted(a for a in (entry.aliases or ()) if isinstance(a, str)),
        "disabled_by": _value(entry.disabled_by),
        "hidden_by": _value(entry.hidden_by),
        "entity_category": _value(entry.entity_category),
        "has_entity_name": bool(entry.has_entity_name),
        "translation_key": entry.translation_key,
        "unit_of_measurement": entry.unit_of_measurement,
        "original_device_class": entry.original_device_class,
    }


def _entries(devices: dr.DeviceRegistry, device: Any) -> list[str]:
    """A device's config entries: its single `config_entry_id` since 2026.8 (`config_entries` is deprecated there),
    its `config_entries` set before; a sub-device's are its parent's."""
    full = full_device(devices, device)
    if full is None:
        return []
    if hasattr(full, "config_entry_id"):
        return [full.config_entry_id] if full.config_entry_id else []
    return sorted(full.config_entries)


def _device(devices: dr.DeviceRegistry, device: Any) -> dict[str, Any]:
    # A sub-device (2026.11) has no model, manufacturer or versions of its own: read from its parent
    def attr(name: str) -> Any:
        return device_attr(devices, device, name)

    return {
        "device_id": device.id,
        "config_entries": _entries(devices, device),
        "identifiers": sorted([list(i) for i in attr("identifiers") or ()], key=str),
        "connections": sorted([list(c) for c in attr("connections") or ()]),
        "manufacturer": attr("manufacturer"),
        "model": attr("model"),
        "name": getattr(device, "name", None),
        "name_by_user": getattr(device, "name_by_user", None),
        "sw_version": attr("sw_version"),
        "hw_version": attr("hw_version"),
        "area_id": getattr(device, "area_id", None),
        "labels": sorted(getattr(device, "labels", None) or ()),
        "disabled_by": _value(getattr(device, "disabled_by", None)),
    }


class RecycleBin:
    """The items removed by Cleanup, restorable until they expire."""

    def __init__(self, hass: HomeAssistant, days: int) -> None:
        self.hass = hass
        self.days = max(0, min(MAX_RECYCLE_DAYS, int(days)))
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.items: list[dict[str, Any]] = []

    @property
    def enabled(self) -> bool:
        return self.days > 0

    async def async_load(self) -> None:
        data = await self._store.async_load()
        items = data.get("items") if isinstance(data, dict) else None
        self.items = [i for i in items if isinstance(i, dict) and i.get("id")] if isinstance(items, list) else []
        self.async_expire()

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"items": self.items}, SAVE_DELAY)

    def _add(self, kind: str, name: str, data: dict[str, Any]) -> None:
        now = dt_util.utcnow()
        self.items.append(
            {
                "id": uuid.uuid4().hex,
                "kind": kind,
                "name": name,
                "removed_at": now.isoformat(),
                "expires_at": (now + timedelta(days=self.days)).isoformat(),
                **data,
            }
        )
        del self.items[:-MAX_ITEMS]

    @callback
    def async_keep_entities(self, entries: Iterable[er.RegistryEntry]) -> None:
        """Copy entities about to be removed (nothing when the bin is off)."""
        if not self.enabled:
            return
        for entry in entries:
            self._add("entity", entry.name or entry.original_name or entry.entity_id, {"entity": _entity(entry)})
        self._save()

    @callback
    def async_keep_device(self, device: dr.DeviceEntry, entities: Iterable[er.RegistryEntry]) -> None:
        """Copy a device about to be removed with its entities (nothing when the bin is off)."""
        if not self.enabled:
            return
        self._add(
            "device",
            getattr(device, "name_by_user", None) or getattr(device, "name", None) or device.id,
            {"device": _device(dr.async_get(self.hass), device), "entities": [_entity(e) for e in entities]},
        )
        self._save()

    @callback
    def async_expire(self) -> int:
        """Drop the items past their date (all of them once the bin is turned off); how many went."""
        now = dt_util.utcnow()
        kept = []
        for item in self.items:
            expires = dt_util.parse_datetime(str(item.get("expires_at") or ""))
            if self.enabled and expires is not None and expires > now:
                kept.append(item)
        gone = len(self.items) - len(kept)
        if gone:
            self.items = kept
            self._save()
        return gone

    @callback
    def async_forget(self, ids: Iterable[str] | None) -> int:
        """Empty these items for good (all of them with None, none with an empty list); how many went."""
        before = len(self.items)
        wanted = None if ids is None else set(ids)
        self.items = [] if wanted is None else [i for i in self.items if i["id"] not in wanted]
        if len(self.items) != before:
            self._save()
        return before - len(self.items)

    def as_list(self) -> list[dict[str, Any]]:
        """The items, the most recent first, for the panel."""
        rows = []
        for item in reversed(self.items):
            entity = item.get("entity") or {}
            device = item.get("device") or {}
            rows.append(
                {
                    "id": item["id"],
                    "kind": item["kind"],
                    "name": item["name"],
                    "entity_id": entity.get("entity_id"),
                    "platform": entity.get("platform"),
                    "entities": len(item.get("entities") or []),
                    "manufacturer": device.get("manufacturer"),
                    "model": device.get("model"),
                    "removed_at": item["removed_at"],
                    "expires_at": item["expires_at"],
                }
            )
        return rows

    @callback
    def _restore_entity(self, saved: dict[str, Any], device_id: str | None) -> str:
        """Put an entity back in the registry with its settings; its entity ID (another one if that one is taken)."""
        registry = er.async_get(self.hass)
        domain, object_id = saved["entity_id"].split(".", 1)
        if registry.async_get_entity_id(domain, saved["platform"], saved["unique_id"]) is not None:
            raise _RestoreError(FAIL_TAKEN)
        config_entry = (
            self.hass.config_entries.async_get_entry(saved["config_entry_id"]) if saved.get("config_entry_id") else None
        )
        devices = dr.async_get(self.hass)
        if device_id is not None and devices.async_get(device_id) is None:
            device_id = None
        entry = registry.async_get_or_create(
            domain,
            saved["platform"],
            saved["unique_id"],
            suggested_object_id=object_id,
            config_entry=config_entry,
            device_id=device_id,
            has_entity_name=saved.get("has_entity_name", False),
            original_name=saved.get("original_name"),
            translation_key=saved.get("translation_key"),
            unit_of_measurement=saved.get("unit_of_measurement"),
            original_device_class=saved.get("original_device_class"),
            entity_category=er.EntityCategory(saved["entity_category"]) if saved.get("entity_category") else None,
        )
        changes: dict[str, Any] = {
            "name": saved.get("name"),
            "icon": saved.get("icon"),
            "area_id": saved.get("area_id"),
            "labels": set(saved.get("labels") or ()),
            "aliases": set(saved.get("aliases") or ()),
            "disabled_by": er.RegistryEntryDisabler(saved["disabled_by"]) if saved.get("disabled_by") else None,
            "hidden_by": er.RegistryEntryHider(saved["hidden_by"]) if saved.get("hidden_by") else None,
        }
        # An area or a label removed since: left out
        if changes["area_id"] and ar.async_get(self.hass).async_get_area(changes["area_id"]) is None:
            changes["area_id"] = None
        labels = lr.async_get(self.hass)
        changes["labels"] = {label for label in changes["labels"] if labels.async_get_label(label) is not None}
        entry = registry.async_update_entity(entry.entity_id, **changes)
        return entry.entity_id

    @callback
    def _restore_device(self, saved: dict[str, Any]) -> str:
        """Put a device back on the first of its config entries that still exists; its device ID."""
        entries = [e for e in saved.get("config_entries") or [] if self.hass.config_entries.async_get_entry(e)]
        if not entries:
            raise _RestoreError(FAIL_NO_ENTRY)
        registry = dr.async_get(self.hass)
        device = registry.async_get_or_create(
            config_entry_id=entries[0],
            identifiers={tuple(i) for i in saved.get("identifiers") or []},
            connections={tuple(c) for c in saved.get("connections") or []},
            manufacturer=saved.get("manufacturer"),
            model=saved.get("model"),
            name=saved.get("name"),
            sw_version=saved.get("sw_version"),
            hw_version=saved.get("hw_version"),
        )
        for other in entries[1:]:
            # A device belongs to a single config entry since 2026.8: the first one is enough
            try:
                registry.async_update_device(device.id, add_config_entry_id=other)
            except (HomeAssistantError, ValueError):
                break
        area = saved.get("area_id")
        registry.async_update_device(
            device.id,
            name_by_user=saved.get("name_by_user"),
            area_id=area if area and ar.async_get(self.hass).async_get_area(area) else None,
            disabled_by=dr.DeviceEntryDisabler(saved["disabled_by"]) if saved.get("disabled_by") else None,
        )
        return device.id

    @callback
    def async_restore(self, ids: Iterable[str]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
        """Restore these items; the restored ones (with their new IDs) and why the others could not be."""
        by_id = {i["id"]: i for i in self.items}
        restored: list[dict[str, Any]] = []
        failed: list[dict[str, str]] = []
        done: set[str] = set()
        for item_id in dict.fromkeys(ids):
            item = by_id.get(item_id)
            if item is None:
                failed.append({"id": item_id, "reason": FAIL_GONE})
                continue
            try:
                if item["kind"] == "device":
                    device_id = self._restore_device(item["device"])
                    entities = []
                    for saved in item.get("entities") or []:
                        try:
                            entities.append(self._restore_entity(saved, device_id))
                        except _RestoreError:
                            continue
                    restored.append({"id": item_id, "device_id": device_id, "entities": entities})
                else:
                    saved = item["entity"]
                    entity_id = self._restore_entity(saved, saved.get("device_id"))
                    restored.append({"id": item_id, "entity_id": entity_id})
            except _RestoreError as err:
                failed.append({"id": item_id, "reason": err.reason})
                continue
            except (HomeAssistantError, ValueError, KeyError, TypeError, AttributeError) as err:
                _LOGGER.warning("Could not restore %s: %s", item.get("name"), err)
                failed.append({"id": item_id, "reason": FAIL_ERROR})
                continue
            done.add(item_id)
        if done:
            self.items = [i for i in self.items if i["id"] not in done]
            self._save()
            _LOGGER.info("Restored %d items from the recycle bin", len(done))
        return restored, failed


class _RestoreError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason

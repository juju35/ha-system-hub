"""What happens to a Cleanup finding over time (4.20.0): snoozed, excluded by a rule, new, back, cleared, notified.

A finding is a broken reference (`<item>|<reference>`) or a configuration check (`<source>|<code>|<target>`), the
keys Ignore already uses. Besides Ignore (for good):

- **Snooze** hides it for 1, 7 or 30 days, or until it changes: the finding's fingerprint (what it says: its
  suggestion, its path…) is kept, and it shows again once that differs.
- **Exclusion rules** hide every finding that matches: an item's label, a type of finding (`entity`, `attribute`…), or
  a source (`automation.test_*`, the item's ID or name, wildcards allowed).

Hidden findings are listed with why. The visible broken references and confirmed checks are followed in
`.storage/system_hub.cleanup_findings`: first seen, times it came back, cleared. At each scan, a finding that appears,
comes back or clears raises an alert (`cleanup_appeared`, `cleanup_returned`, `cleanup_cleared`), sent as Settings →
Notifications says; the first scan only records what is there.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import time
from typing import Any, Final

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations

from .. import alerts
from ..const import DOMAIN

CONF_SNOOZED: Final = "snoozed_references"
CONF_RULES: Final = "exclusion_rules"
RULE_TYPES: Final = ("label", "check", "source")
STORAGE_KEY: Final = "system_hub.cleanup_findings"
STORAGE_VERSION: Final = 1
STORE_KEY: Final = "system_hub_cleanup_findings"
NOTIFICATION_ID: Final = "system_hub_cleanup_findings"
# Names listed in a notification before "and N more"
NAMES: Final = 5
# A finding first seen less than this long ago is "new" in the list
NEW_SECONDS: Final = 86400


def fingerprint(row: dict[str, Any]) -> str:
    """What a finding says, short: a snooze "until it changes" ends when it differs."""
    return hashlib.sha1(json.dumps(row, sort_keys=True, default=str).encode(), usedforsecurity=False).hexdigest()[:12]


def snoozed(options: dict[str, Any]) -> dict[str, dict[str, Any]]:
    value = options.get(CONF_SNOOZED)
    return {str(k): v for k, v in value.items() if isinstance(v, dict)} if isinstance(value, dict) else {}


def rules(options: dict[str, Any]) -> list[dict[str, str]]:
    value = options.get(CONF_RULES)
    if not isinstance(value, list):
        return []
    return [
        {"type": r["type"], "value": str(r["value"])}
        for r in value
        if isinstance(r, dict) and r.get("type") in RULE_TYPES and str(r.get("value") or "").strip()
    ]


def labels_of(hass: HomeAssistant, entity_id: str) -> list[str]:
    """The names (and IDs) of an item's labels, for the label rules."""
    if not valid_entity_id(entity_id):
        return []
    entry = er.async_get(hass).async_get(entity_id)
    if entry is None:
        return []
    registry = lr.async_get(hass)
    found: list[str] = []
    for label_id in entry.labels:
        label = registry.async_get_label(label_id)
        found += [label_id, label.name] if label else [label_id]
    return found


def label_names(hass: HomeAssistant, entity_id: str) -> list[str]:
    """The names of an item's labels, as the panel offers them for a rule."""
    if not valid_entity_id(entity_id):
        return []
    entry = er.async_get(hass).async_get(entity_id)
    registry = lr.async_get(hass)
    labels = [registry.async_get_label(label_id) for label_id in (entry.labels if entry else ())]
    return sorted(label.name for label in labels if label)


class Matcher:
    """Why a finding is hidden: ignored, snoozed (until when), or the rule it matches; None when shown."""

    def __init__(self, hass: HomeAssistant, ignored: list[str], options: dict[str, Any]) -> None:
        self.hass = hass
        self.ignored = set(ignored)
        self.snoozed = snoozed(options)
        self.rules = rules(options)
        self.now = time.time()
        self._labels: dict[str, list[str]] = {}

    def _rule(self, item_id: str, name: str, what: str) -> dict[str, str] | None:
        for rule in self.rules:
            value = rule["value"].casefold()
            if rule["type"] == "check" and what.casefold() == value:
                return rule
            if rule["type"] == "source" and any(fnmatch.fnmatchcase(s.casefold(), value) for s in (item_id, name)):
                return rule
            if rule["type"] == "label":
                if item_id not in self._labels:
                    self._labels[item_id] = [label.casefold() for label in labels_of(self.hass, item_id)]
                if value in self._labels[item_id]:
                    return rule
        return None

    def why(self, key: str, item_id: str, name: str, what: str, print_: str) -> dict[str, Any] | None:
        if key in self.ignored:
            return {"reason": "ignored"}
        snooze = self.snoozed.get(key)
        if snooze is not None:
            until = snooze.get("until")
            if until is None and snooze.get("print") == print_:
                return {"reason": "snoozed", "until": None}
            if isinstance(until, (int, float)) and until > self.now:
                return {"reason": "snoozed", "until": until}
        rule = self._rule(item_id, name, what)
        if rule is not None:
            return {"reason": "rule", "rule": rule}
        return None


async def _store(hass: HomeAssistant) -> tuple[Store, dict[str, Any] | None]:
    store = hass.data.get(STORE_KEY)
    if store is None:
        store = hass.data[STORE_KEY] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    return store, await store.async_load()


async def async_follow(
    hass: HomeAssistant, findings: dict[str, str], hidden: set[str] | None = None
) -> dict[str, dict[str, Any]]:
    """The visible findings ({key: name}) recorded; their state (first seen, times back); alerts for what changed.

    A finding hidden on purpose (ignored, snoozed, excluded) is set aside without a "cleared" alert: once shown again,
    it is back.
    """
    hidden = hidden or set()
    store, data = await _store(hass)
    now = time.time()
    first_scan = data is None
    known: dict[str, dict[str, Any]] = dict((data or {}).get("findings") or {})
    appeared: list[str] = []
    returned: list[str] = []
    cleared: list[str] = []
    for key, name in findings.items():
        row = known.get(key)
        if row is None:
            known[key] = {"first": now, "times": 1, "gone": None, "name": name}
            appeared.append(name)
        elif row.get("gone") is not None:
            known[key] = {**row, "times": int(row.get("times") or 1) + 1, "gone": None, "name": name}
            returned.append(name)
    for key, row in known.items():
        if key not in findings and row.get("gone") is None:
            known[key] = {**row, "gone": now}
            if key not in hidden:
                cleared.append(str(row.get("name") or key))
    # Cleared long ago and never back: forgotten after 90 days
    known = {k: v for k, v in known.items() if v.get("gone") is None or now - v["gone"] < 90 * 86400}
    await store.async_save({"findings": known})
    if not first_scan:
        for kind, names in (
            ("cleanup_appeared", appeared),
            ("cleanup_returned", returned),
            ("cleanup_cleared", cleared),
        ):
            if names:
                await _async_alert(hass, kind, names)
    return {
        key: {"new": now - known[key]["first"] < NEW_SECONDS and not first_scan, "times": known[key]["times"]}
        for key in findings
    }


async def _async_alert(hass: HomeAssistant, kind: str, names: list[str]) -> None:
    strings = await async_get_translations(hass, hass.config.language, "common", [DOMAIN])
    prefix = f"component.{DOMAIN}.common.{kind}"
    shown = ", ".join(names[:NAMES]) + (f" (+{len(names) - NAMES})" if len(names) > NAMES else "")
    title = strings.get(f"{prefix}_title", "Cleanup")
    try:
        message = strings.get(prefix, "{n}: {names}").format(n=len(names), names=shown)
    except (KeyError, IndexError, ValueError):
        message = shown
    alerts.async_fire(hass, kind, title, message, count=len(names), names=names)
    if alerts.wants(hass, kind, alerts.PERSISTENT):
        persistent_notification.async_create(hass, message, title=title, notification_id=f"{NOTIFICATION_ID}_{kind}")

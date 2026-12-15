"""Synchronise actionable Cleanup findings with Home Assistant Repairs."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from ..const import DOMAIN

PREFIX = "cleanup_resource_"
CONFIG = "cleanup_configuration"


def sync_resources(hass: HomeAssistant, resources: list[dict[str, Any]]) -> None:
    active = set()
    for item in resources:
        if item["problem"] != "duplicate" or not item.get("removable") or not item.get("id"):
            continue
        issue_id = PREFIX + item["id"]
        active.add(issue_id)
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key="cleanup_resource",
            data={key: item[key] for key in ("id", "url", "of")},
            translation_placeholders={"url": item["url"].split("?")[0], "keep": item["of"].split("?")[0]},
        )
    for domain, issue_id in list(ir.async_get(hass).issues):
        if domain == DOMAIN and issue_id.startswith(PREFIX) and issue_id not in active:
            ir.async_delete_issue(hass, DOMAIN, issue_id)


def sync_checks(hass: HomeAssistant, findings: list[dict[str, Any]]) -> None:
    count = sum(row["confidence"] == "confirmed" for row in findings)
    if count:
        ir.async_create_issue(
            hass,
            DOMAIN,
            CONFIG,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=CONFIG,
            translation_placeholders={"count": str(count)},
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, CONFIG)

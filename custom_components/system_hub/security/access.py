"""Access review (Security → Accounts, 5.0.0): what opens the house to the outside, the riskiest first.

- **New address**: a session or a long-lived token last used from a public address its account never used before. The
  addresses are kept per account in `.storage/system_hub.access_seen`; the first review takes every address in use as
  known (nothing is new on the first day). **It's me** keeps an address as known.
- **Exposed entities**: what Assist and the cloud assistants may control, with the sensitive ones (locks, alarms,
  garage doors, gates, valves) named.
- **New mobile app**: a companion app registered in the last 7 days (it can notify and track the location of its
  phone).
- **Sign-in asked again**: an integration waiting for its credentials again (a re-authentication in progress).

Each session and token comes with what its revocation stops, so the panel can show it before asking: the client
signed out, or whatever uses the token losing its access, with when it was last used.
"""

from __future__ import annotations

import ipaddress
import time
from datetime import timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from ..const import DOMAIN

STORAGE_KEY: Final = f"{DOMAIN}.access_seen"
STORAGE_VERSION: Final = 1
NEW_APP: Final = timedelta(days=7)
SENSITIVE_DOMAINS: Final = ("lock", "alarm_control_panel", "valve")
SENSITIVE_COVERS: Final = ("garage", "gate", "door")
ASSISTANTS: Final = ("conversation", "cloud.alexa", "cloud.google_assistant")
DATA: Final = f"{DOMAIN}_access_seen"


def _public(ip: str | None) -> bool:
    """An address of the Internet: not local, nor a shared one (CGNAT, Tailscale: 100.64.0.0/10)."""
    try:
        address = ipaddress.ip_address(str(ip))
    except ValueError:
        return False
    mapped = getattr(address, "ipv4_mapped", None)
    return (mapped or address).is_global


class Seen:
    """The public addresses each account was used from."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.data: dict[str, list[str]] | None = None
        self.seeded = True

    async def load(self) -> dict[str, list[str]]:
        if self.data is None:
            stored = await self.store.async_load()
            self.seeded = stored is not None
            self.data = (stored or {}).get("users", {})
        return self.data

    def seed(self) -> None:
        """The first review is done: kept even with no address, so the next one compares."""
        assert self.data is not None
        self.seeded = True
        self.store.async_delay_save(lambda: {"users": self.data}, 1)

    def add(self, user_id: str, ip: str) -> None:
        assert self.data is not None
        known = self.data.setdefault(user_id, [])
        if ip not in known:
            known.append(ip)
            del known[:-200]
        self.seeded = True
        self.store.async_delay_save(lambda: {"users": self.data}, 1)


def _seen(hass: HomeAssistant) -> Seen:
    if DATA not in hass.data:
        hass.data[DATA] = Seen(hass)
    return hass.data[DATA]


def _exposed(hass: HomeAssistant) -> dict[str, Any] | None:
    try:
        from homeassistant.components.homeassistant.exposed_entities import (  # noqa: PLC0415
            async_should_expose,
        )
    except ImportError:
        return None
    by_assistant: dict[str, int] = {}
    sensitive: set[str] = set()
    for state in hass.states.async_all():
        for assistant in ASSISTANTS:
            if assistant != "conversation" and "cloud" not in hass.config.components:
                continue
            try:
                exposed = async_should_expose(hass, assistant, state.entity_id)
            except Exception:  # noqa: BLE001 - an assistant this Home Assistant doesn't know
                continue
            if not exposed:
                continue
            by_assistant[assistant] = by_assistant.get(assistant, 0) + 1
            if state.domain in SENSITIVE_DOMAINS or (
                state.domain == "cover" and state.attributes.get("device_class") in SENSITIVE_COVERS
            ):
                sensitive.add(state.entity_id)
    return {"by_assistant": by_assistant, "sensitive": sorted(sensitive)}


async def async_review(hass: HomeAssistant) -> dict[str, Any]:
    """The access review, the riskiest first, and the effect of revoking each session and token."""
    from homeassistant.auth.models import TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN, TOKEN_TYPE_NORMAL  # noqa: PLC0415

    seen = _seen(hass)
    known = await seen.load()
    first = not seen.seeded
    items: list[dict[str, Any]] = []
    effects: dict[str, dict[str, Any]] = {}
    for user in await hass.auth.async_get_users():
        if user.system_generated:
            continue
        mine = set(known.get(user.id, []))
        for token in user.refresh_tokens.values():
            if token.token_type not in (TOKEN_TYPE_NORMAL, TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN):
                continue
            last = token.last_used_at.timestamp() if token.last_used_at else None
            long_lived = token.token_type == TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN
            effects[token.id] = {
                "kind": "token" if long_lived else "session",
                "name": token.client_name if long_lived else str(token.client_id or "?"),
                "user": user.name or "?",
                "last_used": last,
            }
            ip = token.last_used_ip
            if not _public(ip):
                continue
            if first:
                seen.add(user.id, str(ip))
            elif ip not in mine:
                items.append(
                    {
                        "kind": "new_ip",
                        "level": "bad",
                        "user": user.name or "?",
                        "user_id": user.id,
                        "ip": ip,
                        "token_id": token.id,
                        "client": effects[token.id]["name"],
                        "last_used": last,
                    }
                )
    exposed = _exposed(hass)
    if exposed and exposed["by_assistant"]:
        items.append(
            {
                "kind": "exposed",
                "level": "warn" if exposed["sensitive"] else "info",
                "count": max(exposed["by_assistant"].values()),
                "by_assistant": exposed["by_assistant"],
                "sensitive": exposed["sensitive"],
            }
        )
    now = dt_util.utcnow()
    users = {u.id: u.name for u in await hass.auth.async_get_users()}
    for entry in hass.config_entries.async_entries("mobile_app"):
        created = getattr(entry, "created_at", None)
        if created and now - created < NEW_APP:
            items.append(
                {
                    "kind": "new_app",
                    "level": "warn",
                    "name": entry.title,
                    "user": users.get(entry.data.get("user_id"), "?"),
                    "created": created.timestamp(),
                    "entry_id": entry.entry_id,
                }
            )
    for flow in hass.config_entries.flow.async_progress():
        if (flow.get("context") or {}).get("source") != "reauth":
            continue
        entry = hass.config_entries.async_get_entry((flow.get("context") or {}).get("entry_id", ""))
        items.append(
            {
                "kind": "reauth",
                "level": "info",
                "name": entry.title if entry else flow.get("handler", "?"),
                "domain": flow.get("handler"),
            }
        )
    if first:
        seen.seed()
    rank = {"bad": 0, "warn": 1, "info": 2}
    items.sort(key=lambda i: rank[i["level"]])
    return {"items": items, "effects": effects, "checked": time.time(), "first": first}


async def async_known(hass: HomeAssistant, user_id: str, ip: str) -> None:
    """An address kept as known for an account (It's me)."""
    seen = _seen(hass)
    await seen.load()
    seen.add(user_id, ip)

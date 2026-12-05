"""Breaking changes of a Home Assistant release that concern this instance.

Home Assistant's release notes (the blog post the Core update links to) list the backward-incompatible changes in a
section of their own, one folded block per integration, each linking to the integration's page
(/integrations/<domain>). The blocks whose integration is set up here are the ones that concern this instance; the
others are only counted. The post is read once per version, when the Updates tab asks for it.
"""

from __future__ import annotations

import html
import logging
import re
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.loader import async_get_integrations

_LOGGER = logging.getLogger(__name__)

# Read from the release notes' site only: the Core update's release_url, nothing else
ALLOWED_URL: Final = re.compile(r"^https://(www\.|rc\.)?home-assistant\.io/")
CACHE_KEY: Final = "system_hub_breaking_changes"
TIMEOUT: Final = 20
# The section of the post and its blocks
SECTION: Final = re.compile(
    r"<h2[^>]*id=\"backward-incompatible-changes\"[^>]*>.*?</h2>(.*?)(?=<h2[\s>]|$)", re.DOTALL | re.IGNORECASE
)
BLOCK: Final = re.compile(r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>(.*?)</details>", re.DOTALL | re.IGNORECASE)
DOMAIN_LINK: Final = re.compile(r"/integrations/([a-z0-9_]+)/?[\"'#)]")
TAG: Final = re.compile(r"<[^>]+>")
SUMMARY_LENGTH: Final = 220


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(TAG.sub(" ", fragment))).strip()


def _summary(body: str) -> str:
    """The start of a block in plain text, without its credits line ((@author - #123) (documentation))."""
    text = _text(re.sub(r"\(\[?@.*$", "", body, flags=re.DOTALL))
    text = re.sub(r"\(\s*@[^)]*\)|\(\s*documentation\s*\)", "", text).strip()
    return text if len(text) <= SUMMARY_LENGTH else f"{text[: SUMMARY_LENGTH - 1].rstrip()}…"


def parse(page: str) -> list[dict[str, Any]]:
    """The blocks of the backward-incompatible changes: the integration's name, its domains, the start of the text."""
    section = SECTION.search(page)
    if section is None:
        return []
    blocks = []
    for title, body in BLOCK.findall(section.group(1)):
        domains = sorted(set(DOMAIN_LINK.findall(f"{title}{body}")))
        blocks.append({"name": _text(title), "domains": domains, "summary": _summary(body)})
    return blocks


def _normalize(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


async def _installed(hass: HomeAssistant) -> dict[str, str]:
    """The integrations set up here: their domain by their name and by their domain, normalized."""
    domains = {c for c in hass.config.components if "." not in c}
    integrations = await async_get_integrations(hass, domains)
    names: dict[str, str] = {}
    for domain, integration in integrations.items():
        names[_normalize(domain)] = domain
        if not isinstance(integration, Exception):
            names[_normalize(integration.name)] = domain
    return names


def relevant(blocks: list[dict[str, Any]], installed: dict[str, str]) -> list[dict[str, Any]]:
    """The blocks whose integration is set up here (by the domain it links to, else by its name)."""
    found = []
    domains = set(installed.values())
    for block in blocks:
        domain = next((d for d in block["domains"] if d in domains), None) or installed.get(_normalize(block["name"]))
        if domain:
            found.append({**block, "domain": domain})
    return found


async def async_breaking_changes(hass: HomeAssistant, version: str, url: str) -> dict[str, Any]:
    """The breaking changes of a release that concern this instance, read once per version."""
    cache = hass.data.setdefault(CACHE_KEY, {})
    if not ALLOWED_URL.match(url or ""):
        return {"version": version, "url": url, "relevant": [], "others": 0, "error": "no_release_notes"}
    if (key := f"{version}@{url}") not in cache:
        try:
            session = async_get_clientsession(hass)
            async with session.get(url, timeout=TIMEOUT) as response:
                response.raise_for_status()
                page = await response.text()
        except Exception as err:  # noqa: BLE001 - shown in the tab, read again on the next ask
            _LOGGER.debug("Could not read the release notes %s: %s", url, err)
            return {"version": version, "url": url, "relevant": [], "others": 0, "error": "unreachable"}
        cache[key] = parse(page)
    blocks = cache[key]
    found = relevant(blocks, await _installed(hass))
    return {"version": version, "url": url, "relevant": found, "others": len(blocks) - len(found), "error": None}

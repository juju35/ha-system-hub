"""Device documentation for House: notes, photos, uploaded files, links, manual archiving, and AI lookup."""

from __future__ import annotations

import asyncio
import contextlib
import html as htmllib
import ipaddress
import json
import logging
import re
import secrets
import socket
import time
from datetime import timedelta
from pathlib import Path
from typing import Any, Final
from urllib.parse import quote, unquote, urljoin, urlparse

import voluptuous as vol
from aiohttp import ClientError, ClientSession, ClientTimeout, TCPConnector, web
from aiohttp.abc import AbstractResolver
from aiohttp.resolver import ThreadedResolver
from homeassistant.components import websocket_api
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.const import EVENT_HOMEASSISTANT_CLOSE
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import house
from .const import DOMAIN
from .git_sync.const import CONF_AI_TASK_ENTITY
from .registry_compat import device_attr

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION: Final = 1
STORAGE_KEY: Final = f"{DOMAIN}_house_docs"
MAX_PHOTO_BYTES: Final = 12 * 1024 * 1024
MAX_DOC_BYTES: Final = 25 * 1024 * 1024
MAX_DOCS_PER_DEVICE: Final = 20
AI_MIN_GAP: Final = 4.5
AI_LAST_KEY: Final = f"{DOMAIN}_house_ai_last"
USER_AGENT: Final = "HomeAssistant-SystemHub"

_QUOTA_HINTS: Final = (
    "quota",
    "429",
    "resource_exhausted",
    "resource exhausted",
    "rate limit",
    "rate_limit",
    "too many requests",
    "billing",
    "insufficient",
)
_SHOP_HOSTS: Final = (
    "amazon",
    "ebay",
    "aliexpress",
    "alibaba",
    "idealo",
    "pinterest",
    "wikipedia",
    "wikimedia",
    "google",
    "bing",
    "shutterstock",
    "getty",
    "alamy",
    "etsy",
    "facebook",
    "instagram",
    "geizhals",
    "otto.",
    "conrad",
    "reichelt",
    "mediamarkt",
    "saturn.",
    "bol.com",
    "walmart",
)
_GENERIC_IMG_WORDS: Final = (
    "logo",
    "banner",
    "hero",
    "placeholder",
    "default",
    "favicon",
    "icon",
    "share",
    "general",
    "social",
    "opengraph",
)


def _safe_part(text: str, limit: int = 60) -> str:
    return "".join(ch for ch in text if ch.isalnum() or ch in "._- ").strip(" .")[:limit]


def _is_image(data: bytes) -> bool:
    return (
        data[:3] == b"\xff\xd8\xff"
        or data[:8] == b"\x89PNG\r\n\x1a\n"
        or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    )


def _photo_ext(data: bytes) -> str:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return "jpg"


def _doc_ext(name: str, data: bytes) -> str:
    if name.lower().endswith(".pdf") and data.startswith(b"%PDF"):
        return "pdf"
    ext = "".join(ch for ch in (name.rsplit(".", 1)[-1] if "." in name else "").lower() if ch.isalnum())[:8]
    return ext if ext and ext != "pdf" else "bin"


def _http_url_ok(url: str) -> bool:
    parts = urlparse(url)
    return parts.scheme in ("http", "https") and bool(parts.hostname) and len(url) <= 2000


def _public_ip(value: str) -> bool:
    """An address of the Internet: not local, private, shared (CGNAT, Tailscale), reserved nor multicast."""
    try:
        addr = ipaddress.ip_address(value.split("%", 1)[0])
    except ValueError:
        return False
    return addr.is_global and not (addr.is_multicast or addr.is_reserved)


async def _is_public_host(hass: HomeAssistant, host: str) -> bool:
    """Only public addresses may be fetched (no localhost, LAN, link-local or shared address)."""
    try:
        infos = await hass.loop.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError:
        return False
    return bool(infos) and all(_public_ip(info[4][0]) for info in infos)


class _PublicResolver(AbstractResolver):
    """Resolves at the very moment of connecting and refuses a host with any non-public address: a name that
    answered a public address to the check, then a private one (DNS rebinding), can't reach the local network."""

    def __init__(self) -> None:
        self._inner = ThreadedResolver()

    async def resolve(self, host: str, port: int = 0, family: socket.AddressFamily = socket.AF_INET) -> list[Any]:
        found = await self._inner.resolve(host, port, family)
        if not found or not all(_public_ip(item["host"]) for item in found):
            raise OSError(f"{host}: not a public address")
        return found

    async def close(self) -> None:
        await self._inner.close()


DATA_PUBLIC_SESSION: Final = f"{DOMAIN}_public_session"


def _public_session(hass: HomeAssistant) -> ClientSession:
    """The session of the downloads from the Internet, its connections checked by _PublicResolver."""
    session = hass.data.get(DATA_PUBLIC_SESSION)
    if session is None or session.closed:
        from homeassistant.util.ssl import client_context  # noqa: PLC0415

        session = ClientSession(connector=TCPConnector(resolver=_PublicResolver(), ssl=client_context()))
        hass.data[DATA_PUBLIC_SESSION] = session

        async def _close(_event: Event) -> None:
            await session.close()

        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_CLOSE, _close)
    return session


async def _read_limited(resp: Any, limit: int) -> bytes:
    data = bytearray()
    async for chunk in resp.content.iter_chunked(65536):
        data.extend(chunk)
        if len(data) > limit:
            raise ValueError("File too large")
    return bytes(data)


async def _fetch_public(
    hass: HomeAssistant,
    url: str,
    *,
    max_bytes: int = MAX_DOC_BYTES,
    timeout: int = 25,
    head_only: int | None = None,
) -> tuple[str, str, bytes]:
    """Fetch a public HTTP(S) resource, validating every redirect hop against SSRF (and again when connecting)."""
    session = _public_session(hass)
    current = url
    for _ in range(5):
        if not _http_url_ok(current) or not await _is_public_host(hass, urlparse(current).hostname or ""):
            raise ValueError("Only public http(s) addresses are allowed")
        async with session.get(
            current,
            allow_redirects=False,
            timeout=ClientTimeout(total=timeout),
            headers={"User-Agent": USER_AGENT},
        ) as resp:
            if resp.status in (301, 302, 303, 307, 308) and resp.headers.get("Location"):
                current = urljoin(current, resp.headers["Location"])
                continue
            if resp.status != 200:
                raise ValueError(f"HTTP {resp.status}")
            ctype = resp.headers.get("Content-Type", "").lower()
            if head_only is not None:
                return current, ctype, await resp.content.read(head_only)
            return current, ctype, await _read_limited(resp, max_bytes)
    raise ValueError("Too many redirects")


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def _heads_name(text: str, key: str) -> bool:
    heads = re.findall(
        r"<title[^>]*>(.*?)</title>|<h1[^>]*>(.*?)</h1>|property=[\"']og:title[\"'][^>]*content=[\"']([^\"']*)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    return bool(key) and any(key in _norm(re.sub(r"<[^>]+>", "", part)) for group in heads for part in group if part)


def _generic_image(url: str) -> bool:
    low = url.lower()
    return any(word in low for word in _GENERIC_IMG_WORDS)


def _manufacturer_image_ok(image_url: str, domain: str, maker: str, manual_url: str | None) -> bool:
    if _generic_image(image_url):
        return False
    host = (urlparse(image_url).hostname or "").lower()
    dom = domain.lower().replace("https://", "").replace("http://", "").split("/")[0].removeprefix("www.").strip()
    if not host or not dom or "." not in dom or any(shop in host for shop in _SHOP_HOSTS):
        return False
    if not (host == dom or host.endswith("." + dom)):
        return False
    tokens = [tok for tok in re.split(r"[^a-z0-9]+", maker.lower()) if len(tok) >= 2]
    manual_host = (urlparse(manual_url).hostname or "").lower() if manual_url else ""
    return any(tok in dom for tok in tokens) or (
        bool(manual_host) and (manual_host == dom or manual_host.endswith("." + dom))
    )


class HouseDocsManager:
    """Manages persistent device notes, photos, documents, manuals, and IP overrides."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._signed: dict[tuple[str, str | None], tuple[float, str]] = {}
        self.data: dict[str, Any] = {
            "notes": {},
            "photos": {},
            "manuals": {},
            "ai_cache": {},
            "manual_files": {},
            "last_ip": {},
            "manual_ip": {},
            "ai_task": None,
        }
        self.docs_dir = Path(hass.config.path(DOMAIN, "devices"))
        self.archive_dir = self.docs_dir / "_archive"

    async def async_load(self) -> None:
        stored = await self.store.async_load()
        if isinstance(stored, dict):
            for key in ("notes", "photos", "manuals", "ai_cache", "manual_files", "last_ip", "manual_ip"):
                if isinstance(stored.get(key), dict):
                    self.data[key] = stored[key]
            if isinstance(stored.get("ai_task"), str) or stored.get("ai_task") is None:
                self.data["ai_task"] = stored.get("ai_task")
        await self._ensure_loaded_extras()

    async def _ensure_loaded_extras(self) -> None:
        return None

    @callback
    def save(self) -> None:
        self.store.async_delay_save(lambda: self.data, 1)

    def preferred_ids(self) -> set[str]:
        return set(self.data["notes"]) | set(self.data["photos"]) | set(self.data["manuals"])

    def apply_ip_overrides(self, devices: list[dict[str, Any]]) -> None:
        """Apply manual IP overrides and remember/restore last known IP addresses."""
        known = self.data.setdefault("last_ip", {})
        manual = self.data.setdefault("manual_ip", {})
        changed = False
        for dev in devices:
            dev_id = dev["id"]
            if manual.get(dev_id) and not dev.get("ip"):
                val = manual[dev_id]
                dev["ip"] = val["ip"] if isinstance(val, dict) else val
                dev["ip_manual"] = True
                dev["ip_suggest"] = []
                continue
            if dev.get("ip"):
                if known.get(dev_id) != dev["ip"]:
                    known[dev_id] = dev["ip"]
                    changed = True
            elif known.get(dev_id):
                dev["ip"] = known[dev_id]
                dev["ip_stale"] = True
        if changed:
            self.save()

    def ai_entities(self) -> list[dict[str, str]]:
        out = []
        for entity_id in sorted(self.hass.states.async_entity_ids("ai_task")):
            state = self.hass.states.get(entity_id)
            out.append({"entity_id": entity_id, "name": state.name if state else entity_id})
        return out

    def resolve_ai_entity(self, requested: str | None = None) -> str | None:
        if not self.hass.services.has_service("ai_task", "generate_data"):
            return None
        candidates = [requested, self.data.get("ai_task")]
        for entry in self.hass.config_entries.async_entries(DOMAIN):
            git_opts = entry.options.get("git_sync")
            if isinstance(git_opts, dict):
                candidates.append(git_opts.get(CONF_AI_TASK_ENTITY))
        for cand in candidates:
            if cand and self.hass.states.get(cand) is not None:
                return str(cand)
        all_ai = self.hass.states.async_entity_ids("ai_task")
        return min(all_ai) if all_ai else None

    def _signed_url(self, path: str, refresh_token_id: str | None, now: float) -> str:
        key = (path, refresh_token_id)
        cached = self._signed.get(key)
        if cached is None or now - cached[0] > 600:
            url = async_sign_path(self.hass, path, timedelta(hours=1), refresh_token_id=refresh_token_id)
            cached = (now, url)
            self._signed[key] = cached
            if len(self._signed) > 5000:
                self._signed.clear()
        return cached[1]

    def payload(self, refresh_token_id: str | None = None) -> dict[str, Any]:
        now = time.monotonic()
        photos: dict[str, list[dict[str, Any]]] = {}
        for device_id, items in self.data["photos"].items():
            photos[device_id] = [
                {**item, "url": self._signed_url(f"/api/{DOMAIN}/house_photo/{item['id']}", refresh_token_id, now)}
                for item in items
            ]
        manuals: dict[str, dict[str, Any]] = {}
        for device_id, entry in self.data["manuals"].items():
            manuals[device_id] = {
                "link": entry.get("link"),
                "ai": bool(entry.get("ai")),
                "pdf": entry.get("pdf"),
                "name": entry.get("name"),
                "archived": entry.get("archived"),
                "hint": entry.get("hint") or "",
                "links": [
                    {"id": lnk["id"], "url": lnk["url"], "title": lnk.get("title") or "", "ai": bool(lnk.get("ai"))}
                    for lnk in entry.get("links", [])
                ],
                "docs": [
                    {
                        "id": doc["id"],
                        "name": doc.get("name"),
                        "ext": doc.get("ext", "pdf"),
                        "ts": doc.get("ts"),
                        "url": self._signed_url(f"/api/{DOMAIN}/house_doc/{doc['id']}", refresh_token_id, now),
                    }
                    for doc in entry.get("docs", [])
                ],
                "file": (
                    self._signed_url(f"/api/{DOMAIN}/house_doc/{entry['file']}", refresh_token_id, now)
                    if entry.get("file")
                    else None
                ),
            }
        ai_entity = self.resolve_ai_entity()
        return {
            "notes": self.data["notes"],
            "photos": photos,
            "manuals": manuals,
            "ai": ai_entity is not None,
            "ai_task": ai_entity,
            "ai_entities": self.ai_entities(),
        }

    def _device_meta(self, device_id: str) -> tuple[str, str]:
        dev = dr.async_get(self.hass).async_get(device_id)
        if dev is None:
            return "Other", "device"
        name = _safe_part(dev.name_by_user or dev.name or device_id, 60) or "device"
        entry_id = (
            dev.config_entry_id if getattr(dev, "config_entry_id", None) else next(iter(dev.config_entries), None)
        )
        entry = self.hass.config_entries.async_get_entry(entry_id) if entry_id else None
        group = _safe_part((entry.domain if entry else "Other").replace("_", " ").title(), 40) or "Other"
        return group, name

    def _device_paths(self, device_id: str) -> list[str]:
        paths = [item["path"] for item in self.data["photos"].get(device_id, []) if item.get("path")]
        paths += [doc["path"] for doc in self.data["manuals"].get(device_id, {}).get("docs", []) if doc.get("path")]
        return paths

    def _device_folder(self, device_id: str) -> str:
        for rel in self._device_paths(device_id):
            parts = rel.split("/")
            return "/".join(parts[:2]) if len(parts) >= 3 else parts[0]
        group, name = self._device_meta(device_id)
        taken = {
            ("/".join(rel.split("/")[:2]) if len(rel.split("/")) >= 3 else rel.split("/")[0]).lower()
            for other in set(self.data["photos"]) | set(self.data["manuals"])
            if other != device_id
            for rel in self._device_paths(other)
        }
        candidate, n = f"{group}/{name}", 1
        while candidate.lower() in taken:
            n += 1
            candidate = f"{group}/{name} ({n})"
        return candidate

    def store_file(self, device_id: str, filename: str, data: bytes) -> str:
        folder = self._device_folder(device_id)
        directory = self.docs_dir / folder
        directory.mkdir(parents=True, exist_ok=True)
        name = _safe_part(filename, 80) or "document"
        stem, dot, ext = name.rpartition(".")
        if not dot or not stem:
            stem, ext = name, ""
        target, n = directory / name, 1
        while target.exists():
            n += 1
            target = directory / (f"{stem} ({n}).{ext}" if ext else f"{stem} ({n})")
        target.write_bytes(data)
        return f"{folder}/{target.name}"

    def resolve_path(self, rel: str | None, fallback_id: str, ext: str = "pdf") -> Path:
        if rel:
            root = self.docs_dir.resolve()
            path = (self.docs_dir / rel).resolve()
            if root in path.parents:
                return path
        return self.archive_dir / f"{fallback_id}.{'pdf' if ext == 'pdf' else 'bin'}"

    def remove_stored(self, path: Path) -> None:
        path.unlink(missing_ok=True)
        parent = path.parent
        with contextlib.suppress(OSError):
            while parent != self.docs_dir and self.docs_dir in parent.parents:
                parent.rmdir()
                parent = parent.parent


def get_manager(hass: HomeAssistant) -> HouseDocsManager:
    """Return the active HouseDocsManager (creating one on demand if needed)."""
    data = hass.data.setdefault(DOMAIN, {})
    manager = data.get("house_docs")
    if manager is None:
        manager = HouseDocsManager(hass)
        data["house_docs"] = manager
    return manager


async def async_setup_house_docs(hass: HomeAssistant) -> HouseDocsManager:
    """Load persisted device documentation at integration setup."""
    manager = get_manager(hass)
    await manager.async_load()
    return manager


async def async_unload_house_docs(hass: HomeAssistant) -> None:
    """Flush pending saves on unload."""
    manager: HouseDocsManager | None = hass.data.get(DOMAIN, {}).pop("house_docs", None)
    if manager is not None:
        await manager.store.async_save(manager.data)


async def _verify_manual_url(hass: HomeAssistant, url: str) -> str | None:
    try:
        _, ctype, head = await _fetch_public(hass, url, head_only=1024)
    except (TimeoutError, ValueError, OSError, ClientError):
        return None
    if head.startswith(b"%PDF"):
        return "pdf"
    return "page" if "html" in ctype else None


async def _download_pdf(hass: HomeAssistant, url: str) -> bytes:
    _, _, data = await _fetch_public(hass, url, max_bytes=MAX_DOC_BYTES, timeout=60)
    if not data.startswith(b"%PDF"):
        raise ValueError("Not a PDF file")
    return data


async def _download_image(hass: HomeAssistant, url: str) -> bytes | None:
    try:
        _, _, data = await _fetch_public(hass, url, max_bytes=MAX_PHOTO_BYTES, timeout=40)
    except (TimeoutError, ValueError, OSError, ClientError):
        return None
    return data if _is_image(data) else None


async def _fetch_html(hass: HomeAssistant, url: str) -> tuple[str, str] | None:
    try:
        final_url, ctype, raw = await _fetch_public(hass, url, max_bytes=2 * 1024 * 1024, timeout=25)
    except (TimeoutError, ValueError, OSError, ClientError):
        return None
    if "html" not in ctype:
        return None
    return final_url, raw.decode("utf-8", errors="ignore")


async def _page_image(hass: HomeAssistant, page_url: str, maker: str, model: str = "") -> str | None:
    got = await _fetch_html(hass, page_url)
    if not got:
        return None
    url, text = got
    if model and not _heads_name(text, _norm(model)):
        return None
    page_host = (urlparse(url).hostname or "").lower()
    base = ".".join(page_host.split(".")[-2:])
    tokens = [tok for tok in re.split(r"[^a-z0-9]+", maker.lower()) if len(tok) >= 3]
    found: list[str] = []
    for tag in re.findall(r"<meta[^>]+>|<link[^>]+>", text, re.IGNORECASE):
        low = tag.lower()
        if not any(
            k in low
            for k in (
                'property="og:image"',
                "property='og:image'",
                'name="twitter:image"',
                "name='twitter:image'",
                'rel="image_src"',
                "rel='image_src'",
            )
        ):
            continue
        if match := re.search(r"(?:content|href)=[\"']([^\"']+)[\"']", tag, re.IGNORECASE):
            found.append(urljoin(url, match.group(1).replace("&amp;", "&")))
    for link in found:
        host = (urlparse(link).hostname or "").lower()
        if not host or any(shop in host for shop in _SHOP_HOSTS) or _generic_image(link):
            continue
        if host.endswith(base) or any(tok in host for tok in tokens):
            return link
    return None


async def _find_pdf_on_page(hass: HomeAssistant, page_url: str, model: str) -> str | None:
    got = await _fetch_html(hass, page_url)
    if not got:
        return None
    url, text = got
    seen: list[str] = []
    for match in re.finditer(r"href=[\"']([^\"'#]+?\.pdf[^\"']*)[\"']", text, re.IGNORECASE):
        link = urljoin(url, match.group(1))
        if link not in seen:
            seen.append(link)
    key = _norm(model)
    words = ("manual", "anleitung", "handbuch", "guide", "instruction", "bedien", "user", "_um", "bda")
    bad = ("_ce_", "/ce/", "datenblatt", "datasheet", "/pdb/", "produktdatenblatt", "quick", "declaration", "konformit")

    def name_of(link: str) -> str:
        return urlparse(link).path.rsplit("/", 1)[-1]

    def score(link: str) -> int:
        low = link.lower()
        return sum(word in low for word in words) * 2 - sum(word in low for word in bad) * 3

    exact = sorted(
        (link for link in seen if key and len(key) >= 3 and key in _norm(name_of(link))),
        key=lambda link: (-score(link), len(name_of(link))),
    )
    for link in exact[:6]:
        if await _verify_manual_url(hass, link) == "pdf":
            return link
    guesses: list[str] = []
    for link in sorted(seen, key=lambda item: -score(item)):
        name = name_of(link)
        match = re.match(r"([A-Za-z0-9\-]{3,}?)(_[^/]*\.pdf)$", name, re.IGNORECASE)
        if (
            not match
            or _norm(match.group(1)) == key
            or score(link) < 2
            or model[:3].lower() != match.group(1)[:3].lower()
        ):
            continue
        guess = link[: len(link) - len(name)] + model + match.group(2)
        if guess not in guesses:
            guesses.append(guess)
    for guess in guesses[:8]:
        if await _verify_manual_url(hass, guess) == "pdf":
            return guess
    return None


async def _page_is_about(hass: HomeAssistant, url: str, model: str, maker: str = "") -> bool:
    got = await _fetch_html(hass, url)
    key = _norm(model)
    if not got or len(key) < 3:
        return False
    if _heads_name(got[1], key):
        return True
    host = (urlparse(got[0]).hostname or "").lower()
    path = (urlparse(got[0]).path + "?" + (urlparse(got[0]).query or "")).lower()
    generic = any(word in path for word in ("download", "support", "service", "search", "suche", "?q="))
    tokens = [tok for tok in re.split(r"[^a-z0-9]+", maker.lower()) if len(tok) >= 3]
    distinctive = len(key) >= 6 or any(ch.isdigit() for ch in key)
    if distinctive:
        return False
    at_root = urlparse(got[0]).path.strip("/") == ""
    docs_site = host.split(".")[0] in ("docs", "doc", "kb", "kno", "wiki", "help", "manual", "manuals", "documentation")
    return (
        not generic
        and (not at_root or docs_site)
        and any(tok in host for tok in tokens)
        and any(_heads_name(got[1], tok) for tok in tokens)
    )


async def _resolve_manual(
    hass: HomeAssistant, urls: list[str], model: str, maker: str = ""
) -> tuple[str | None, str | None, str | None]:
    fallback: str | None = None
    for url in urls:
        try:
            kind = await _verify_manual_url(hass, url)
            if kind == "pdf":
                return url, "pdf", None
            if kind == "page":
                if pdf := await _find_pdf_on_page(hass, url, model):
                    return pdf, "pdf", url
                if not fallback and await _page_is_about(hass, url, model, maker):
                    fallback = url
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Manual candidate %s failed: %s", url, err)
    return (fallback, "page", None) if fallback else (None, None, None)


async def _probe_local(hass: HomeAssistant, ip: str) -> str:
    """Read basic product identification from a local device web page (private IP only)."""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return ""
    if not (addr.is_private or addr.is_link_local) or addr.is_loopback:
        return ""
    session = async_get_clientsession(hass)
    parts: list[str] = []

    async def get(path: str, json_wanted: bool = False) -> str | None:
        url = f"http://{ip}{path}"
        for _ in range(3):
            try:
                async with session.get(
                    url,
                    allow_redirects=False,
                    timeout=ClientTimeout(total=6),
                    headers={"User-Agent": USER_AGENT},
                ) as resp:
                    if resp.status in (301, 302, 303, 307, 308) and resp.headers.get("Location"):
                        nxt = urljoin(url, resp.headers["Location"])
                        if urlparse(nxt).hostname != ip:
                            return None
                        url = nxt
                        continue
                    if resp.status != 200:
                        return None
                    ctype = resp.headers.get("Content-Type", "").lower()
                    if json_wanted != ("json" in ctype):
                        return None
                    return (await _read_limited(resp, 128 * 1024)).decode("utf-8", errors="ignore")
            except (TimeoutError, ValueError, OSError, ClientError):
                return None
        return None

    if text := await get("/"):
        title = re.search(r"<title[^>]*>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
        if title and title.group(1).strip():
            parts.append("title: " + htmllib.unescape(re.sub(r"\s+", " ", title.group(1)).strip())[:100])
        heads = [
            htmllib.unescape(re.sub(r"<[^>]+>", "", h)).strip()
            for h in re.findall(r"<h[1-2][^>]*>(.*?)</h[1-2]>", text, re.IGNORECASE | re.DOTALL)
        ]
        heads = [
            re.sub(r"\s+", " ", h)[:80]
            for h in heads
            if h and not re.fullmatch(r"\d+|not found|unauthorized", h.strip(), re.IGNORECASE)
        ][:3]
        if heads:
            parts.append("headings: " + " / ".join(heads))
    for path in ("/shelly", "/json/info"):
        if not (raw := await get(path, True)):
            continue
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        if isinstance(data, dict):
            keep = {
                k: str(v)[:40]
                for k, v in data.items()
                if k in ("type", "model", "app", "gen", "brand", "product", "fw", "ver", "arch")
                and isinstance(v, (str, int))
            }
            if keep:
                parts.append(path + ": " + ", ".join(f"{k}={v}" for k, v in keep.items()))
    return "; ".join(parts)[:400]


async def _ai_find(
    hass: HomeAssistant,
    entity: str,
    maker: str,
    model: str,
    want_image: bool,
    avoid: list[str] | None = None,
    by_name: bool = False,
    hint: str = "",
    local: str = "",
) -> tuple[list[str], str | None, str | None, str | None, str]:
    instructions = (
        "You are a research assistant for smart-home device documentation. "
        + (
            f"Device: network client without a known model, hostname '{model}'. "
            "Work out which product this is and set product_name; leave empty if uncertain. "
            if by_name
            else f"Device: manufacturer '{maker}', model '{model}'. "
        )
        + "List up to 5 official manual URLs, best first: 1. direct PDF from the manufacturer's site; "
        "2. official product page; 3. official documentation page. "
        + f"Prefer language '{hass.config.language}' if offered, else English. "
    )
    if hint:
        instructions += f"Owner note (information only): '{hint}'. "
    if local:
        instructions += f"Local device page summary: '{local}'. "
    if avoid:
        instructions += "Do not repeat failed URLs: " + ", ".join(avoid[:8]) + ". "
    structure: dict[str, Any] = {
        "urls": {
            "description": "Up to 5 candidate addresses, one per line, best first, empty if unknown",
            "required": True,
            "selector": {"text": {"multiline": True}},
        }
    }
    if by_name or hint or local:
        structure["product_name"] = {
            "description": "Brand and exact product name identified, empty if uncertain",
            "required": False,
            "selector": {"text": {}},
        }
    if want_image:
        instructions += (
            "Also give image_url (official manufacturer JPG/PNG product photo, not logo/shop) and manufacturer_domain. "
        )
        structure["image_url"] = {
            "description": "Direct address of an original manufacturer product photo (JPG or PNG)",
            "required": False,
            "selector": {"text": {}},
        }
        structure["manufacturer_domain"] = {
            "description": "Official internet domain of the manufacturer",
            "required": False,
            "selector": {"text": {}},
        }
    resp = None
    for attempt in (0, 1):
        wait = AI_MIN_GAP - (time.monotonic() - hass.data.get(AI_LAST_KEY, 0.0))
        if wait > 0:
            await asyncio.sleep(wait)
        hass.data[AI_LAST_KEY] = time.monotonic()
        try:
            resp = await asyncio.wait_for(
                hass.services.async_call(
                    "ai_task",
                    "generate_data",
                    {
                        "entity_id": entity,
                        "task_name": "device manual",
                        "instructions": instructions,
                        "structure": structure,
                    },
                    blocking=True,
                    return_response=True,
                ),
                timeout=90,
            )
            break
        except (TimeoutError, HomeAssistantError, OSError) as err:
            text = str(err) or err.__class__.__name__
            retry = re.search(r"retry in (\d+(?:\.\d+)?)s", text, re.IGNORECASE)
            if attempt == 0 and retry and "perday" not in text.lower().replace(" ", ""):
                await asyncio.sleep(min(float(retry.group(1)) + 1, 30))
                continue
            if attempt == 0 and any(h in text.lower() for h in ("high demand", "unavailable", "overloaded", "503")):
                await asyncio.sleep(8)
                continue
            return [], None, None, text, ""
    data = (resp or {}).get("data") or {}
    urls: list[str] = []
    for raw in re.split(r"[\s,;]+", str(data.get("urls") or data.get("url") or "")):
        token = raw.strip("<>()[]\"'")
        if token and _http_url_ok(token) and token not in urls:
            urls.append(token)
    image = str(data.get("image_url") or "").strip()
    domain = str(data.get("manufacturer_domain") or "").strip()
    return (
        urls[:5],
        (image if _http_url_ok(image) else None),
        domain,
        None,
        str(data.get("product_name") or "").strip()[:80],
    )


def _file_in_use(manager: HouseDocsManager, file_id: str, except_device: str) -> bool:
    return any(
        entry.get("file") == file_id for dev_id, entry in manager.data["manuals"].items() if dev_id != except_device
    )


async def _remove_manual_file(
    hass: HomeAssistant, manager: HouseDocsManager, device_id: str, file_id: str | None
) -> None:
    if not file_id or _file_in_use(manager, file_id, device_id):
        return
    path = manager.archive_dir / f"{file_id}.pdf"
    await hass.async_add_executor_job(lambda: path.unlink(missing_ok=True))
    for url, stored_id in list(manager.data["manual_files"].items()):
        if stored_id == file_id:
            manager.data["manual_files"].pop(url, None)


async def _store_manual(
    hass: HomeAssistant,
    manager: HouseDocsManager,
    device_id: str,
    data: bytes,
    name: str,
    url: str | None = None,
) -> None:
    files = manager.data["manual_files"]
    manual_id = files.get(url) if url else None
    if manual_id is None:
        manual_id = secrets.token_urlsafe(16)
        path = manager.archive_dir / f"{manual_id}.pdf"
        await hass.async_add_executor_job(
            lambda: (manager.archive_dir.mkdir(parents=True, exist_ok=True), path.write_bytes(data))
        )
        if url:
            files[url] = manual_id
    entry = manager.data["manuals"].setdefault(device_id, {})
    old = entry.get("file")
    entry["file"] = manual_id
    entry["archived"] = dt_util.utcnow().isoformat()
    entry["name"] = "".join(ch for ch in unquote(name) if ch.isalnum() or ch in "._- ")[:80] or "manual.pdf"
    if old and old != manual_id:
        await _remove_manual_file(hass, manager, device_id, old)
    manager.save()


async def _try_copy(hass: HomeAssistant, manager: HouseDocsManager, device_id: str, link: str) -> bool:
    stored = manager.data["manual_files"].get(link)
    try:
        data = b"" if stored else await _download_pdf(hass, link)
    except (TimeoutError, ValueError, OSError, ClientError):
        return False
    await _store_manual(hass, manager, device_id, data, urlparse(link).path.rsplit("/", 1)[-1] or "manual.pdf", link)
    return True


def _ws_docs(connection: websocket_api.ActiveConnection, msg: dict[str, Any], manager: HouseDocsManager) -> None:
    connection.send_result(msg["id"], manager.payload(connection.refresh_token_id))


def _prune_manual_entry(manager: HouseDocsManager, device_id: str) -> None:
    entry = manager.data["manuals"].get(device_id)
    if entry is not None and not any(entry.get(k) for k in ("links", "link", "file", "docs", "hint")):
        manager.data["manuals"].pop(device_id, None)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_set_note",
        vol.Required("device_id"): str,
        vol.Required("text"): vol.All(str, vol.Length(max=4000)),
    }
)
@callback
def ws_house_set_note(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save or clear a note for a device."""
    manager = get_manager(hass)
    text = msg["text"].strip()
    if text:
        manager.data["notes"][msg["device_id"]] = {"t": text, "ts": dt_util.utcnow().isoformat()}
    else:
        manager.data["notes"].pop(msg["device_id"], None)
    manager.save()
    _ws_docs(connection, msg, manager)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_set_ip",
        vol.Required("device_id"): str,
        vol.Required("ip"): str,
        vol.Optional("mac"): vol.Any(str, None),
    }
)
@callback
def ws_house_set_ip(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save or clear a manual IP address for a device."""
    manager = get_manager(hass)
    ip = msg["ip"].strip()
    if ip:
        host = urlparse(ip).hostname if re.match(r"^https?://", ip, re.IGNORECASE) else ip
        try:
            ipaddress.ip_address(host or "")
        except ValueError:
            if not host or not re.fullmatch(
                r"[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?)*", host
            ):
                connection.send_error(msg["id"], "invalid_ip", "Not a valid IP address or host name")
                return
        manager.data["manual_ip"][msg["device_id"]] = {"ip": ip, "mac": msg.get("mac")}
    else:
        manager.data["manual_ip"].pop(msg["device_id"], None)
    manager.save()
    connection.send_result(msg["id"], house.async_house(hass, connection.refresh_token_id))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_delete_photo",
        vol.Required("device_id"): str,
        vol.Required("photo_id"): str,
    }
)
@websocket_api.async_response
async def ws_house_delete_photo(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete one stored photo for a device."""
    manager = get_manager(hass)
    photos = manager.data["photos"].get(msg["device_id"], [])
    keep = [p for p in photos if p["id"] != msg["photo_id"]]
    if len(keep) != len(photos):
        gone = next((p for p in photos if p["id"] == msg["photo_id"]), {})
        if rel := gone.get("path"):
            path = manager.resolve_path(rel, msg["photo_id"], gone.get("ext", "jpg"))
            await hass.async_add_executor_job(manager.remove_stored, path)
        if keep:
            manager.data["photos"][msg["device_id"]] = keep
        else:
            manager.data["photos"].pop(msg["device_id"], None)
        manager.save()
    _ws_docs(connection, msg, manager)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_add_link",
        vol.Required("device_id"): str,
        vol.Required("url"): vol.All(str, vol.Length(max=1000)),
        vol.Optional("title", default=""): vol.All(str, vol.Length(max=80)),
    }
)
@websocket_api.async_response
async def ws_house_add_link(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Attach a web link or archive a linked PDF document locally."""
    manager = get_manager(hass)
    url = msg["url"].strip()
    if not _http_url_ok(url):
        connection.send_error(msg["id"], "invalid_url", "Only http(s) addresses are allowed")
        return
    entry = manager.data["manuals"].setdefault(msg["device_id"], {})
    title = msg["title"].strip()
    if len(entry.get("links", [])) + len(entry.get("docs", [])) >= MAX_DOCS_PER_DEVICE:
        connection.send_error(msg["id"], "too_many", "Too many documents for this device")
        return
    stored = False
    if await _verify_manual_url(hass, url) == "pdf":
        try:
            data = await _download_pdf(hass, url)
        except (TimeoutError, ValueError, OSError, ClientError):
            data = None
        if data:
            doc_id = secrets.token_urlsafe(16)
            raw = title or unquote(urlparse(url).path.rsplit("/", 1)[-1]) or "document.pdf"
            name = _safe_part(raw, 80) or "document.pdf"
            if not name.lower().endswith(".pdf"):
                name = f"{name}.pdf"
            rel = await hass.async_add_executor_job(manager.store_file, msg["device_id"], name, data)
            entry.setdefault("docs", []).append(
                {
                    "id": doc_id,
                    "name": name,
                    "ts": dt_util.utcnow().isoformat(),
                    "src": url,
                    "ext": "pdf",
                    "path": rel,
                }
            )
            stored = True
    if not stored and not any(lnk["url"] == url for lnk in entry.get("links", [])):
        entry.setdefault("links", []).append({"id": secrets.token_urlsafe(8), "url": url, "title": title, "ai": False})
    manager.save()
    _ws_docs(connection, msg, manager)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_delete_link",
        vol.Required("device_id"): str,
        vol.Required("link_id"): str,
    }
)
@callback
def ws_house_delete_link(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove an attached link."""
    manager = get_manager(hass)
    entry = manager.data["manuals"].get(msg["device_id"], {})
    keep = [lnk for lnk in entry.get("links", []) if lnk["id"] != msg["link_id"]]
    if keep:
        entry["links"] = keep
    else:
        entry.pop("links", None)
        _prune_manual_entry(manager, msg["device_id"])
    manager.save()
    _ws_docs(connection, msg, manager)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_delete_doc",
        vol.Required("device_id"): str,
        vol.Required("doc_id"): str,
    }
)
@websocket_api.async_response
async def ws_house_delete_doc(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete an uploaded/archived device document."""
    manager = get_manager(hass)
    entry = manager.data["manuals"].get(msg["device_id"], {})
    docs = entry.get("docs", [])
    keep = [doc for doc in docs if doc["id"] != msg["doc_id"]]
    if len(keep) != len(docs):
        gone = next((item for item in docs if item["id"] == msg["doc_id"]), {})
        path = manager.resolve_path(gone.get("path"), msg["doc_id"], gone.get("ext", "pdf"))
        await hass.async_add_executor_job(manager.remove_stored, path)
        if keep:
            entry["docs"] = keep
        else:
            entry.pop("docs", None)
            _prune_manual_entry(manager, msg["device_id"])
        manager.save()
    _ws_docs(connection, msg, manager)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_fetch_manual",
        vol.Required("device_id"): str,
    }
)
@websocket_api.async_response
async def ws_house_fetch_manual(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Archive a device's manual PDF locally."""
    manager = get_manager(hass)
    link = manager.data["manuals"].get(msg["device_id"], {}).get("link")
    if not link:
        connection.send_error(msg["id"], "no_link", "Set a manual link first")
        return
    try:
        data = await _download_pdf(hass, link)
    except (TimeoutError, ValueError, OSError, ClientError) as err:
        connection.send_error(msg["id"], "download_failed", str(err))
        return
    name = urlparse(link).path.rsplit("/", 1)[-1] or "manual.pdf"
    await _store_manual(hass, manager, msg["device_id"], data, name, link)
    _ws_docs(connection, msg, manager)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_delete_manual",
        vol.Required("device_id"): str,
    }
)
@websocket_api.async_response
async def ws_house_delete_manual(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Remove the discovered/linked manual (keeping uploaded documents)."""
    manager = get_manager(hass)
    if entry := manager.data["manuals"].get(msg["device_id"]):
        file_id = entry.get("file")
        for key in ("link", "ai", "pdf", "file", "name", "archived"):
            entry.pop(key, None)
        if not entry.get("docs") and not entry.get("links") and not entry.get("hint"):
            manager.data["manuals"].pop(msg["device_id"], None)
        await _remove_manual_file(hass, manager, msg["device_id"], file_id)
    manager.save()
    _ws_docs(connection, msg, manager)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_find_manuals",
        vol.Required("device_ids"): vol.All([str], vol.Length(min=1, max=25)),
        vol.Optional("overwrite", default=False): bool,
        vol.Optional("hint"): vol.All(str, vol.Length(max=300)),
        vol.Optional("scan", default=""): vol.All(str, vol.Length(max=40)),
        vol.Optional("ai_task_entity"): vol.Any(str, None),
    }
)
@websocket_api.async_response
async def ws_house_find_manuals(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Use the configured AI Task entity to locate official device manuals and product photos."""
    manager = get_manager(hass)
    if "ai_task_entity" in msg:
        manager.data["ai_task"] = msg["ai_task_entity"] or None
        manager.save()
    entity = manager.resolve_ai_entity(msg.get("ai_task_entity"))
    if entity is None:
        connection.send_error(msg["id"], "no_ai", "No AI task entity is set up")
        return

    dev_reg = dr.async_get(hass)
    snapshot = house.async_house(hass, connection.refresh_token_id)
    by_id: dict[str, dict[str, Any]] = {
        dev["id"]: dev
        for group in (
            *(a["devices"] for f in snapshot["floors"] for a in f["areas"]),
            *(a["devices"] for a in snapshot["loose"]),
            snapshot["no_area"],
        )
        for dev in group
    }
    found = missing = copied = images = 0
    quota = False
    error: str | None = None
    image_data: dict[str, bytes | None] = {}
    local_seen = ""
    single = len(msg["device_ids"]) == 1
    if single and msg.get("hint") is not None:
        note = msg["hint"].strip()
        stored = manager.data["manuals"].setdefault(msg["device_ids"][0], {})
        if note:
            stored["hint"] = note
        else:
            stored.pop("hint", None)
        if not stored:
            manager.data["manuals"].pop(msg["device_ids"][0], None)

    for device_id in msg["device_ids"]:
        dev_row = by_id.get(device_id)
        reg_dev = dev_reg.async_get(device_id)
        if dev_row is None and reg_dev is None:
            continue
        entry = manager.data["manuals"].get(device_id, {})
        hint = str(entry.get("hint") or "") if single else ""
        local = ""
        if single and dev_row and dev_row.get("ip"):
            local = await _probe_local(hass, str(dev_row["ip"]))
            local_seen = local or local_seen
        upgrade = bool(
            entry.get("ai")
            and entry.get("link")
            and not entry.get("pdf")
            and not entry.get("file")
            and not entry.get("docs")
            and not entry.get("links")
        )
        need_manual = (
            msg["overwrite"]
            or upgrade
            or not (entry.get("link") or entry.get("file") or entry.get("docs") or entry.get("links"))
        )
        need_image = not manager.data["photos"].get(device_id)
        maker = str(
            (dev_row or {}).get("manufacturer")
            or (device_attr(dev_reg, reg_dev, "manufacturer") if reg_dev else "")
            or ""
        )
        model = str((dev_row or {}).get("model") or (device_attr(dev_reg, reg_dev, "model") if reg_dev else "") or "")
        name = str((dev_row or {}).get("name") or (reg_dev.name_by_user or reg_dev.name if reg_dev else "") or "")
        by_name = not model.strip() or "tracked device" in model.lower()
        if by_name:
            maker, model = "", name.strip()
        if hint and not model:
            model = hint[:80]
        if not (need_manual or need_image) or not model or "~" in device_id or model == "Mesh":
            continue
        key = (
            f"{'name' if by_name else maker.lower()}|{model.lower()}"
            + (f"|{hint.lower()}" if hint else "")
            + ("|local" if local else "")
        )
        cache = manager.data["ai_cache"]
        scan = msg["scan"]
        cached = cache.get(key)
        reuse = (
            cached is not None
            and not msg["overwrite"]
            and cached.get("v", 1) >= 2
            and bool(cached.get("url") or cached.get("scan", "") == scan)
        )
        if not reuse:
            urls, image, domain, err, product = await _ai_find(
                hass, entity, maker, model, need_image, None, by_name, hint, local
            )
            cm = product if (by_name or hint or local) and product else model
            if by_name and not product and not err:
                urls = []
            if err:
                if any(h in err.lower() for h in _QUOTA_HINTS):
                    quota = True
                    error = err
                    break
                error = error or err
                missing += 1
                continue
            url, kind, page = await _resolve_manual(hass, urls, cm, maker) if urls else (None, None, None)
            image = image if image and _manufacturer_image_ok(image, domain or "", maker, url) else ""
            pages = [
                u for u in ([url] if kind == "page" else []) + urls if not u.lower().split("?")[0].endswith(".pdf")
            ]
            cache[key] = {
                "v": 2,
                "scan": scan,
                "cm": cm,
                "url": url or "",
                "pdf": kind == "pdf",
                "page": page or "",
                "image": image,
                "pages": list(dict.fromkeys(pages))[:3],
            }
        hit = cache[key]
        cm = hit.get("cm") or model
        if need_image and not hit.get("image") and hit.get("img_scan") != scan:
            hit["img_scan"] = scan
            for page in hit.get("pages") or ([hit["url"]] if hit.get("url") and not hit.get("pdf") else []):
                hit["image"] = await _page_image(hass, page, maker, cm) or ""
                if hit["image"]:
                    break
        if need_manual:
            if hit["url"]:
                entry_now = manager.data["manuals"].setdefault(device_id, {})
                entry_now.update({"link": hit["url"], "ai": True, "pdf": hit["pdf"]})
                if (
                    hit.get("pdf")
                    and hit.get("page")
                    and not any(lnk["url"] == hit["page"] for lnk in entry_now.get("links", []))
                ):
                    entry_now.setdefault("links", []).append(
                        {"id": secrets.token_urlsafe(8), "url": hit["page"], "title": "", "ai": True}
                    )
                found += 1
                if hit["pdf"] and await _try_copy(hass, manager, device_id, hit["url"]):
                    copied += 1
            elif not entry.get("link"):
                missing += 1
        if need_image and hit.get("image"):
            if hit["image"] not in image_data:
                image_data[hit["image"]] = await _download_image(hass, hit["image"])
            if picture := image_data[hit["image"]]:
                photo_id = secrets.token_urlsafe(16)
                ext = _photo_ext(picture)
                rel = await hass.async_add_executor_job(manager.store_file, device_id, f"product.{ext}", picture)
                manager.data["photos"].setdefault(device_id, []).append(
                    {
                        "id": photo_id,
                        "ts": dt_util.utcnow().isoformat(),
                        "ai": True,
                        "src": hit["image"],
                        "path": rel,
                        "ext": ext,
                    }
                )
                images += 1
    manager.save()
    result = manager.payload(connection.refresh_token_id)
    result["stats"] = {
        "found": found,
        "missing": missing,
        "copied": copied,
        "images": images,
        "quota": quota,
        "error": error,
        "local": local_seen,
    }
    connection.send_result(msg["id"], result)


async def _read_multipart(request: web.Request, limit: int) -> tuple[str, bytes] | web.Response:
    reader = await request.multipart()
    field = await reader.next()
    if field is None:
        return web.json_message({"message": "No file"}, status=400)
    data = bytearray()
    while True:
        chunk = await field.read_chunk(1024 * 1024)
        if not chunk:
            break
        data.extend(chunk)
        if len(data) > limit:
            return web.json_message({"message": "File too large"}, status=413)
    if not data:
        return web.json_message({"message": "Empty file"}, status=400)
    return field.filename or "file", bytes(data)


class _AdminUploadView(HomeAssistantView):
    """Shared admin check and multipart upload parsing for House device uploads."""

    requires_auth = True

    async def _read_admin_upload(self, request: web.Request, limit: int) -> tuple[str, bytes] | web.Response:
        user = request.get("hass_user")
        if user is None or not user.is_admin:
            return self.json_message("Admin required", 403)
        return await _read_multipart(request, limit)


class HousePhotoUploadView(_AdminUploadView):
    """POST /api/system_hub/house_photo/<device_id> (admin only)."""

    url = f"/api/{DOMAIN}/house_photo/{{device_id}}"
    name = f"api:{DOMAIN}:house_photo_upload"

    async def post(self, request: web.Request, device_id: str) -> web.Response:
        got = await self._read_admin_upload(request, MAX_PHOTO_BYTES)
        if isinstance(got, web.Response):
            return got
        filename, data = got
        if not _is_image(data):
            return self.json_message("Only JPEG, PNG, or WEBP", 415)
        hass: HomeAssistant = request.app["hass"]
        manager = get_manager(hass)
        ext = _photo_ext(data)
        base = _safe_part(filename.rsplit(".", 1)[0] if "." in filename else filename, 60)
        if not base:
            base = f"photo_{dt_util.now().strftime('%Y%m%d_%H%M%S')}"
        rel = await hass.async_add_executor_job(manager.store_file, device_id, f"{base}.{ext}", data)
        photo_id = secrets.token_urlsafe(16)
        manager.data["photos"].setdefault(device_id, []).append(
            {"id": photo_id, "ts": dt_util.utcnow().isoformat(), "path": rel, "ext": ext}
        )
        manager.save()
        return self.json({"id": photo_id})


class HouseDocUploadView(_AdminUploadView):
    """POST /api/system_hub/house_doc/<device_id> (admin only)."""

    url = f"/api/{DOMAIN}/house_doc/{{device_id}}"
    name = f"api:{DOMAIN}:house_doc_upload"

    async def post(self, request: web.Request, device_id: str) -> web.Response:
        got = await self._read_admin_upload(request, MAX_DOC_BYTES)
        if isinstance(got, web.Response):
            return got
        filename, data = got
        hass: HomeAssistant = request.app["hass"]
        manager = get_manager(hass)
        entry = manager.data["manuals"].setdefault(device_id, {})
        docs = entry.setdefault("docs", [])
        if len(docs) >= MAX_DOCS_PER_DEVICE:
            return self.json_message("Too many documents for this device", 409)
        name = _safe_part(filename, 80) or "document"
        ext = _doc_ext(name, data)
        rel = await hass.async_add_executor_job(manager.store_file, device_id, name, data)
        doc_id = secrets.token_urlsafe(16)
        docs.append({"id": doc_id, "name": name, "ts": dt_util.utcnow().isoformat(), "ext": ext, "path": rel})
        manager.save()
        return self.json({"id": doc_id})


class HousePhotoServeView(HomeAssistantView):
    """GET /api/system_hub/house_photo/<photo_id> (authenticated via signed URL or session)."""

    url = f"/api/{DOMAIN}/house_photo/{{photo_id}}"
    name = f"api:{DOMAIN}:house_photo_serve"
    requires_auth = True

    async def get(self, request: web.Request, photo_id: str) -> web.StreamResponse:
        hass: HomeAssistant = request.app["hass"]
        manager: HouseDocsManager | None = hass.data.get(DOMAIN, {}).get("house_docs")
        if manager is None or not photo_id.replace("-", "").replace("_", "").isalnum():
            return web.Response(status=404)
        item = next((pic for pics in manager.data["photos"].values() for pic in pics if pic["id"] == photo_id), None)
        if item is None:
            return web.Response(status=404)
        path = manager.resolve_path(item.get("path"), photo_id, item.get("ext", "jpg"))
        if not await hass.async_add_executor_job(path.is_file):
            return web.Response(status=404)
        media = {"png": "image/png", "webp": "image/webp"}.get(item.get("ext", "jpg"), "image/jpeg")
        return web.FileResponse(
            path,
            headers={
                "Content-Type": media,
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, max-age=86400",
            },
        )


class HouseDocServeView(HomeAssistantView):
    """GET /api/system_hub/house_doc/<doc_id> (authenticated; non-PDF served sandboxed as attachment)."""

    url = f"/api/{DOMAIN}/house_doc/{{doc_id}}"
    name = f"api:{DOMAIN}:house_doc_serve"
    requires_auth = True

    async def get(self, request: web.Request, doc_id: str) -> web.StreamResponse:
        hass: HomeAssistant = request.app["hass"]
        manager: HouseDocsManager | None = hass.data.get(DOMAIN, {}).get("house_docs")
        if manager is None or not doc_id.replace("-", "").replace("_", "").isalnum():
            return web.Response(status=404)
        doc = next(
            (
                item
                for entry in manager.data["manuals"].values()
                for item in entry.get("docs", [])
                if item["id"] == doc_id
            ),
            None,
        )
        ext = (doc or {}).get("ext", "pdf")
        path = manager.resolve_path((doc or {}).get("path"), doc_id, ext)
        if not await hass.async_add_executor_job(path.is_file):
            return web.Response(status=404)
        if ext == "pdf":
            headers = {"Content-Type": "application/pdf", "Content-Disposition": "inline"}
        else:
            fname = quote((doc or {}).get("name") or f"document.{ext}")
            headers = {
                "Content-Type": "application/octet-stream",
                "Content-Disposition": f"attachment; filename*=UTF-8''{fname}",
                "Content-Security-Policy": "sandbox",
            }
        headers.update({"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=86400"})
        return web.FileResponse(path, headers=headers)


WS_COMMANDS: Final = (
    ws_house_set_note,
    ws_house_set_ip,
    ws_house_delete_photo,
    ws_house_add_link,
    ws_house_delete_link,
    ws_house_delete_doc,
    ws_house_fetch_manual,
    ws_house_delete_manual,
    ws_house_find_manuals,
)


def async_register_views(hass: HomeAssistant) -> None:
    """Register HTTP views and WebSocket commands for House device documentation."""
    hass.http.register_view(HousePhotoUploadView)
    hass.http.register_view(HouseDocUploadView)
    hass.http.register_view(HousePhotoServeView)
    hass.http.register_view(HouseDocServeView)
    for command in WS_COMMANDS:
        websocket_api.async_register_command(hass, command)

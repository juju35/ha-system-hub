"""Security module: refused logins, accounts, long-lived tokens, exposure, add-ons and credentials left in clear.

Home Assistant keeps no history of refused logins: they are read as its http component logs them (a handler on its
logger, homeassistant.components.http.ban) and kept 7 days in a store; a refusal from the Internet is notified (a
persistent notification and the notify actions chosen) unless turned off. The rest is read when the panel asks
(system_hub/security): the accounts and their tokens from the auth manager, the IP bans (tracked unless turned off)
and the HTTP settings from the http component, the add-ons from the Supervisor and the YAML files for credentials
written in clear (both once an hour; the file, the line and the key, never the value). Optionally (off by default),
the outbound connections of Home Assistant Core by integration (outbound.py). No entities of its own.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import os
import re
import time
from pathlib import Path
from typing import Any, Final

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations

from .. import alerts, quiet_hours
from ..const import DOMAIN
from ..silent.esphome import esphome_api
from .certificates import CONF_CERT_DAYS, DEFAULT_CERT_DAYS, async_certificates
from .certificates import tone as cert_tone
from .outbound import OutboundMonitor

_LOGGER = logging.getLogger(__name__)

BAN_LOGGER: Final = "homeassistant.components.http.ban"
CONF_NOTIFY: Final = "notify"
CONF_NOTIFY_SERVICES: Final = "notify_services"
CONF_TOKEN_DAYS: Final = "token_unused_days"
CONF_IGNORED_IPS: Final = "ignored_ips"
# Add-ons allowed to run with their protection mode off (an SSH terminal, say): flagged, not counted as a problem
CONF_ALLOWED_ADDONS: Final = "allowed_addons"
# Credentials in clear ignored, as "file:key" (a value the scan can't tell is not one): listed, not counted
CONF_IGNORED_CLEAR: Final = "ignored_clear"
# Administrators left out of the 2FA check, by user ID (an account used by a token only, say): listed, not counted
CONF_IGNORED_MFA: Final = "ignored_mfa"
# The hosts Home Assistant Core contacts, by integration: off by default, nothing hooked while off
CONF_OUTBOUND: Final = "outbound"
# The IP bans tracked (recorded from the log, listed, counted as a problem): on by default
CONF_TRACK_BANS: Final = "track_bans"
DEFAULT_TOKEN_DAYS: Final = 90
KEEP_SECONDS: Final = 7 * 86400
MAX_ATTEMPTS: Final = 1000
CACHE_SECONDS: Final = 3600
# A refusal from one IP notified once an hour at most
NOTIFY_EVERY: Final = 3600
STORE_KEY: Final = f"{DOMAIN}.security"
NOTIFICATION_ID: Final = f"{DOMAIN}_security_refused"
CACHE_KEY: Final = "security_cache"

_REFUSED = re.compile(
    r"invalid authentication from (?P<host>.+?) \((?P<ip>[0-9a-fA-F:.]+)\)\.(?: Requested URL: '(?P<url>.*?)'\.)?"
    r"(?: \((?P<agent>.*)\))?$"
)
_BANNED = re.compile(r"Banned IP (?P<ip>\S+) for too many login attempts")
# A key that holds a credential, and its value written in clear (not !secret, !env_var, !include, a template)
_SECRET_KEY = re.compile(
    r"^(?P<indent>\s*)(?:-\s+)?(?P<key>[A-Za-z0-9_]*(?:password|passwd|token|api_key|apikey|secret|client_secret)"
    r"[A-Za-z0-9_]*)\s*:\s*(?P<value>\S.*?)\s*$",
    re.IGNORECASE,
)
# The files that hold the secrets themselves: Home Assistant's and ESPHome's secrets.yaml, Zigbee2MQTT's secret.yaml
_SECRET_FILES: Final = {"secrets.yaml", "secret.yaml"}
# A copy an application wrote of its own configuration (Zigbee2MQTT's configuration_backup_v3.yaml when it migrates
# its settings): its credentials are those of before, kept in clear even once the live file uses a secret
# backup or bak anywhere as a word, old or orig only at the end (old_automations.yaml is a live file)
_BACKUP_FILE = re.compile(r"(?:^|[._-])(?:backup|bak)(?:[._-]|v?\d|$)|[._-](?:old|orig)$", re.IGNORECASE)
# Any mapping key of a YAML line, to know the path of a key (mqtt.password): its indent, a list dash, the key
_ANY_KEY = re.compile(r"^(?P<indent>\s*)(?P<dash>-\s+)?(?P<key>[^\s#:'\"\-][^:#]*?)\s*:(?:\s|$)")
_SKIP_DIRS: Final = {".storage", ".cloud", "custom_components", "deps", "tts", "www", "node_modules", ".git", "backups"}


def settings(options: Any) -> dict[str, Any]:
    """The module's settings, with their defaults."""
    options = options if isinstance(options, dict) else {}
    return {
        CONF_NOTIFY: bool(options.get(CONF_NOTIFY, True)),
        CONF_NOTIFY_SERVICES: [str(s) for s in options.get(CONF_NOTIFY_SERVICES) or []],
        CONF_TOKEN_DAYS: int(options.get(CONF_TOKEN_DAYS) or DEFAULT_TOKEN_DAYS),
        CONF_IGNORED_IPS: [str(s) for s in options.get(CONF_IGNORED_IPS) or []],
        CONF_ALLOWED_ADDONS: [str(s) for s in options.get(CONF_ALLOWED_ADDONS) or []],
        CONF_IGNORED_CLEAR: [str(s) for s in options.get(CONF_IGNORED_CLEAR) or []],
        CONF_IGNORED_MFA: [str(s) for s in options.get(CONF_IGNORED_MFA) or []],
        CONF_OUTBOUND: bool(options.get(CONF_OUTBOUND, False)),
        CONF_TRACK_BANS: bool(options.get(CONF_TRACK_BANS, True)),
        CONF_CERT_DAYS: int(options.get(CONF_CERT_DAYS) or DEFAULT_CERT_DAYS),
    }


def is_internet(ip: str) -> bool:
    """An address from the Internet: not private, loopback or link-local."""
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return not (address.is_private or address.is_loopback or address.is_link_local)


class _Handler(logging.Handler):
    def __init__(self, watcher: SecurityWatcher) -> None:
        super().__init__(logging.WARNING)
        self.watcher = watcher

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - a record that cannot be formatted is skipped
            return
        loop = self.watcher.hass.loop
        # A handler left behind by a setup that ended with its loop (a failed unload) does nothing
        if loop.is_closed():
            return
        loop.call_soon_threadsafe(self.watcher.record, message, record.created)


class SecurityWatcher:
    """The refused logins and the bans, as the http component logs them, kept 7 days."""

    def __init__(self, hass: HomeAssistant, options: dict[str, Any]) -> None:
        self.hass = hass
        self.options = settings(options)
        self.attempts: list[dict[str, Any]] = []
        self.banned: dict[str, float] = {}
        # Addresses acknowledged from the panel, and when: their refusals and ban until then stop counting as a problem,
        # a new refusal or ban after it counts again; unlike Ignore, nothing else changes (notified, listed)
        self.acked: dict[str, float] = {}
        self._store: Store[dict[str, Any]] = Store(hass, 1, STORE_KEY)
        self._handler = _Handler(self)
        self._notified: dict[str, float] = {}
        self.outbound: OutboundMonitor | None = OutboundMonitor(hass) if self.options[CONF_OUTBOUND] else None

    async def async_start(self) -> None:
        data = await self._store.async_load() or {}
        since = time.time() - KEEP_SECONDS
        self.attempts = [a for a in data.get("attempts", []) if a.get("at", 0) > since]
        # Bans not tracked: those recorded before are dropped too, nothing of them is kept
        banned = (data.get("banned") or {}) if self.options[CONF_TRACK_BANS] else {}
        self.banned = {ip: at for ip, at in banned.items() if at > since}
        self.acked = {ip: at for ip, at in (data.get("acked") or {}).items() if at > since}
        logging.getLogger(BAN_LOGGER).addHandler(self._handler)
        if self.outbound is not None:
            await self.outbound.async_start()

    async def async_stop(self) -> None:
        """Remove the log handler and the outbound hooks and save; a second call (failed setup, then unload
        callbacks) does nothing."""
        if self.outbound is not None:
            await self.outbound.async_stop()
        logger = logging.getLogger(BAN_LOGGER)
        if self._handler not in logger.handlers:
            return
        logger.removeHandler(self._handler)
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {"attempts": self.attempts, "banned": self.banned, "acked": self.acked}

    @callback
    def acknowledge(self, ip: str, ack: bool = True) -> None:
        """An address acknowledged now (or no more): what it did until now stops counting as a problem."""
        if ack:
            self.acked[ip] = time.time()
        else:
            self.acked.pop(ip, None)
        self._store.async_delay_save(self._data, 1)

    def is_acked(self, ip: str, at: float) -> bool:
        """Whether what the address did at that time was acknowledged."""
        return self.acked.get(ip, 0) >= at

    @callback
    def record(self, message: str, at: float) -> None:
        """A message of the http component: a refused login or a ban."""
        if banned := _BANNED.search(message):
            if not self.options[CONF_TRACK_BANS]:
                return
            self.banned[banned["ip"]] = at
        elif refused := _REFUSED.search(message):
            ip = refused["ip"]
            self.attempts.append(
                {
                    "ip": ip,
                    "host": refused["host"] if refused["host"] != ip else None,
                    "url": refused["url"],
                    "agent": refused["agent"],
                    "at": at,
                }
            )
            since = time.time() - KEEP_SECONDS
            self.attempts = [a for a in self.attempts if a["at"] > since][-MAX_ATTEMPTS:]
            self._maybe_notify(ip, refused["url"])
        else:
            return
        self._store.async_delay_save(self._data, 10)

    def _maybe_notify(self, ip: str, url: str | None) -> None:
        if not self.options[CONF_NOTIFY] or not is_internet(ip) or ip in self.options[CONF_IGNORED_IPS]:
            return
        if time.time() - self._notified.get(ip, 0) < NOTIFY_EVERY:
            return
        self._notified[ip] = time.time()
        self.hass.async_create_task(self._async_notify(ip, url))

    async def _async_notify(self, ip: str, url: str | None) -> None:
        """The persistent notification (the latest refusal) and the notify actions chosen; kept during a maintenance
        (an intrusion is never silenced)."""
        strings = await async_get_translations(self.hass, self.hass.config.language, "common", [DOMAIN])
        prefix = f"component.{DOMAIN}.common.security_refused"
        title = strings.get(f"{prefix}_title", "Login refused from the Internet")
        try:
            message = strings.get(prefix, "Refused login from {ip}.").format(ip=ip, url=url or "/")
        except (KeyError, IndexError, ValueError):
            message = f"Refused login from {ip}."
        alerts.async_fire(
            self.hass,
            "security_refused",
            title,
            message,
            notify_services=self.options[CONF_NOTIFY_SERVICES],
            subject=ip,
            ip=ip,
            url=url or "/",
        )
        # One persistent notification, replaced by the latest refusal: a scan from many addresses does not pile them up
        if alerts.wants(self.hass, "security_refused", alerts.PERSISTENT):
            persistent_notification.async_create(self.hass, message, title=title, notification_id=NOTIFICATION_ID)
        # Held during the quiet hours as one line too (the latest refusal, with how many came): a scan from many
        # addresses must not fill the queue and push the other alerts out
        await quiet_hours.async_mobile(
            self.hass, "security_refused", self.options[CONF_NOTIFY_SERVICES], title, message
        )

    def refused(self) -> list[dict[str, Any]]:
        """The refused logins by IP, the latest first."""
        now = time.time()
        by_ip: dict[str, dict[str, Any]] = {}
        for attempt in self.attempts:
            row = by_ip.setdefault(
                attempt["ip"],
                {"ip": attempt["ip"], "host": None, "count": 0, "day": 0, "last": 0, "url": None, "agent": None},
            )
            row["count"] += 1
            row["day"] += now - attempt["at"] < 86400
            if attempt["at"] >= row["last"]:
                row.update(last=attempt["at"], url=attempt.get("url"), agent=attempt.get("agent"))
                row["host"] = attempt.get("host") or row["host"]
        ignored = set(self.options[CONF_IGNORED_IPS])
        rows = [
            {
                **row,
                "internet": is_internet(row["ip"]),
                "ignored": row["ip"] in ignored,
                "acked": self.is_acked(row["ip"], row["last"]),
            }
            for row in by_ip.values()
        ]
        return sorted(rows, key=lambda r: -r["last"])


def _bans(hass: HomeAssistant, watcher: SecurityWatcher | None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The IP bans and the HTTP settings that protect the instance."""
    http = getattr(hass, "http", None)
    app = getattr(http, "app", None)
    bans: list[dict[str, Any]] = []
    threshold = 0
    try:
        from homeassistant.components.http.ban import KEY_BAN_MANAGER, KEY_LOGIN_THRESHOLD  # noqa: PLC0415

        if app is not None and KEY_BAN_MANAGER in app:
            threshold = int(app[KEY_LOGIN_THRESHOLD])
            for ip, ban in app[KEY_BAN_MANAGER].ip_bans_lookup.items():
                bans.append({"ip": str(ip), "at": ban.banned_at.timestamp(), "internet": is_internet(str(ip))})
    except (ImportError, KeyError, AttributeError):
        pass
    recent = watcher.banned if watcher else {}
    for ban in bans:
        ban["at"] = max(ban["at"], recent.get(ban["ip"], 0))
        ban["acked"] = bool(watcher and watcher.is_acked(ban["ip"], ban["at"]))
    external = hass.config.external_url or ""
    # Read as the cloud integration keeps it (hass.data["cloud"]): importing it would make it a dependency
    cloud_data = hass.data.get("cloud")
    cloud = bool(getattr(getattr(cloud_data, "iot", None), "connected", False))
    exposure = {
        "external_url": external or None,
        "https": external.startswith("https://") if external else None,
        "internal_url": hass.config.internal_url,
        "ssl_certificate": bool(getattr(http, "ssl_certificate", None)),
        "trusted_proxies": [str(p) for p in getattr(http, "trusted_proxies", None) or []],
        "ip_ban": threshold > 0,
        "login_threshold": threshold,
        "cloud": cloud,
    }
    return sorted(bans, key=lambda b: -b["at"]), exposure


def _client(client_id: str | None) -> str:
    """What signed in, from its client ID: the companion apps by name, else the address the browser came to."""
    value = str(client_id or "")
    lowered = value.lower()
    if "home-assistant.io/android" in lowered:
        return "android"
    if "home-assistant.io/ios" in lowered:
        return "ios"
    if "home-assistant.io/mac" in lowered:
        return "mac"
    return value.split("://", 1)[-1].rstrip("/") or "?"


def _session(token: Any, now: float, unused_days: int) -> dict[str, Any]:
    """A session of an account, as its profile page shows it (the token itself never leaves Home Assistant)."""
    last = token.last_used_at.timestamp() if token.last_used_at else None
    created = token.created_at.timestamp()
    return {
        "id": token.id,
        "client": _client(token.client_id),
        "created": created,
        "last_used": last,
        "last_ip": token.last_used_ip,
        "inactive": now - (last or created) > unused_days * 86400,
    }


async def _accounts(hass: HomeAssistant, unused_days: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The accounts (system ones left out) and the long-lived tokens."""
    from homeassistant.auth.models import TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN, TOKEN_TYPE_NORMAL  # noqa: PLC0415

    now = time.time()
    users: list[dict[str, Any]] = []
    tokens: list[dict[str, Any]] = []
    for user in await hass.auth.async_get_users():
        if user.system_generated:
            continue
        mfa = await hass.auth.async_get_enabled_mfa(user)
        sessions = [t for t in user.refresh_tokens.values() if t.token_type == TOKEN_TYPE_NORMAL]
        used = [t.last_used_at.timestamp() for t in user.refresh_tokens.values() if t.last_used_at]
        users.append(
            {
                "id": user.id,
                "name": user.name or "?",
                "owner": user.is_owner,
                "admin": user.is_admin,
                "active": user.is_active,
                "local_only": user.local_only,
                "mfa": bool(mfa),
                "sessions": len(sessions),
                "last_used": max(used) if used else None,
                # Each session (an app or a browser signed in): what signed in, from where, when last used; no token
                "session_list": sorted(
                    (_session(t, now, unused_days) for t in sessions), key=lambda s: -(s["last_used"] or s["created"])
                ),
            }
        )
        for token in user.refresh_tokens.values():
            if token.token_type != TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN:
                continue
            last = token.last_used_at.timestamp() if token.last_used_at else None
            created = token.created_at.timestamp()
            tokens.append(
                {
                    "id": token.id,
                    "name": token.client_name or "?",
                    "user": user.name or "?",
                    "created": created,
                    "last_used": last,
                    "last_ip": token.last_used_ip,
                    "unused": now - (last or created) > unused_days * 86400,
                }
            )
    users.sort(key=lambda u: (not u["owner"], not u["admin"], not u["active"], u["name"].lower()))
    tokens.sort(key=lambda t: (not t["unused"], -(t["last_used"] or 0)))
    return users, tokens


async def _addons(hass: HomeAssistant) -> list[dict[str, Any]] | None:
    """The add-ons and what they are allowed to do, from the Supervisor; None without it."""
    if "hassio" not in hass.config.components:
        return None
    from homeassistant.components.hassio import get_supervisor_client  # noqa: PLC0415

    client = get_supervisor_client(hass)
    items = await client.addons.list()
    infos = await asyncio.gather(*(client.addons.addon_info(item.slug) for item in items), return_exceptions=True)
    rows = []
    for item, info in zip(items, infos, strict=True):
        if isinstance(info, BaseException):
            continue
        rows.append(
            {
                "slug": item.slug,
                "name": item.name,
                "protected": bool(getattr(info, "protected", True)),
                "full_access": bool(getattr(info, "full_access", False)),
                "host_network": bool(getattr(info, "host_network", False)),
                "rating": getattr(info, "rating", None),
            }
        )
    return rows


def _yaml_files(root: Path) -> list[Path]:
    """The YAML files of the configuration, in order, the secret files (secrets.yaml, secret.yaml) left out.

    The folders skipped (www, deps, node_modules, .storage, .git…) are not walked at all: they can hold tens of
    thousands of files."""
    files: list[Path] = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _SKIP_DIRS and not d.startswith(".")]
        files.extend(Path(folder, n) for n in names if n.endswith(".yaml") and n not in _SECRET_FILES)
    return sorted(files)


def scan_config(folder: str) -> list[dict[str, Any]]:
    """The credentials written in clear in the YAML files: the file, the line and the key, never the value."""
    root = Path(folder)
    found: list[dict[str, Any]] = []
    for path in _yaml_files(root):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        # The keys above the current line (indent, key): a finding is named by its path, mqtt.password, so that two
        # keys alike in one file (the broker's password, a device's) are told apart, and ignoring one leaves the other
        parents: list[tuple[int, str]] = []
        seen: dict[str, int] = {}
        relative = str(path.relative_to(root))
        for number, line in enumerate(lines, 1):
            if line.lstrip().startswith("#"):
                continue
            if any_key := _ANY_KEY.match(line):
                depth = len(any_key["indent"]) + len(any_key["dash"] or "")
                while parents and parents[-1][0] >= depth:
                    parents.pop()
                parents.append((depth, any_key["key"]))
            match = _SECRET_KEY.match(line)
            if not match:
                continue
            value = match["value"].split(" #")[0].strip().strip("'\"")
            if (
                not value
                or value.startswith(("!secret", "!env_var", "!include", "!input", "{{", "{%", "|", ">"))
                or value.lower() in ("null", "none", "true", "false", "~")
                or value.replace(".", "", 1).isdigit()
            ):
                continue
            where = ".".join(key for _, key in parents) or match["key"]
            seen[where] = seen.get(where, 0) + 1
            if seen[where] > 1:
                where = f"{where}#{seen[where]}"
            found.append(
                {
                    "file": relative,
                    "line": number,
                    "key": match["key"],
                    "path": where,
                    "id": f"{relative}:{where}",
                    "backup": bool(_BACKUP_FILE.search(path.stem)),
                }
            )
            if len(found) >= 50:
                return found
    return found


def _clear_ignored(config: list[dict[str, Any]], ignored: set[str]) -> list[dict[str, Any]]:
    """Each credential in clear with whether it is ignored: by its id (file:path), or by the file:key a version before
    3.39.2 saved — only while that key is alone in its file, so it never hides a second one."""
    counts: dict[str, int] = {}
    for c in config:
        legacy = f"{c['file']}:{c['key']}"
        counts[legacy] = counts.get(legacy, 0) + 1
    return [
        {
            **c,
            "ignored": c.get("id") in ignored
            or (f"{c['file']}:{c['key']}" in ignored and counts[f"{c['file']}:{c['key']}"] == 1),
        }
        for c in config
    ]


async def security_state(
    hass: HomeAssistant, store: dict[str, Any], watcher: SecurityWatcher | None, options: Any, force: bool = False
) -> dict[str, Any]:
    """Everything the Security tab shows."""
    chosen = settings(options)
    bans, exposure = _bans(hass, watcher)
    if not chosen[CONF_TRACK_BANS]:
        # Not tracked: no ban listed nor counted; the exposure still tells whether the http component bans
        bans = []
    users, tokens = await _accounts(hass, chosen[CONF_TOKEN_DAYS])
    cached = store.get(CACHE_KEY)
    if force or not cached or time.time() - cached["at"] > CACHE_SECONDS:
        try:
            addons = await _addons(hass)
        except Exception as err:  # noqa: BLE001 - the Supervisor busy must not hide the rest
            _LOGGER.debug("Could not read the add-ons: %s", err)
            addons = cached["addons"] if cached else None
        config = await hass.async_add_executor_job(scan_config, hass.config.config_dir)
        try:
            certificates = await async_certificates(hass, chosen[CONF_CERT_DAYS])
        except Exception:  # noqa: BLE001 - a certificate that can't be read must not hide the rest
            _LOGGER.debug("Could not read the certificates", exc_info=True)
            certificates = cached.get("certificates", []) if cached else []
        cached = store[CACHE_KEY] = {
            "at": time.time(),
            "addons": addons,
            "config": config,
            "certificates": certificates,
        }
    allowed = set(chosen[CONF_ALLOWED_ADDONS])
    ignored_clear = set(chosen[CONF_IGNORED_CLEAR])
    ignored_mfa = set(chosen[CONF_IGNORED_MFA])
    addons = None if cached["addons"] is None else [{**a, "allowed": a["slug"] in allowed} for a in cached["addons"]]
    return {
        "refused": watcher.refused() if watcher else [],
        "bans": bans,
        "bans_tracked": chosen[CONF_TRACK_BANS],
        "exposure": exposure,
        "users": [{**u, "mfa_ignored": u["id"] in ignored_mfa} for u in users],
        "tokens": tokens,
        "addons": addons,
        "config": _clear_ignored(cached["config"], ignored_clear),
        # The ESPHome nodes and how their API is protected: shown, not counted as a problem of the instance
        "esphome": esphome_api(hass),
        "scanned_at": cached["at"],
        "token_unused_days": chosen[CONF_TOKEN_DAYS],
        "certificates": [
            {**c, "tone": cert_tone(c["days"], chosen[CONF_CERT_DAYS])} for c in cached.get("certificates", [])
        ],
        "certificate_days": chosen[CONF_CERT_DAYS],
        # None: not tracked (turned off in the settings)
        "outbound": watcher.outbound.state() if watcher and watcher.outbound else None,
    }

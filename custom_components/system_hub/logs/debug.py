"""Temporary diagnostics: debug logging for one integration, for a set time, then put back as it was.

Besides an integration (4.27.0), a session can follow an ESPHome device's own logs or an MQTT topic (4.43.0,
`sources.py`): same duration, same report, same redaction.

A session turns the integration's loggers (its own package and the libraries its manifest names) to DEBUG, keeps
what they write in memory (at most MAX_LINES lines) and, when its time is up or it is stopped, puts every level back
exactly as it found it. The report is the session's lines with addresses, e-mails, tokens and the integration's own
configuration values replaced. A restart ends a session too: the levels come back from the configuration.
"""

from __future__ import annotations

import logging
import re
from collections import deque
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.loader import IntegrationNotFound, async_get_integration
from homeassistant.util import dt as dt_util

from ..const import DOMAIN

DATA: Final = f"{DOMAIN}_debug_sessions"
MAX_LINES: Final = 20000
MIN_MINUTES: Final = 1
MAX_MINUTES: Final = 120
KEEP_DONE: Final = 5
REDACTED: Final = "[redacted]"

# What a report never shows, whatever the integration writes
_PATTERNS: Final = (
    re.compile(
        r"(?i)\b(bearer|token|access_token|refresh_token|api_key|apikey|password|passwd|secret|authorization)"
        r"(['\"]?\s*[:=]\s*['\"]?)([^\s'\",;}&]+)"
    ),
    re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b"),
    re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    re.compile(r"\b(?:[0-9A-Fa-f]{1,4}:){4,7}[0-9A-Fa-f]{1,4}\b"),
    re.compile(r"\b[A-Za-z0-9_\-]{32,}\b"),
)


class DebugError(Exception):
    """A session refused: its code is sent as the websocket error code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class _Collector(logging.Handler):
    """Keeps the formatted lines of the session's loggers."""

    def __init__(self, lines: deque[str]) -> None:
        super().__init__(logging.DEBUG)
        self.lines = lines
        self.setFormatter(logging.Formatter("%(asctime)s %(levelname)s (%(threadName)s) [%(name)s] %(message)s"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.lines.append(self.format(record))
        except Exception:  # noqa: BLE001 - a record that can't be formatted is skipped, never raised in its caller
            self.handleError(record)


def _set_level(logger: logging.Logger, level: int) -> None:
    """Sets a level even where the logger integration pins it: its loggers ignore setLevel for a configured name."""
    getattr(logger, "orig_setLevel", logger.setLevel)(level)


def roots(names: list[str]) -> list[str]:
    """The loggers to attach to: a child of another one in the list already reaches it."""
    out: list[str] = []
    for name in sorted(set(names)):
        if not any(name == r or name.startswith(f"{r}.") for r in out):
            out.append(name)
    return out


class Session:
    """One integration in debug, then its lines once it ended."""

    kind = "integration"

    def __init__(self, domain: str, loggers: list[str], minutes: int) -> None:
        self.domain = domain
        self.label = domain
        self.secrets_domain = domain
        self.loggers = roots(loggers)
        self.started: datetime = dt_util.utcnow()
        self.ends: datetime = self.started + timedelta(minutes=minutes)
        self.ended: datetime | None = None
        self.reason: str | None = None
        self.lines: deque[str] = deque(maxlen=MAX_LINES)
        self.written = 0
        self.levels: dict[str, int] = {}
        self._handler = _Collector(self.lines)
        self._unsub: Callable[[], None] | None = None

    def _attach(self, hass: HomeAssistant) -> None:
        for name in self.loggers:
            logger = logging.getLogger(name)
            self.levels[name] = logger.level
            _set_level(logger, logging.DEBUG)
            logger.addHandler(self._handler)

    def _detach(self) -> None:
        for name, level in self.levels.items():
            logger = logging.getLogger(name)
            logger.removeHandler(self._handler)
            _set_level(logger, level)

    def start(self, hass: HomeAssistant, on_end: Callable[[Session], None]) -> None:
        self._attach(hass)

        @callback
        def _due(_now: datetime) -> None:
            self._unsub = None
            self.stop("time_up")
            on_end(self)

        self._unsub = async_call_later(hass, (self.ends - self.started).total_seconds(), _due)

    def stop(self, reason: str) -> None:
        """Every level back as it was found, the collector removed."""
        if self.ended is not None:
            return
        if self._unsub is not None:
            self._unsub()
            self._unsub = None
        self._detach()
        self.ended = dt_util.utcnow()
        self.reason = reason

    def summary(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "kind": self.kind,
            "label": self.label,
            "loggers": self.loggers,
            "started": self.started.isoformat(),
            "ends": self.ends.isoformat(),
            "ended": self.ended.isoformat() if self.ended else None,
            "reason": self.reason,
            "lines": len(self.lines),
            "dropped": self.lines.maxlen is not None and len(self.lines) == self.lines.maxlen,
            "restored": {name: logging.getLevelName(level) for name, level in self.levels.items()},
        }


class Sessions:
    """The sessions running and the last ones ended, newest first."""

    def __init__(self) -> None:
        self.running: dict[str, Session] = {}
        self.done: list[Session] = []

    def ended(self, session: Session) -> None:
        self.running.pop(session.domain, None)
        self.done = [session, *[s for s in self.done if s.domain != session.domain]][:KEEP_DONE]

    def state(self) -> dict[str, Any]:
        return {
            "running": [s.summary() for s in self.running.values()],
            "done": [s.summary() for s in self.done],
            "max_minutes": MAX_MINUTES,
        }


def sessions(hass: HomeAssistant) -> Sessions:
    found = hass.data.get(DATA)
    if found is None:
        found = hass.data[DATA] = Sessions()
    return found


async def async_start(hass: HomeAssistant, domain: str, minutes: int) -> dict[str, Any]:
    """Debug logging for one integration for `minutes`, unless one runs for it already."""
    if not MIN_MINUTES <= minutes <= MAX_MINUTES:
        raise DebugError("bad_duration")
    found = sessions(hass)
    if domain in found.running:
        raise DebugError("running")
    try:
        integration = await async_get_integration(hass, domain)
    except IntegrationNotFound as err:
        raise DebugError("not_found") from err
    names = [integration.pkg_path, *(integration.loggers or [])]
    session = Session(domain, names, minutes)
    session.start(hass, found.ended)
    found.running[domain] = session
    return found.state()


@callback
def async_stop(hass: HomeAssistant, domain: str) -> dict[str, Any]:
    found = sessions(hass)
    session = found.running.get(domain)
    if session is None:
        raise DebugError("not_running")
    session.stop("stopped")
    found.ended(session)
    return found.state()


@callback
def async_stop_all(hass: HomeAssistant, reason: str = "unloaded") -> None:
    """Every session ended and its levels put back (System Hub unloaded)."""
    found = hass.data.get(DATA)
    if found is None:
        return
    for session in list(found.running.values()):
        session.stop(reason)
        found.ended(session)


def _secrets(hass: HomeAssistant, domain: str) -> set[str]:
    """The integration's own configuration values: host names, user names, keys."""
    out: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            for v in value.values():
                walk(v)
        elif isinstance(value, (list, tuple)):
            for v in value:
                walk(v)
        elif isinstance(value, str) and len(value) >= 6:
            out.add(value)

    for entry in hass.config_entries.async_entries(domain):
        walk(dict(entry.data))
        walk(dict(entry.options))
        if entry.unique_id:
            walk(str(entry.unique_id))
    return out


def redact(text: str, secrets: set[str]) -> str:
    for value in sorted(secrets, key=len, reverse=True):
        text = text.replace(value, REDACTED)
    first, *others = _PATTERNS
    text = first.sub(lambda m: f"{m.group(1)}{m.group(2)}{REDACTED}", text)
    for pattern in others:
        text = pattern.sub(REDACTED, text)
    return text


@callback
def async_report(hass: HomeAssistant, domain: str) -> dict[str, Any]:
    """The session's lines, redacted, with a header saying what was captured and what was put back."""
    found = sessions(hass)
    session = found.running.get(domain) or next((s for s in found.done if s.domain == domain), None)
    if session is None:
        raise DebugError("not_found")
    secrets = _secrets(hass, session.secrets_domain)
    summary = session.summary()
    header = [
        f"# System Hub debug session: {session.label}",
        f"# Home Assistant {HA_VERSION}",
        f"# {'Loggers: ' + ', '.join(session.loggers) if session.kind == 'integration' else 'Source: ' + session.kind}",
        f"# Started {summary['started']}, {'ended ' + summary['ended'] if session.ended else 'still running'}",
        f"# Levels put back: {', '.join(f'{k}={v}' for k, v in summary['restored'].items())}",
        f"# {len(session.lines)} lines{' (the oldest dropped)' if summary['dropped'] else ''}; "
        "addresses, e-mails, tokens and the integration's configuration values replaced by " + REDACTED,
        "",
    ]
    body = redact("\n".join(session.lines), secrets)
    stamp = session.started.strftime("%Y%m%d-%H%M")
    name = re.sub(r"[^\w.-]+", "_", session.label).strip("_") or session.kind
    return {"filename": f"system-hub-debug-{name}-{stamp}.log", "text": "\n".join(header) + body + "\n"}

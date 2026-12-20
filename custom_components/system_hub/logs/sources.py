"""More sources for a debug session (Logs → Debug sessions, 5.0.0): an ESPHome device's own logs, an MQTT topic.

- **ESPHome device**: its log lines, asked from the device through the connection Home Assistant already has with it,
  at DEBUG, for the session only. The level is the connection's: at the end it is put back to what the ESPHome
  integration asks for (its "subscribe to logs" option and its logger's level), or turned off. When the device
  reconnects (a reboot), its logs are asked for again and the session says so.
- **MQTT topic**: every message of a topic filter (`#` and `+` allowed), with its time, topic and payload (cut at
  MAX_PAYLOAD), at most MAX_MESSAGES kept.

Both end like an integration's session (time up, stopped, System Hub unloaded) and give the same redacted report.

**Retained messages**: what the broker keeps for a topic filter, read for a few seconds, then, confirmed, cleared one
topic at a time (an empty retained message, as the broker expects), only among those of the last preview.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections import deque
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from . import debug

_LOGGER = logging.getLogger(__name__)

MAX_PAYLOAD: Final = 500
MAX_MESSAGES: Final = 2000
RETAINED_SECONDS: Final = 2.0
MAX_RETAINED: Final = 500
# A preview of the retained messages is good for so long: clearing asks for a new one past it
RETAINED_VALID: Final = timedelta(minutes=10)
# How often an ESPHome session checks the device is still connected
ESPHOME_CHECK: Final = timedelta(seconds=15)
DATA_RETAINED: Final = f"{DOMAIN}_mqtt_retained"


def _stamp() -> str:
    return dt_util.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def _text(value: Any) -> str:
    return value.decode("utf-8", "backslashreplace") if isinstance(value, bytes) else str(value)


def _esphome_level(hass: HomeAssistant, entry: Any) -> Any:
    """The log level the ESPHome integration asks of a device: its own when "subscribe to logs" is on, else none."""
    from aioesphomeapi import LogLevel  # noqa: PLC0415 - only with ESPHome

    if not (getattr(entry, "options", None) or {}).get("subscribe_logs"):
        return LogLevel.LOG_LEVEL_NONE
    levels = {
        logging.NOTSET: LogLevel.LOG_LEVEL_VERY_VERBOSE,
        logging.DEBUG: LogLevel.LOG_LEVEL_VERY_VERBOSE,
        logging.INFO: LogLevel.LOG_LEVEL_CONFIG,
        logging.WARNING: LogLevel.LOG_LEVEL_WARN,
    }
    return levels.get(
        logging.getLogger("homeassistant.components.esphome").getEffectiveLevel(), LogLevel.LOG_LEVEL_ERROR
    )


class EsphomeSession(debug.Session):
    """An ESPHome device's own log lines, for the session only."""

    kind = "esphome"

    def __init__(self, entry_id: str, title: str, minutes: int) -> None:
        super().__init__(f"esphome:{entry_id}", [], minutes)
        self.entry_id = entry_id
        self.label = title
        self.secrets_domain = "esphome"
        self._cancel: Any = None
        self._watch: Any = None
        self._client: Any = None
        self._hass: HomeAssistant | None = None
        self._available = True

    def _on_log(self, msg: Any) -> None:
        for line in _text(msg.message).splitlines():
            self.lines.append(f"{_stamp()} {line}")

    def _subscribe(self) -> None:
        from aioesphomeapi import LogLevel  # noqa: PLC0415 - only with ESPHome

        self._cancel = self._client.subscribe_logs(self._on_log, log_level=LogLevel.LOG_LEVEL_DEBUG)

    def _attach(self, hass: HomeAssistant) -> None:
        entry = hass.config_entries.async_get_entry(self.entry_id)
        data = getattr(entry, "runtime_data", None)
        client = getattr(data, "client", None)
        if client is None:
            raise debug.DebugError("not_connected")
        self._hass, self._client = hass, client
        self._subscribe()

        @callback
        def _check(_now: datetime) -> None:
            # A reconnection drops the subscription: asked for again once the device is back
            available = bool(getattr(data, "available", True))
            if available == self._available:
                return
            self._available = available
            if not available:
                self.lines.append(f"{_stamp()} --- device disconnected")
                return
            self.lines.append(f"{_stamp()} --- device reconnected: its logs are followed again")
            # The subscription of the old connection may refuse to cancel: gone with it anyway
            if self._cancel is not None:
                with contextlib.suppress(Exception):
                    self._cancel()
                self._cancel = None
            try:
                self._subscribe()
            except Exception:  # noqa: BLE001 - gone again: the next check tries once more
                self._available = False

        self._watch = async_track_time_interval(hass, _check, ESPHOME_CHECK)

    def _detach(self) -> None:
        if self._watch is not None:
            self._watch()
            self._watch = None
        if self._cancel is None:
            return
        try:
            self._cancel()
            # The level is the connection's: put back what the ESPHome integration asks for, or none
            entry = self._hass.config_entries.async_get_entry(self.entry_id) if self._hass else None
            restore = self._client.subscribe_logs(lambda _msg: None, log_level=_esphome_level(self._hass, entry))
            restore()
        except Exception:  # noqa: BLE001 - the device may be gone already
            _LOGGER.debug("Could not stop the ESPHome logs of %s", self.label, exc_info=True)
        self._cancel = None


class MqttSession(debug.Session):
    """Every message of an MQTT topic filter, for the session only."""

    kind = "mqtt"

    def __init__(self, topic: str, minutes: int) -> None:
        super().__init__(f"mqtt:{topic}", [], minutes)
        self.topic = topic
        self.label = topic
        self.secrets_domain = "mqtt"
        self._unsub: Any = None
        self.lines = deque(maxlen=MAX_MESSAGES)

    def _attach(self, hass: HomeAssistant) -> None:
        # Subscribed in the event loop, right after start() returns
        self._hass = hass

    async def async_subscribe(self) -> None:
        from homeassistant.components import mqtt  # noqa: PLC0415

        @callback
        def _on_message(msg: Any) -> None:
            payload = _text(msg.payload)
            if len(payload) > MAX_PAYLOAD:
                payload = payload[:MAX_PAYLOAD] + "…"
            self.lines.append(f"{_stamp()} {msg.topic}{' (retained)' if msg.retain else ''} {payload}")

        self._unsub = await mqtt.async_subscribe(self._hass, self.topic, _on_message, qos=0)

    def _detach(self) -> None:
        if self._unsub is not None:
            self._unsub()
            self._unsub = None


def _mqtt_ready(hass: HomeAssistant) -> bool:
    return "mqtt" in hass.config.components and bool(hass.config_entries.async_entries("mqtt"))


def valid_topic(topic: str) -> bool:
    """A topic filter MQTT takes: no empty level, `#` only last, `+` alone in its level."""
    if not topic or len(topic) > 256 or "\x00" in topic:
        return False
    levels = topic.split("/")
    for index, level in enumerate(levels):
        if "#" in level and (level != "#" or index != len(levels) - 1):
            return False
        if "+" in level and level != "+":
            return False
    return True


async def async_start(hass: HomeAssistant, kind: str, target: str, minutes: int) -> dict[str, Any]:
    """A session on an ESPHome device (its config entry) or an MQTT topic filter."""
    if not debug.MIN_MINUTES <= minutes <= debug.MAX_MINUTES:
        raise debug.DebugError("bad_duration")
    found = debug.sessions(hass)
    if kind == "esphome":
        entry = hass.config_entries.async_get_entry(target)
        if entry is None or entry.domain != "esphome":
            raise debug.DebugError("not_found")
        session: debug.Session = EsphomeSession(entry.entry_id, entry.title, minutes)
    elif kind == "mqtt":
        if not _mqtt_ready(hass):
            raise debug.DebugError("not_found")
        if not valid_topic(target):
            raise debug.DebugError("bad_topic")
        session = MqttSession(target, minutes)
    else:
        raise debug.DebugError("not_found")
    if session.domain in found.running:
        raise debug.DebugError("running")
    try:
        session.start(hass, found.ended)
        if isinstance(session, MqttSession):
            await session.async_subscribe()
    except debug.DebugError:
        session.stop("failed")
        raise
    except Exception as err:  # noqa: BLE001 - the source refused (device offline, broker down)
        session.stop("failed")
        _LOGGER.debug("Debug source %s refused", session.domain, exc_info=True)
        raise debug.DebugError("not_connected") from err
    found.running[session.domain] = session
    return found.state()


async def async_retained(hass: HomeAssistant, topic: str) -> dict[str, Any]:
    """The retained messages of a topic filter, read for a few seconds; kept as the last preview."""
    if not _mqtt_ready(hass):
        raise debug.DebugError("not_found")
    if not valid_topic(topic):
        raise debug.DebugError("bad_topic")
    from homeassistant.components import mqtt  # noqa: PLC0415

    found: dict[str, dict[str, Any]] = {}

    @callback
    def _on_message(msg: Any) -> None:
        if not msg.retain or len(found) >= MAX_RETAINED:
            return
        payload = _text(msg.payload)
        if payload == "":
            return
        found[msg.topic] = {"topic": msg.topic, "payload": payload[:120], "size": len(payload)}

    unsub = await mqtt.async_subscribe(hass, topic, _on_message, qos=0)
    try:
        await asyncio.sleep(RETAINED_SECONDS)
    finally:
        unsub()
    topics = sorted(found.values(), key=lambda m: m["topic"])
    hass.data[DATA_RETAINED] = {"filter": topic, "topics": {m["topic"] for m in topics}, "at": dt_util.utcnow()}
    return {"filter": topic, "messages": topics, "truncated": len(found) >= MAX_RETAINED}


async def async_clear_retained(hass: HomeAssistant, topic: str, topics: list[str]) -> dict[str, list[str]]:
    """Clears the retained messages asked for, only among those of the last preview of the same filter: those cleared
    and those that failed (a publish refused stops nothing; the others are still cleared)."""
    if not _mqtt_ready(hass):
        raise debug.DebugError("not_found")
    last = hass.data.get(DATA_RETAINED)
    if not last or last["filter"] != topic or dt_util.utcnow() - last["at"] > RETAINED_VALID:
        raise debug.DebugError("preview_first")
    from homeassistant.components import mqtt  # noqa: PLC0415

    cleared, failed = [], []
    for name in dict.fromkeys(topics):
        if name not in last["topics"]:
            continue
        try:
            await mqtt.async_publish(hass, name, "", qos=0, retain=True)
        except Exception:  # noqa: BLE001 - one topic refused: said, the others still cleared
            _LOGGER.warning("Could not clear the retained message of %s", name, exc_info=True)
            failed.append(name)
            continue
        cleared.append(name)
    last["topics"] -= set(cleared)
    return {"cleared": cleared, "failed": failed}

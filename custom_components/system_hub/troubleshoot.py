"""Targeted troubleshooting for one device (House dialog).

A check of the device itself and, where its integration offers one, a deeper step for that device alone: a Matter
ping and interview, a Z-Wave ping and re-interview, a Zigbee (ZHA) read of the device's Basic cluster and
reconfiguration, otherwise a connection opened to the device's own address on the local network (5.0.0), its
entities asked for a fresh value and, when the config entry holds this device alone, the entry reloaded. A reload
that would also restart other devices is not offered: it says how many. Every outcome is kept, the last ten per device.
"""

from __future__ import annotations

import asyncio
import contextlib
import ipaddress
import re
import time
from typing import Any, Final
from urllib.parse import urlsplit

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .registry_compat import device_entry_ids

STORAGE_KEY: Final = f"{DOMAIN}.troubleshoot"
STORAGE_VERSION: Final = 1
KEEP: Final = 10
KEEP_DEVICES: Final = 200
# How long a check waits for the device to answer before reading its entities again
SETTLE: Final = 8.0
# How long a connection to the device's address may take
REACH_TIMEOUT: Final = 3.0
# Where the integrations keep a device's address in their config entry
HOST_KEYS: Final = ("host", "ip_address", "ip", "address")
LOCAL_SUFFIXES: Final = (".local", ".lan", ".home", ".home.arpa", ".internal", ".localdomain")

# The outcomes, the same for a step run here and one the panel ran through the integration's own command
RESULTS: Final = ("ok", "recovered", "still_down", "started", "no_answer", "failed")
DATA: Final = f"{DOMAIN}_troubleshoot"


class TroubleshootError(Exception):
    """A step refused: its code is sent as the websocket error code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _device(hass: HomeAssistant, device_id: str) -> dr.DeviceEntry:
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        raise TroubleshootError("not_found")
    return device


def _entities(hass: HomeAssistant, device_id: str) -> list[er.RegistryEntry]:
    return [e for e in er.async_entries_for_device(er.async_get(hass), device_id) if not e.disabled_by]


def _down(hass: HomeAssistant, device_id: str) -> tuple[int, int]:
    """How many of the device's entities are unavailable, out of how many it has with a state."""
    states = [hass.states.get(e.entity_id) for e in _entities(hass, device_id)]
    states = [s for s in states if s is not None]
    return sum(s.state == STATE_UNAVAILABLE for s in states), len(states)


def _domains(hass: HomeAssistant, device: dr.DeviceEntry) -> dict[str, str]:
    """The integrations the device comes from, each with its config entry."""
    out: dict[str, str] = {}
    for entry_id in device_entry_ids(device):
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is not None:
            out.setdefault(entry.domain, entry_id)
    return out


def _zwave_ping(hass: HomeAssistant, device_id: str) -> str | None:
    """The Z-Wave Ping button of the device, if it has one enabled."""
    for e in _entities(hass, device_id):
        if e.platform == "zwave_js" and e.domain == "button" and str(e.unique_id).endswith(".ping"):
            return e.entity_id
    return None


def _zha_ieee(device: dr.DeviceEntry) -> str | None:
    """The IEEE address ZHA knows the device by."""
    for domain, *rest in device.identifiers:
        if domain == "zha" and rest:
            return str(rest[0])
    return None


HOSTNAME = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")


def _local(host: str) -> bool:
    """An address of the local network: a private or link-local IP, a bare name or a local suffix — never a cloud
    service, which would say nothing about the device."""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        name = host.lower().rstrip(".")
        # A host name only: not a URL, nor a host with its port
        return bool(HOSTNAME.match(name)) and ("." not in name or name.endswith(LOCAL_SUFFIXES))
    return (ip.is_private or ip.is_link_local) and not ip.is_loopback and not ip.is_unspecified


def _address(hass: HomeAssistant, device: dr.DeviceEntry, domains: dict[str, str]) -> tuple[str, int] | None:
    """The device's own address and a port: its config entry's host when the entry holds it alone (else that host is
    a hub's), otherwise its configuration URL."""
    if len(domains) == 1:
        entry_id = next(iter(domains.values()))
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is not None and not _shared(hass, entry_id, device.id):
            host = next(
                (
                    str(entry.data[k]).strip("[]")
                    for k in HOST_KEYS
                    if isinstance(entry.data.get(k), str) and entry.data[k]
                ),
                None,
            )
            if host and _local(host):
                port = entry.data.get("port")
                return host, port if isinstance(port, int) and 0 < port < 65536 else 80
    url = device.configuration_url or ""
    if url.startswith(("http://", "https://")):
        parts = urlsplit(url)
        try:
            port = parts.port
        except ValueError:
            return None
        if parts.hostname and _local(parts.hostname):
            return parts.hostname, port or (443 if parts.scheme == "https" else 80)
    return None


async def _reach(host: str, port: int, timeout: float = REACH_TIMEOUT) -> tuple[bool, int | None]:
    """Opens a connection to the device itself: accepted or refused, the device answered; nothing within the time,
    or no route, it did not. With the milliseconds it took."""
    start = time.monotonic()
    try:
        _, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
    except ConnectionRefusedError:
        return True, round((time.monotonic() - start) * 1000)
    except (TimeoutError, OSError):
        return False, None
    writer.close()
    with contextlib.suppress(OSError):
        await writer.wait_closed()
    return True, round((time.monotonic() - start) * 1000)


def _shared(hass: HomeAssistant, entry_id: str, device_id: str) -> int:
    """How many other devices a reload of this config entry would restart."""
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry_id)
    return sum(d.id != device_id for d in devices)


@callback
def async_steps(hass: HomeAssistant, device_id: str) -> tuple[list[dict[str, Any]], int]:
    """The steps offered for a device, then how many devices a reload would also restart (0: none or offered)."""
    device = _device(hass, device_id)
    domains = _domains(hass, device)
    steps: list[dict[str, Any]] = []
    shared = 0
    if "matter" in domains:
        steps.append({"id": "matter_ping", "kind": "check", "ws": {"type": "matter/ping_node", "device_id": device_id}})
        steps.append(
            {"id": "matter_interview", "kind": "deep", "ws": {"type": "matter/interview_node", "device_id": device_id}}
        )
        return steps, shared
    if "zwave_js" in domains:
        if _zwave_ping(hass, device_id):
            steps.append({"id": "zwave_ping", "kind": "check"})
        steps.append(
            {
                "id": "zwave_interview",
                "kind": "deep",
                "subscribe": {"type": "zwave_js/refresh_node_info", "device_id": device_id},
            }
        )
        return steps, shared
    if "zha" in domains and (ieee := _zha_ieee(device)):
        # A read of the Basic cluster that reaches the device (ZHA reads it again, not from its cache); the endpoint
        # comes from zha/devices/clusters. Then its bindings and reporting set up again, event by event.
        steps.append({"id": "zha_read", "kind": "check", "zha": {"ieee": ieee}})
        steps.append(
            {"id": "zha_reconfigure", "kind": "deep", "subscribe": {"type": "zha/devices/reconfigure", "ieee": ieee}}
        )
        return steps, shared
    if (address := _address(hass, device, domains)) is not None:
        # The device itself on the network, for the integrations with no ping of their own
        steps.append({"id": "reach", "kind": "check", "address": f"{address[0]}:{address[1]}"})
    if _entities(hass, device_id):
        steps.append({"id": "refresh", "kind": "check"})
    if len(domains) == 1:
        entry_id = next(iter(domains.values()))
        shared = _shared(hass, entry_id, device_id)
        if not shared:
            steps.append({"id": "reload", "kind": "deep"})
    return steps, shared


def _step(hass: HomeAssistant, device_id: str, step_id: str) -> dict[str, Any]:
    steps, _ = async_steps(hass, device_id)
    for step in steps:
        if step["id"] == step_id:
            return step
    raise TroubleshootError("not_offered")


def _by_integration(step: dict[str, Any]) -> bool:
    """A step the panel runs through the integration's own command."""
    return any(key in step for key in ("ws", "subscribe", "zha"))


class Journal:
    """The outcomes kept per device, newest first."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.data: dict[str, list[dict[str, Any]]] | None = None

    async def load(self) -> dict[str, list[dict[str, Any]]]:
        if self.data is None:
            stored = await self.store.async_load()
            self.data = (stored or {}).get("devices", {})
        return self.data

    async def add(self, device_id: str, outcome: dict[str, Any]) -> None:
        data = await self.load()
        data[device_id] = [outcome, *data.get(device_id, [])][:KEEP]
        if len(data) > KEEP_DEVICES:
            latest = sorted(data, key=lambda d: data[d][0]["at"], reverse=True)[:KEEP_DEVICES]
            self.data = data = {d: data[d] for d in latest}
        self.store.async_delay_save(lambda: {"devices": data}, 1)


def _journal(hass: HomeAssistant) -> Journal:
    journal = hass.data.get(DATA)
    if journal is None:
        journal = hass.data[DATA] = Journal(hass)
    return journal


async def async_plan(hass: HomeAssistant, device_id: str) -> dict[str, Any]:
    """The steps for a device and what came of the last ones."""
    steps, shared = async_steps(hass, device_id)
    down, total = _down(hass, device_id)
    history = (await _journal(hass).load()).get(device_id, [])
    return {"steps": steps, "reload_shared": shared, "down": down, "total": total, "history": history}


def _outcome(step: str, before: int, after: int, total: int) -> dict[str, Any]:
    result = "still_down" if after else "recovered" if before else "ok"
    return {
        "at": dt_util.utcnow().isoformat(),
        "step": step,
        "result": result,
        "before": before,
        "after": after,
        "total": total,
    }


def _failed(step: str, error: str) -> dict[str, Any]:
    return {"at": dt_util.utcnow().isoformat(), "step": step, "result": "failed", "error": error[:200]}


async def async_run(hass: HomeAssistant, device_id: str, step_id: str, settle: float = SETTLE) -> dict[str, Any]:
    """Runs a step that needs no integration command of its own, then reads the device's entities again."""
    step = _step(hass, device_id, step_id)
    if _by_integration(step):
        raise TroubleshootError("not_offered")
    if step_id == "reach":
        address = _address(hass, _device(hass, device_id), _domains(hass, _device(hass, device_id)))
        if address is None:
            raise TroubleshootError("not_offered")
        answered, ms = await _reach(*address)
        down, total = _down(hass, device_id)
        outcome = {
            "at": dt_util.utcnow().isoformat(),
            "step": step_id,
            "result": "ok" if answered else "no_answer",
            "address": f"{address[0]}:{address[1]}",
            "after": down,
            "total": total,
        }
        if ms is not None:
            outcome["ms"] = ms
        await _journal(hass).add(device_id, outcome)
        return outcome
    before, _ = _down(hass, device_id)
    try:
        if step_id == "zwave_ping":
            button = _zwave_ping(hass, device_id)
            await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
        elif step_id == "refresh":
            ids = [e.entity_id for e in _entities(hass, device_id)]
            await hass.services.async_call("homeassistant", "update_entity", {"entity_id": ids}, blocking=True)
        else:
            entry_id = next(iter(_domains(hass, _device(hass, device_id)).values()))
            if not await hass.config_entries.async_reload(entry_id):
                raise TroubleshootError("reload_failed")
    except TroubleshootError as err:
        outcome = _failed(step_id, err.code)
    except Exception as err:  # noqa: BLE001 - whatever the integration raises is the outcome
        outcome = _failed(step_id, str(err) or type(err).__name__)
    else:
        await asyncio.sleep(settle)
        after, total = _down(hass, device_id)
        outcome = _outcome(step_id, before, after, total)
    await _journal(hass).add(device_id, outcome)
    return outcome


async def async_record(
    hass: HomeAssistant, device_id: str, step_id: str, result: str, error: str | None = None
) -> dict[str, Any]:
    """Keeps the outcome of a step the panel ran through the integration's own command."""
    step = _step(hass, device_id, step_id)
    if not _by_integration(step):
        raise TroubleshootError("not_offered")
    if result not in RESULTS:
        raise TroubleshootError("bad_result")
    down, total = _down(hass, device_id)
    outcome: dict[str, Any] = {
        "at": dt_util.utcnow().isoformat(),
        "step": step_id,
        "result": result,
        "after": down,
        "total": total,
    }
    if error:
        outcome["error"] = error[:200]
    await _journal(hass).add(device_id, outcome)
    return outcome

"""Silent devices module, Bluetooth network view: the scanners and who hears each Bluetooth device, read on demand.

Home Assistant's Bluetooth integration knows its scanners (its own adapters and the Bluetooth proxies), their scan mode
and connection slots, and, for each scanner, the last advertisement of every address it heard with its RSSI. The
Bluetooth devices are the device registry's devices with a Bluetooth connection: for each, the scanner Home Assistant
uses (its last advertisement's source), every scanner that heard it and whether Home Assistant still counts it present.
The times are those Home Assistant keeps for each advertisement received, even one whose content did not change (what
it passes on to subscribers changes only with the content). The other addresses heard are only counted. Nothing is
stored and nothing is subscribed to: everything is read when the panel asks.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from ..registry_compat import all_devices


def _mac(value: Any) -> str:
    """'aa:bb:cc:dd:ee:ff' → 'AA:BB:CC:DD:EE:FF'; anything else in upper case."""
    text = str(value or "").strip()
    digits = "".join(c for c in text if c.isalnum())
    if len(digits) == 12 and all(c in "0123456789abcdefABCDEF:-" for c in text):
        return ":".join(digits[i : i + 2] for i in range(0, 12, 2)).upper()
    return text.upper()


def _enum(value: Any) -> str | None:
    return getattr(value, "value", value) if value is not None else None


def _scanner(scanner: Any) -> dict[str, Any]:
    """A scanner: its source, name, adapter, type (usb, uart, remote), scan mode and connection slots."""
    details = getattr(scanner, "details", None)
    try:
        slots = scanner.get_allocations()
    except (AttributeError, NotImplementedError):
        slots = None
    return {
        "source": _mac(scanner.source),
        "name": str(getattr(scanner, "name", "") or scanner.source),
        "adapter": getattr(scanner, "adapter", None),
        "scanner_type": _enum(getattr(details, "scanner_type", None)),
        "connectable": bool(getattr(scanner, "connectable", False)),
        "mode": _enum(getattr(scanner, "current_mode", None) or getattr(scanner, "requested_mode", None)),
        "slots": getattr(slots, "slots", None),
        "free": getattr(slots, "free", None),
        "allocated": [_mac(a) for a in getattr(slots, "allocated", None) or []],
        "online": bool(getattr(scanner, "scanning", True)),
    }


def bluetooth_macs(device: Any) -> list[str]:
    """A device's Bluetooth addresses (its Bluetooth connections)."""
    return [_mac(m) for kind, m in getattr(device, "connections", ()) if kind == dr.CONNECTION_BLUETOOTH]


def scanner_sources(hass: HomeAssistant) -> set[str]:
    """The addresses Home Assistant's Bluetooth scanners hear with: the running scanners (its own adapters and the
    Bluetooth proxies) and the adapters it has an entry for, offline ones too. A device of the registry holding one of
    them as a Bluetooth connection is that scanner (Home Assistant registers its adapters so, ESPHome adds a proxy's
    Bluetooth address to its device), not a Bluetooth device: it never advertises."""
    if "bluetooth" not in hass.config.components:
        return set()
    from homeassistant.components import bluetooth  # noqa: PLC0415

    sources = {_mac(s.source) for s in bluetooth.async_current_scanners(hass)}
    for entry in hass.config_entries.async_entries("bluetooth"):
        source = _mac(entry.unique_id)
        if len(source) == 17 and not entry.disabled_by:
            sources.add(source)
    return sources


def bluetooth_presence(hass: HomeAssistant) -> Any:
    """For the Silent devices list: a function giving, for a device's Bluetooth addresses, whether Home Assistant still
    counts it present, when it last heard it (any scanner, even an advertisement whose content did not change) and its
    RSSI; None when Bluetooth is not loaded."""
    if "bluetooth" not in hass.config.components:
        return None
    from bluetooth_data_tools import monotonic_time_coarse  # noqa: PLC0415 - Bluetooth is optional
    from homeassistant.components import bluetooth  # noqa: PLC0415

    now = monotonic_time_coarse()
    utc = dt_util.utcnow()
    stamps = [s.discovered_device_timestamps for s in bluetooth.async_current_scanners(hass)]

    def presence(macs: list[str]) -> tuple[bool, Any, int | None]:
        present = any(bluetooth.async_address_present(hass, mac, connectable=False) for mac in macs)
        last = None
        rssi = None
        for mac in macs:
            info = bluetooth.async_last_service_info(hass, mac, connectable=False)
            heard = [info.time] if info else []
            heard += [t for times in stamps if (t := times.get(mac) or times.get(mac.lower()))]
            if heard and (last is None or max(heard) > last):
                last = max(heard)
                rssi = info.rssi if info else rssi
        return present, (utc - timedelta(seconds=max(0.0, now - last))) if last else None, rssi

    return presence


def bluetooth_state(hass: HomeAssistant) -> dict[str, Any]:
    """The scanners, the Bluetooth devices with who hears them, and how many other addresses are heard."""
    if "bluetooth" not in hass.config.components:
        return {"available": False, "scanners": [], "devices": [], "unknown": 0}
    from bluetooth_data_tools import monotonic_time_coarse  # noqa: PLC0415 - Bluetooth is optional
    from homeassistant.components import bluetooth  # noqa: PLC0415

    now = monotonic_time_coarse()
    utc = dt_util.utcnow()

    def when(stamp: float | None) -> str | None:
        return (utc - timedelta(seconds=max(0.0, now - stamp))).isoformat() if stamp else None

    scanners = bluetooth.async_current_scanners(hass)
    found = [_scanner(s) for s in scanners]
    sources = {s["source"] for s in found}
    # An adapter Home Assistant has an entry for but no scanner running: offline
    for entry in hass.config_entries.async_entries("bluetooth"):
        source = _mac(entry.unique_id)
        if len(source) == 17 and source not in sources and not entry.disabled_by:
            found.append(
                {"source": source, "name": entry.title, "scanner_type": None, "online": False, "allocated": []}
            )
            sources.add(source)
    stamps = [(s, s.discovered_device_timestamps) for s in scanners]
    known: set[str] = set()
    devices = []
    for device in all_devices(dr.async_get(hass)):
        if device.disabled_by:
            continue
        macs = bluetooth_macs(device)
        if not macs or any(m in sources for m in macs):
            continue
        known.update(macs)
        for mac in macs:
            hears = []
            for scanner, times in stamps:
                stamp = times.get(mac) or times.get(mac.lower())
                adv = scanner.get_discovered_device_advertisement_data(mac) if stamp else None
                if adv is not None:
                    hears.append({"source": _mac(scanner.source), "rssi": adv[1].rssi, "last_seen": when(stamp)})
            last = bluetooth.async_last_service_info(hass, mac, connectable=False)
            if last is None and not hears:
                continue
            hears.sort(key=lambda h: -(h["rssi"] if h["rssi"] is not None else -999))
            # Heard last by any scanner: the one Home Assistant prefers can keep an older advertisement
            stamp = max([last.time] if last else [], default=0.0)
            stamp = max([stamp, *(times.get(mac) or times.get(mac.lower()) or 0 for _, times in stamps)])
            devices.append(
                {
                    "address": mac,
                    "source": _mac(last.source) if last else hears[0]["source"],
                    "rssi": last.rssi if last else hears[0]["rssi"],
                    "last_seen": when(stamp),
                    # Gone only when Home Assistant says so: its delay follows each device's advertising interval
                    "present": bluetooth.async_address_present(hass, mac, connectable=False),
                    "hears": hears,
                }
            )
    heard = {_mac(info.address) for info in bluetooth.async_discovered_service_info(hass, connectable=False)}
    return {"available": True, "scanners": found, "devices": devices, "unknown": len(heard - known - sources)}

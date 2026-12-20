"""Which channels each kind of alert is sent on, and the `system_hub_alert` event fired for every alert (3.25.0).

The monitoring itself never depends on this: lists, counters and history stay up to date whatever is chosen. Each
kind of alert can go to a persistent notification, to the module's notify actions ("mobile"), to both or to neither;
both by default, as before. The event is fired for every alert raised, even one sent nowhere, so an automation can
take over. A maintenance still holds everything back, as before (the event too: nothing was raised).
"""

from __future__ import annotations

from typing import Any, Final

from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, MODULE_BATTERIES, MODULE_CONTAINERS, MODULE_ORPHANS, MODULE_SECURITY, MODULE_WATCHDOG

CONF_NOTIFICATIONS: Final = "notifications"
EVENT_ALERT: Final = f"{DOMAIN}_alert"
PERSISTENT: Final = "persistent"
MOBILE: Final = "mobile"

# Kind of alert → its module, its severity and the channels it can use. A container back only clears its persistent
# notification (none is made for it), so it has the mobile channel alone.
ALERTS: Final[dict[str, tuple[str, str, tuple[str, ...]]]] = {
    "batteries_reminder": (MODULE_BATTERIES, "warning", (PERSISTENT, MOBILE)),
    "watchdog_recovered": (MODULE_WATCHDOG, "info", (PERSISTENT, MOBILE)),
    "watchdog_failed": (MODULE_WATCHDOG, "warning", (PERSISTENT, MOBILE)),
    "watchdog_gave_up": (MODULE_WATCHDOG, "error", (PERSISTENT, MOBILE)),
    "containers_down": (MODULE_CONTAINERS, "error", (PERSISTENT, MOBILE)),
    "containers_back": (MODULE_CONTAINERS, "info", (MOBILE,)),
    "security_refused": (MODULE_SECURITY, "error", (PERSISTENT, MOBILE)),
    # Cleanup findings (4.20.0): a persistent notification, and the event for an automation to forward
    "cleanup_appeared": (MODULE_ORPHANS, "warning", (PERSISTENT,)),
    "cleanup_returned": (MODULE_ORPHANS, "warning", (PERSISTENT,)),
    "cleanup_cleared": (MODULE_ORPHANS, "info", (PERSISTENT,)),
}
# Off until chosen: a finding cleared is good news, not worth a notification by default
DEFAULT_OFF: Final = frozenset({"cleanup_cleared"})

# The Sentinel's notifications by kind of alert: a recovery, an attempt that failed, giving up
WATCHDOG_ALERTS: Final = {
    "reloaded": "watchdog_recovered",
    "power_cycled": "watchdog_recovered",
    "reload_failed": "watchdog_failed",
    "power_cycle_failed": "watchdog_failed",
    "gave_up": "watchdog_gave_up",
    "power_cycle_gave_up": "watchdog_gave_up",
}


def settings(raw: Any) -> dict[str, dict[str, bool]]:
    """Every kind of alert with its channels: what the options say, on for the rest (the behaviour before 3.25.0)."""
    raw = raw if isinstance(raw, dict) else {}
    chosen: dict[str, dict[str, bool]] = {}
    for kind, (_module, _severity, channels) in ALERTS.items():
        saved = raw.get(kind) if isinstance(raw.get(kind), dict) else {}
        chosen[kind] = {channel: bool(saved.get(channel, kind not in DEFAULT_OFF)) for channel in channels}
    return chosen


def _options(hass: HomeAssistant) -> dict[str, Any]:
    # System Hub's single entry, whatever its state: during its setup or a reload, the choices still hold
    entries = hass.config_entries.async_entries(DOMAIN)
    return dict(entries[0].options) if entries else {}


def wants(hass: HomeAssistant, kind: str, channel: str) -> bool:
    """Whether this kind of alert goes to this channel now (read at each alert: a change needs no reload)."""
    return settings(_options(hass).get(CONF_NOTIFICATIONS)).get(kind, {}).get(channel, kind not in DEFAULT_OFF)


@callback
def async_fire(
    hass: HomeAssistant,
    kind: str,
    title: str,
    message: str,
    notify_services: list[str] | None = None,
    **details: Any,
) -> None:
    """The event of an alert, sent on its channels or not.

    `quiet` says the phone gets it at the end of the quiet hours: only for a kind with a mobile channel, turned on, and
    notify actions to send it with (none given: nothing goes to the phone, so nothing waits)."""
    from . import quiet_hours  # noqa: PLC0415 - quiet_hours reads the channels here

    module, severity, channels = ALERTS[kind]
    mobile = wants(hass, kind, MOBILE)
    held = MOBILE in channels and mobile and bool(notify_services) and quiet_hours.holds(hass, kind)
    hass.bus.async_fire(
        EVENT_ALERT,
        {
            "kind": kind,
            "module": module,
            "severity": severity,
            "title": title,
            "message": message,
            PERSISTENT: wants(hass, kind, PERSISTENT) if PERSISTENT in ALERTS[kind][2] else False,
            MOBILE: mobile,
            # Sent to the phone at the end of the quiet hours rather than now
            "quiet": held,
            **details,
        },
    )

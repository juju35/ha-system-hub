"""Notify actions shared by the modules: the choices offered in the options, and sending to them."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)
# A notifier that doesn't answer in this time is left behind: it must not hold up the module that sends
NOTIFY_TIMEOUT = timedelta(seconds=30)


def notify_choices(hass: HomeAssistant, current: list[str]) -> list[str]:
    """The notify actions to offer (`notify.…`), the ones already chosen kept even when gone since."""
    return sorted(
        {f"notify.{name}" for name in hass.services.async_services_for_domain("notify")}
        - {"notify.send_message", "notify.persistent_notification"}
        | set(current)
    )


async def async_send_notify(hass: HomeAssistant, services: list[str], title: str, message: str) -> None:
    """Send to every notify action chosen; a missing or broken one is logged and skipped."""
    for service in services:
        name = service.removeprefix("notify.")
        if not hass.services.has_service("notify", name):
            _LOGGER.warning("Notify action notify.%s not found", name)
            continue
        try:
            async with asyncio.timeout(NOTIFY_TIMEOUT.total_seconds()):
                await hass.services.async_call("notify", name, {"title": title, "message": message}, blocking=True)
        except TimeoutError:
            _LOGGER.warning("Sending the notification with notify.%s didn't finish within %s", name, NOTIFY_TIMEOUT)
        except Exception:  # noqa: BLE001 - a broken notifier must not stop the others
            _LOGGER.exception("Sending the notification with notify.%s failed", name)

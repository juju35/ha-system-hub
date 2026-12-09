"""Tests of the channels chosen for each kind of alert and of the system_hub_alert event (3.25.0)."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components import persistent_notification
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.system_hub import alerts
from custom_components.system_hub.batteries.const import NOTIFICATION_ID as BATTERIES_NOTIFICATION
from custom_components.system_hub.const import DOMAIN

from .conftest import add_battery, add_integration

PHONE = "notify.mobile_app_phone"
LAST = "sensor.system_hub_batteries_last_notification"
BATTERIES = {
    "threshold": 20,
    "duration": 0,
    "morning_time": "09:00:00",
    "evening_time": "19:00:00",
    "notify_services": [PHONE],
    "ignored_entities": [],
    "ignored_integrations": ["mobile_app"],
}
WATCHDOG = {
    "scan_interval": 5,
    "grace_period": 15,
    "max_reloads": 3,
    "ignored_integrations": [],
    "notify_services": [PHONE],
}


async def _setup(hass: HomeAssistant, modules: list[str], **options) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, options={"modules": modules, **options})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _notifications(hass: HomeAssistant) -> dict:
    return persistent_notification._async_get_or_create_notifications(hass)


def _at(freezer: FrozenDateTimeFactory, when: str) -> None:
    freezer.move_to(dt_util.as_utc(dt_util.parse_datetime(when).replace(tzinfo=dt_util.get_default_time_zone())))


def test_settings_default_to_every_channel() -> None:
    """Nothing saved (before 3.25.0): every kind on every channel it has, as before."""
    chosen = alerts.settings(None)
    assert set(chosen) == set(alerts.ALERTS)
    assert chosen["batteries_reminder"] == {"persistent": True, "mobile": True}
    assert chosen["containers_back"] == {"mobile": True}
    # A saved choice is kept, a channel the kind has not is dropped, junk is ignored
    chosen = alerts.settings({"watchdog_recovered": {"mobile": False}, "containers_back": {"persistent": True}, "x": 1})
    assert chosen["watchdog_recovered"] == {"persistent": True, "mobile": False}
    assert chosen["containers_back"] == {"mobile": True}


async def test_battery_reminders_silenced_monitoring_kept(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Reminders sent nowhere: no notification, but the event, the counters and the button still work."""
    calls = async_mock_service(hass, "notify", "mobile_app_phone")
    events = async_capture_events(hass, alerts.EVENT_ALERT)
    _at(freezer, "2026-12-09 08:00:00")
    add_battery(hass, "Door", "12")
    await _setup(
        hass,
        ["batteries"],
        batteries=BATTERIES,
        notifications={"batteries_reminder": {"persistent": False, "mobile": False}},
    )
    _at(freezer, "2026-12-09 09:00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert calls == []
    assert BATTERIES_NOTIFICATION not in _notifications(hass)
    assert hass.states.get(LAST).attributes["notified"] == 1
    assert len(events) == 1
    assert events[0].data["kind"] == "batteries_reminder"
    assert events[0].data["module"] == "batteries"
    assert events[0].data["count"] == 1
    assert events[0].data["persistent"] is False
    assert events[0].data["mobile"] is False

    # Asked for (Notify now): always answered, on both channels, and no reminder event
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.system_hub_batteries_notify_now"}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert BATTERIES_NOTIFICATION in _notifications(hass)
    assert len(events) == 1


async def test_battery_reminder_mobile_only_clears_the_old_notice(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    calls = async_mock_service(hass, "notify", "mobile_app_phone")
    _at(freezer, "2026-12-09 08:00:00")
    add_battery(hass, "Door", "12")
    persistent_notification.async_create(hass, "old", title="old", notification_id=BATTERIES_NOTIFICATION)
    await _setup(hass, ["batteries"], batteries=BATTERIES, notifications={"batteries_reminder": {"persistent": False}})
    _at(freezer, "2026-12-09 09:00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert BATTERIES_NOTIFICATION not in _notifications(hass)


async def test_sentinel_only_when_it_gives_up(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Recoveries and failed attempts kept for the history; a phone told only when the Sentinel gives up."""
    dead = add_integration(hass, "dead", [STATE_UNAVAILABLE])
    calls = async_mock_service(hass, "notify", "mobile_app_phone")
    events = async_capture_events(hass, alerts.EVENT_ALERT)
    await _setup(
        hass,
        ["watchdog"],
        watchdog={**WATCHDOG, "max_reloads": 1},
        notifications={
            "watchdog_recovered": {"persistent": False, "mobile": False},
            "watchdog_failed": {"persistent": False, "mobile": False},
            "watchdog_gave_up": {"persistent": False, "mobile": True},
        },
    )
    key = f"{DOMAIN}_watchdog_{dead.entry_id}"
    with patch.object(hass.config_entries, "async_reload", AsyncMock(return_value=False)):
        for _ in range(3):
            freezer.tick(timedelta(minutes=16))
            await hass.services.async_call(DOMAIN, "watchdog_check", {}, blocking=True)
            await hass.async_block_till_done()

    kinds = [e.data["kind"] for e in events]
    assert "watchdog_failed" in kinds
    assert "watchdog_gave_up" in kinds
    assert key not in _notifications(hass)
    assert [c.data["title"] for c in calls] == ["Integration still unavailable"]
    gave_up = next(e for e in events if e.data["kind"] == "watchdog_gave_up")
    assert gave_up.data["event"] == "gave_up"
    assert gave_up.data["domain"] == "dead"
    assert gave_up.data["severity"] == "error"


async def test_notifications_commands(hass: HomeAssistant, hass_ws_client) -> None:
    """Settings → Notifications: the kinds of the modules turned on, saved at once, without a reload."""
    assert await async_setup_component(hass, "frontend", {})
    entry = await _setup(hass, ["batteries", "watchdog"], batteries=BATTERIES, watchdog=WATCHDOG)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/notifications"})
    result = (await client.receive_json())["result"]
    assert [a["kind"] for a in result["alerts"]] == [
        "batteries_reminder",
        "watchdog_recovered",
        "watchdog_failed",
        "watchdog_gave_up",
    ]
    assert all(all(a["channels"].values()) for a in result["alerts"])

    runtime = entry.runtime_data
    await client.send_json_auto_id(
        {"type": "system_hub/notifications_save", "alerts": {"batteries_reminder": {"mobile": False}}}
    )
    result = (await client.receive_json())["result"]
    await hass.async_block_till_done()
    reminder = next(a for a in result["alerts"] if a["kind"] == "batteries_reminder")
    assert reminder["channels"] == {"persistent": True, "mobile": False}
    assert entry.options["notifications"]["batteries_reminder"] == {"persistent": True, "mobile": False}
    assert entry.options["batteries"] == BATTERIES
    assert entry.runtime_data is runtime  # not reloaded
    assert alerts.wants(hass, "batteries_reminder", alerts.MOBILE) is False

    # An unknown kind is refused
    await client.send_json_auto_id({"type": "system_hub/notifications_save", "alerts": {"nope": {"mobile": False}}})
    assert (await client.receive_json())["success"] is False


async def test_choices_hold_before_the_entry_is_loaded(hass: HomeAssistant) -> None:
    """During System Hub's setup or a reload, an alert still follows the channels chosen."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DOMAIN,
        options={"modules": ["batteries"], "notifications": {"batteries_reminder": {"mobile": False}}},
    )
    entry.add_to_hass(hass)
    assert alerts.wants(hass, "batteries_reminder", alerts.MOBILE) is False
    assert alerts.wants(hass, "batteries_reminder", alerts.PERSISTENT) is True

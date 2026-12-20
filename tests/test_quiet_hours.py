"""Tests of the quiet hours (5.1.0): the alerts for the phone wait for the end of the window, then go as one message."""

from __future__ import annotations

from datetime import time, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.system_hub import alerts, quiet_hours
from custom_components.system_hub.const import DOMAIN

PHONE = "notify.mobile_app_phone"
NIGHT = {"enabled": True, "start": "22:00:00", "end": "07:00:00"}


def _at(freezer: FrozenDateTimeFactory, when: str) -> None:
    freezer.move_to(dt_util.as_utc(dt_util.parse_datetime(when).replace(tzinfo=dt_util.get_default_time_zone())))


async def _setup(hass: HomeAssistant, quiet: dict | None = None) -> MockConfigEntry:
    options = {"modules": []}
    if quiet is not None:
        options["quiet_hours"] = quiet
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def test_window() -> None:
    assert quiet_hours.inside(time(23), time(22), time(7))
    assert quiet_hours.inside(time(6, 59), time(22), time(7))
    assert not quiet_hours.inside(time(7), time(22), time(7))
    assert quiet_hours.inside(time(13), time(12), time(14))
    assert not quiet_hours.inside(time(15), time(12), time(14))
    assert not quiet_hours.inside(time(3), time(5), time(5))
    assert quiet_hours.settings(None) == {
        "enabled": False,
        "start": "22:00:00",
        "end": "07:00:00",
        "errors_through": False,
    }
    assert quiet_hours.settings({"enabled": True, "start": "23:30", "end": "nope"})["start"] == "23:30:00"
    assert quiet_hours.settings({"end": "nope"})["end"] == "07:00:00"


async def test_held_at_night_sent_as_one_in_the_morning(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    calls = async_mock_service(hass, "notify", "mobile_app_phone")
    _at(freezer, "2026-12-20 23:00:00")
    await _setup(hass, NIGHT)
    assert quiet_hours.active(hass)
    send = quiet_hours.async_mobile
    await send(hass, "containers_down", [PHONE], "Container stopped", "Mosquitto is stopped.", subject="Mosquitto")
    await send(hass, "watchdog_recovered", [PHONE], "Integration reloaded", "Hue is back.", subject="Hue")
    # The same subject again: only the newest is kept
    await send(hass, "containers_back", [PHONE], "Container back", "Mosquitto runs again.", subject="Mosquitto")
    assert not calls
    assert [h["title"] for h in quiet_hours.get(hass).held] == ["Integration reloaded", "Container back"]

    _at(freezer, "2026-12-21 07:00:30")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert calls[0].data["title"] == "System Hub: alerts held during the quiet hours (2)"
    assert (
        calls[0].data["message"]
        == "23:00 · Integration reloaded: Hue is back.\n23:00 · Container back: Mosquitto runs again."
    )
    assert not quiet_hours.get(hass).held

    # During the day: sent at once
    await send(hass, "containers_down", [PHONE], "Container stopped", "Mosquitto is stopped.", subject="Mosquitto")
    assert calls[-1].data["title"] == "Container stopped"


async def test_a_burst_of_refusals_keeps_the_errors(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Refused logins from many addresses are one line (the latest, counted); a full queue drops warnings first."""
    calls = async_mock_service(hass, "notify", "mobile_app_phone")
    _at(freezer, "2026-12-20 23:00:00")
    await _setup(hass, NIGHT)
    send = quiet_hours.async_mobile
    await send(hass, "containers_down", [PHONE], "Container stopped", "Mosquitto is stopped.", subject="Mosquitto")
    for n in range(quiet_hours.MAX_HELD + 10):
        await send(hass, "security_refused", [PHONE], "Login refused", f"From 10.0.0.{n}.")
    held = quiet_hours.get(hass).held
    assert [h["title"] for h in held] == ["Container stopped", "Login refused"]
    assert held[1]["count"] == quiet_hours.MAX_HELD + 10
    # Many warnings: the oldest warnings go, never the error
    for n in range(quiet_hours.MAX_HELD + 5):
        await send(hass, "batteries_reminder", [PHONE], "Batteries", "Low.", subject=f"b{n}")
    held = quiet_hours.get(hass).held
    assert len(held) == quiet_hours.MAX_HELD
    assert {"Container stopped", "Login refused"} <= {h["title"] for h in held}

    _at(freezer, "2026-12-21 07:00:30")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert (
        f"Login refused: From 10.0.0.{quiet_hours.MAX_HELD + 9}. (×{quiet_hours.MAX_HELD + 10})"
        in (calls[0].data["message"])
    )


async def test_errors_through_and_channel_off(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    calls = async_mock_service(hass, "notify", "mobile_app_phone")
    _at(freezer, "2026-12-20 23:00:00")
    entry = await _setup(hass, {**NIGHT, "errors_through": True})
    await quiet_hours.async_mobile(hass, "containers_down", [PHONE], "Container stopped", "Down.", subject="x")
    assert [c.data["title"] for c in calls] == ["Container stopped"]
    assert not quiet_hours.holds(hass, "containers_down")
    assert quiet_hours.holds(hass, "containers_back")
    # A channel turned off sends nothing and holds nothing
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "notifications": {"containers_back": {"mobile": False}}}
    )
    await quiet_hours.async_mobile(hass, "containers_back", [PHONE], "Container back", "Up.", subject="x")
    assert not quiet_hours.get(hass).held


async def test_event_says_quiet(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    _at(freezer, "2026-12-20 23:00:00")
    await _setup(hass, NIGHT)
    events = async_capture_events(hass, alerts.EVENT_ALERT)
    alerts.async_fire(hass, "containers_down", "t", "m", notify_services=[PHONE])
    await hass.async_block_till_done()
    assert events[-1].data["quiet"] is True
    assert "notify_services" not in events[-1].data
    # No notify action, or a kind without a mobile channel: nothing waits for the phone
    alerts.async_fire(hass, "containers_down", "t", "m")
    await hass.async_block_till_done()
    assert events[-1].data["quiet"] is False
    alerts.async_fire(hass, "cleanup_appeared", "t", "m", notify_services=[PHONE])
    await hass.async_block_till_done()
    assert events[-1].data["quiet"] is False
    _at(freezer, "2026-12-21 12:00:00")
    alerts.async_fire(hass, "containers_down", "t", "m", notify_services=[PHONE])
    await hass.async_block_till_done()
    assert events[-1].data["quiet"] is False


async def test_kept_across_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_storage) -> None:
    _at(freezer, "2026-12-20 23:00:00")
    await _setup(hass, NIGHT)
    await quiet_hours.async_mobile(hass, "security_refused", [PHONE], "Refused", "From 1.2.3.4", subject="1.2.3.4")
    freezer.tick(timedelta(seconds=2))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass_storage[quiet_hours.STORAGE_KEY]["data"]["held"][0]["title"] == "Refused"
    again = quiet_hours.QuietHours(hass)
    await again.async_load()
    assert [h["title"] for h in again.held] == ["Refused"]


async def test_settings_commands(hass: HomeAssistant, hass_ws_client, freezer: FrozenDateTimeFactory) -> None:
    """Settings → Notifications → Quiet hours: saved at once without a reload; turned off, what waited goes now."""
    assert await async_setup_component(hass, "frontend", {})
    calls = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await _setup(hass)
    # After the setup (the client starts the server, whose frozen router can't take the panel's paths)
    # and before the clock moves (its access token would have expired)
    client = await hass_ws_client(hass)
    _at(freezer, "2026-12-20 23:00:00")
    runtime = entry.runtime_data
    await client.send_json_auto_id({"type": "system_hub/notifications"})
    assert (await client.receive_json())["result"]["quiet"] == {
        "enabled": False,
        "start": "22:00:00",
        "end": "07:00:00",
        "errors_through": False,
        "now": False,
        "held": 0,
    }
    await client.send_json_auto_id({"type": "system_hub/quiet_hours_save", "enabled": True, "start": "21:30"})
    result = (await client.receive_json())["result"]
    await hass.async_block_till_done()
    assert result["now"] is True
    assert entry.options["quiet_hours"]["start"] == "21:30:00"
    assert entry.runtime_data is runtime  # not reloaded

    await quiet_hours.async_mobile(hass, "containers_down", [PHONE], "Container stopped", "Down.", subject="x")
    assert not calls
    await client.send_json_auto_id({"type": "system_hub/quiet_hours_save", "enabled": False})
    result = (await client.receive_json())["result"]
    assert result["held"] == 0
    assert calls[-1].data["title"] == "System Hub: alerts held during the quiet hours (1)"

    await client.send_json_auto_id({"type": "system_hub/quiet_hours_save", "start": "25:00"})
    assert (await client.receive_json())["success"] is False

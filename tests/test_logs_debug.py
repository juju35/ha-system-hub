"""Temporary diagnostics: a debug session for one integration, its levels put back, its report redacted."""

from __future__ import annotations

import logging
from datetime import timedelta
from types import SimpleNamespace

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.logs import debug


def test_roots_skip_children():
    assert debug.roots(["a.b", "a", "c.d", "c.d.e", "cd"]) == ["a", "c.d", "cd"]


def test_redact():
    text = (
        "GET http://192.168.1.20/api token=abcd1234 user bob@example.com mac AA:BB:CC:DD:EE:FF "
        'password: "hunter22" key 0123456789abcdef0123456789abcdef host my-nas.lan'
    )
    out = debug.redact(text, {"my-nas.lan"})
    for gone in (
        "192.168.1.20",
        "abcd1234",
        "bob@example.com",
        "AA:BB:CC:DD:EE:FF",
        "hunter22",
        "0123456789abcdef",
        "my-nas.lan",
    ):
        assert gone not in out, gone
    assert "token=[redacted]" in out
    assert "GET http://" in out


async def test_session_puts_the_levels_back(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    lib = logging.getLogger("demo_lib")
    lib.setLevel(logging.WARNING)
    own = logging.getLogger("homeassistant.components.demo")
    before = own.level
    with pytest.MonkeyPatch.context() as mp:
        integration = SimpleNamespace(pkg_path="homeassistant.components.demo", loggers=["demo_lib", "demo_lib.sub"])

        async def fake(_hass, _domain):
            return integration

        mp.setattr(debug, "async_get_integration", fake)
        state = await debug.async_start(hass, "demo", 10)
    assert state["running"][0]["loggers"] == ["demo_lib", "homeassistant.components.demo"]
    assert lib.level == logging.DEBUG
    logging.getLogger("demo_lib.sub").debug("talking to 10.0.0.7")
    own.info("ready")
    with pytest.raises(debug.DebugError, match="running"):
        await debug.async_start(hass, "demo", 10)

    report = debug.async_report(hass, "demo")
    assert "still running" in report["text"]
    assert "talking to [redacted]" in report["text"]
    assert report["filename"].startswith("system-hub-debug-demo-")

    # Its time up: every level back as it was found, the lines kept for the report
    freezer.tick(timedelta(minutes=11))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    state = debug.sessions(hass).state()
    assert state["running"] == []
    assert state["done"][0]["reason"] == "time_up"
    assert state["done"][0]["restored"] == {
        "demo_lib": "WARNING",
        "homeassistant.components.demo": logging.getLevelName(before),
    }
    assert lib.level == logging.WARNING and own.level == before
    logging.getLogger("demo_lib").warning("after the session")
    assert "after the session" not in debug.async_report(hass, "demo")["text"]
    assert "ready" in debug.async_report(hass, "demo")["text"]


async def test_a_level_pinned_by_the_logger_integration(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch):
    """A name set in logger: logs: ignores setLevel; the session still turns it to DEBUG and puts it back."""

    class Pinned(logging.Logger):
        def setLevel(self, level):  # noqa: N802 - the logging API
            return None

        def orig_setLevel(self, level):  # noqa: N802 - as the logger integration names it
            logging.Logger.setLevel(self, level)

    pinned = Pinned("pinned_lib")
    logging.Logger.setLevel(pinned, logging.WARNING)
    monkeypatch.setitem(logging.Logger.manager.loggerDict, "pinned_lib", pinned)
    integration = SimpleNamespace(pkg_path="pinned_lib", loggers=[])

    async def fake(_hass, _domain):
        return integration

    monkeypatch.setattr(debug, "async_get_integration", fake)
    await debug.async_start(hass, "pinned", 5)
    assert pinned.level == logging.DEBUG
    debug.async_stop(hass, "pinned")
    assert pinned.level == logging.WARNING


async def test_refusals(hass: HomeAssistant):
    with pytest.raises(debug.DebugError, match="bad_duration"):
        await debug.async_start(hass, "demo", 0)
    with pytest.raises(debug.DebugError, match="not_found"):
        await debug.async_start(hass, "no_such_integration_here", 5)
    with pytest.raises(debug.DebugError, match="not_running"):
        debug.async_stop(hass, "demo")
    with pytest.raises(debug.DebugError, match="not_found"):
        debug.async_report(hass, "demo")


async def test_websocket_and_unload(hass: HomeAssistant, hass_ws_client):
    hass.config.components.add("system_log")
    secret = MockConfigEntry(domain="sun", data={"host": "garden-box.lan"})
    secret.add_to_hass(hass)
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["logs"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sun = logging.getLogger("homeassistant.components.sun")
    logging.Logger.setLevel(sun, logging.WARNING)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/debug_start", "domain": "sun", "minutes": 5})
    reply = await client.receive_json()
    assert reply["result"]["running"][0]["domain"] == "sun"
    logging.getLogger("homeassistant.components.sun").debug("polling garden-box.lan")
    await client.send_json({"id": 2, "type": "system_hub/debug_report", "domain": "sun"})
    text = (await client.receive_json())["result"]["text"]
    assert "polling [redacted]" in text
    await client.send_json({"id": 3, "type": "system_hub/debug_start", "domain": "sun"})
    assert (await client.receive_json())["error"]["code"] == "running"
    level = logging.getLogger("homeassistant.components.sun").level
    assert level == logging.DEBUG
    # System Hub unloaded: the session ends, the level comes back
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert sun.level == logging.WARNING
    assert debug.sessions(hass).done[0].reason == "unloaded"


async def test_module_off(hass: HomeAssistant, hass_ws_client):
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: []})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/debug_sessions"})
    assert (await client.receive_json())["error"]["code"] == "not_enabled"

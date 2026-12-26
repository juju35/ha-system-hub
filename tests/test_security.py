"""Security module: refused logins read from the http component's log, accounts, tokens, credentials in clear."""

from __future__ import annotations

import logging
import os
import time
from datetime import timedelta
from unittest.mock import AsyncMock, patch

from homeassistant.auth.const import GROUP_ID_ADMIN, GROUP_ID_USER
from homeassistant.auth.models import TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.security import BAN_LOGGER, _clear_ignored, is_internet, scan_config, settings
from custom_components.system_hub.security.flow import administrators

REFUSED = (
    "Login attempt or request with invalid authentication from {host} ({ip}). Requested URL: '/auth/login_flow/x'. "
    "(Mozilla/5.0)"
)


async def _setup(hass: HomeAssistant, **options) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["security"], "security": options}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def test_internet_addresses() -> None:
    assert is_internet("203.0.113.42") is False  # documentation range: reserved, counted as private
    assert is_internet("8.8.8.8")
    assert not is_internet("192.168.1.37")
    assert not is_internet("::1")
    assert not is_internet("not an ip")
    assert settings(None) == {
        "notify": True,
        "notify_services": [],
        "token_unused_days": 90,
        "ignored_ips": [],
        "allowed_addons": [],
        "ignored_clear": [],
        "ignored_mfa": [],
        "outbound": False,
        "track_bans": True,
        "certificate_days": 30,
    }


async def test_refused_logins_from_the_log(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    log = logging.getLogger(BAN_LOGGER)
    for _ in range(3):
        log.warning(REFUSED.format(host="dns.google", ip="8.8.8.8"))
    log.warning(REFUSED.format(host="192.168.1.37", ip="192.168.1.37"))
    log.warning("Banned IP 8.8.8.8 for too many login attempts")
    await hass.async_block_till_done()
    rows = entry.runtime_data.security.refused()
    assert [(r["ip"], r["count"], r["internet"]) for r in rows] == [("192.168.1.37", 1, False), ("8.8.8.8", 3, True)]
    assert rows[1]["host"] == "dns.google"
    assert rows[1]["url"] == "/auth/login_flow/x"
    assert "8.8.8.8" in entry.runtime_data.security.banned
    # From the Internet: notified once (the next ones within the hour are not); the local one is not
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "persistent_notification/get"})
    ids = [n["notification_id"] for n in (await client.receive_json())["result"]]
    assert "system_hub_security_refused" in ids
    # Ignored from the panel: no reload, flagged in the list
    data = entry.runtime_data
    await client.send_json({"id": 2, "type": "system_hub/security_ignore", "ip": "192.168.1.37"})
    assert (await client.receive_json())["result"] == {"ignored": ["192.168.1.37"]}
    await hass.async_block_till_done()
    assert entry.runtime_data is data
    assert entry.options["security"]["ignored_ips"] == ["192.168.1.37"]
    assert data.security.refused()[0]["ignored"]
    # Acknowledged: the refusals and the ban until now stop counting, the address is neither ignored nor forgotten
    watcher = data.security
    await client.send_json({"id": 3, "type": "system_hub/security_ack", "ip": "8.8.8.8"})
    assert (await client.receive_json())["result"] == {"ip": "8.8.8.8", "acked": True}
    google = next(r for r in watcher.refused() if r["ip"] == "8.8.8.8")
    assert google["acked"] and not google["ignored"]
    assert watcher.is_acked("8.8.8.8", watcher.banned["8.8.8.8"])
    # A new refusal after it counts again; cancelled, it counts at once
    watcher.acked["8.8.8.8"] -= 60
    log.warning(REFUSED.format(host="dns.google", ip="8.8.8.8"))
    await hass.async_block_till_done()
    assert not next(r for r in watcher.refused() if r["ip"] == "8.8.8.8")["acked"]
    await client.send_json({"id": 4, "type": "system_hub/security_ack", "ip": "8.8.8.8", "ack": False})
    assert (await client.receive_json())["result"] == {"ip": "8.8.8.8", "acked": False}
    assert "8.8.8.8" not in watcher.acked
    watcher.acknowledge("8.8.8.8")
    # Kept across a restart of the module
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(entry.runtime_data.security.attempts) == 5
    assert "8.8.8.8" in entry.runtime_data.security.acked


async def test_accounts_tokens_and_revoke(hass: HomeAssistant, hass_ws_client, hass_admin_user) -> None:
    await _setup(hass)
    old = await hass.auth.async_create_refresh_token(
        hass_admin_user,
        client_name="Old script",
        token_type=TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN,
        access_token_expiration=timedelta(days=3650),
    )
    old.created_at -= timedelta(days=200)
    used = await hass.auth.async_create_refresh_token(
        hass_admin_user,
        client_name="Grafana",
        token_type=TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN,
        access_token_expiration=timedelta(days=3650),
    )
    hass.auth.async_create_access_token(used, "192.168.1.20")
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/security"})
    result = (await client.receive_json())["result"]
    admin = next(u for u in result["users"] if u["id"] == hass_admin_user.id)
    assert admin["admin"] and not admin["mfa"]
    tokens = {t["name"]: t for t in result["tokens"]}
    assert tokens["Old script"]["unused"] and not tokens["Grafana"]["unused"]
    assert tokens["Grafana"]["last_ip"] == "192.168.1.20"
    assert result["exposure"]["external_url"] is None
    assert result["addons"] is None
    await client.send_json({"id": 2, "type": "system_hub/security_revoke", "token_id": old.id})
    assert (await client.receive_json())["result"] == {"revoked": old.id}
    assert hass.auth.async_get_refresh_token(old.id) is None
    # Sessions: listed per account (the panel's own marked), signed out one by one or all but the panel's own
    phone = await hass.auth.async_create_refresh_token(hass_admin_user, "https://home-assistant.io/android")
    laptop = await hass.auth.async_create_refresh_token(hass_admin_user, "http://homeassistant.local:8123/")
    await client.send_json({"id": 3, "type": "system_hub/security"})
    admin = next(u for u in (await client.receive_json())["result"]["users"] if u["id"] == hass_admin_user.id)
    by_id = {s["id"]: s for s in admin["session_list"]}
    assert by_id[phone.id]["client"] == "android"
    assert by_id[laptop.id]["client"] == "homeassistant.local:8123"
    assert by_id[phone.id]["current"] is False
    current = next(s for s in admin["session_list"] if s["current"])
    assert "token" not in current
    await client.send_json({"id": 4, "type": "system_hub/security_revoke", "token_id": phone.id})
    assert (await client.receive_json())["result"] == {"revoked": phone.id}
    assert hass.auth.async_get_refresh_token(phone.id) is None
    # Never the panel's own session
    await client.send_json({"id": 5, "type": "system_hub/security_revoke", "token_id": current["id"]})
    assert (await client.receive_json())["error"]["code"] == "not_found"
    await client.send_json({"id": 6, "type": "system_hub/security_signout", "user_id": hass_admin_user.id})
    assert laptop.id in (await client.receive_json())["result"]["revoked"]
    assert hass.auth.async_get_refresh_token(laptop.id) is None
    assert hass.auth.async_get_refresh_token(current["id"]) is not None


def test_credentials_in_clear(tmp_path) -> None:
    (tmp_path / "configuration.yaml").write_text(
        "mqtt:\n  password: hunter2\n  username: me\nhttp:\n  api_key: !secret key\n# token: commented\n"
        "rest:\n  - access_token: '{{ states(\"x\") }}'\n    token_unused_days: 90\n",
        encoding="utf-8",
    )
    (tmp_path / "packages").mkdir()
    (tmp_path / "packages" / "meteo.yaml").write_text("weather:\n  api_key: abc123\n", encoding="utf-8")
    (tmp_path / "secrets.yaml").write_text("key: abc\n", encoding="utf-8")
    (tmp_path / ".storage").mkdir()
    (tmp_path / ".storage" / "x.yaml").write_text("password: x\n", encoding="utf-8")
    assert scan_config(str(tmp_path)) == [
        {
            "file": "configuration.yaml",
            "line": 2,
            "key": "password",
            "path": "mqtt.password",
            "id": "configuration.yaml:mqtt.password",
            "backup": False,
        },
        {
            "file": "packages/meteo.yaml",
            "line": 2,
            "key": "api_key",
            "path": "weather.api_key",
            "id": "packages/meteo.yaml:weather.api_key",
            "backup": False,
        },
    ]


def test_credentials_zigbee2mqtt_secret_file(tmp_path) -> None:
    """Zigbee2MQTT keeps its credentials in secret.yaml (no s) and points to them with !secret.yaml."""
    (tmp_path / "zigbee2mqtt").mkdir()
    (tmp_path / "zigbee2mqtt" / "secret.yaml").write_text("mqtt_password: hunter2\n", encoding="utf-8")
    (tmp_path / "zigbee2mqtt" / "configuration.yaml").write_text(
        "mqtt:\n  password: '!secret.yaml mqtt_password'\n  user: '!secret mqtt_user'\n", encoding="utf-8"
    )
    assert scan_config(str(tmp_path)) == []
    # The copy it wrote when it migrated its settings keeps the old password in clear: listed, marked as a backup
    (tmp_path / "zigbee2mqtt" / "configuration_backup_v3.yaml").write_text(
        "mqtt:\n  password: hunter2\n", encoding="utf-8"
    )
    assert scan_config(str(tmp_path)) == [
        {
            "file": "zigbee2mqtt/configuration_backup_v3.yaml",
            "line": 2,
            "key": "password",
            "path": "mqtt.password",
            "id": "zigbee2mqtt/configuration_backup_v3.yaml:mqtt.password",
            "backup": True,
        }
    ]


def test_credentials_skipped_folders_not_walked(tmp_path, monkeypatch) -> None:
    """www, node_modules, .git… are pruned: never listed, so a large www folder costs nothing."""
    (tmp_path / "packages" / "sub").mkdir(parents=True)
    (tmp_path / "packages" / "sub" / "x.yaml").write_text("password: x\n", encoding="utf-8")
    (tmp_path / "packages" / "sub" / "secrets.yaml").write_text("password: x\n", encoding="utf-8")
    for skipped in ("www/community/card", "node_modules/pkg", ".git/refs", "deps/lib"):
        (tmp_path / skipped).mkdir(parents=True)
        (tmp_path / skipped / "x.yaml").write_text("password: x\n", encoding="utf-8")
    walked: list[str] = []
    real_walk = os.walk

    def walk(top, *args, **kwargs):
        for folder, dirs, names in real_walk(top, *args, **kwargs):
            walked.append(os.path.relpath(folder, tmp_path))
            yield folder, dirs, names

    monkeypatch.setattr(os, "walk", walk)
    assert [c["file"] for c in scan_config(str(tmp_path))] == ["packages/sub/x.yaml"]
    assert sorted(walked) == [".", "packages", "packages/sub"]


async def test_settings_step(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "security" in result["menu_options"]
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "security"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "notify": False,
            "notify_services": [],
            "token_unused_days": 30,
            "ignored_ips": ["1.2.3.4"],
            "allowed_addons": ["a0d7b954_ssh"],
        },
    )
    assert entry.options["security"] == {
        "notify": False,
        "notify_services": [],
        "token_unused_days": 30,
        "ignored_ips": ["1.2.3.4"],
        "allowed_addons": ["a0d7b954_ssh"],
        "ignored_clear": [],
        "ignored_mfa": [],
        "outbound": False,
        "track_bans": True,
        "certificate_days": 30,
    }


async def test_addons_allowed_unprotected(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    addons = [
        {"slug": "ssh", "name": "SSH", "protected": False, "full_access": True, "host_network": True, "rating": 2},
        {
            "slug": "mqtt",
            "name": "Mosquitto",
            "protected": True,
            "full_access": False,
            "host_network": False,
            "rating": 6,
        },
    ]
    client = await hass_ws_client(hass)
    with patch("custom_components.system_hub.security._addons", AsyncMock(return_value=addons)):
        await client.send_json({"id": 1, "type": "system_hub/security", "force": True})
        rows = {a["slug"]: a for a in (await client.receive_json())["result"]["addons"]}
        assert not rows["ssh"]["allowed"]
        # Allowed from the panel: saved at once, no reload; flagged in the list
        data = entry.runtime_data
        await client.send_json({"id": 2, "type": "system_hub/security_allow_addon", "slug": "ssh"})
        assert (await client.receive_json())["result"] == {"allowed": ["ssh"]}
        await hass.async_block_till_done()
        assert entry.runtime_data is data
        assert entry.options["security"]["allowed_addons"] == ["ssh"]
        await client.send_json({"id": 3, "type": "system_hub/security"})
        rows = {a["slug"]: a for a in (await client.receive_json())["result"]["addons"]}
        assert rows["ssh"]["allowed"] and not rows["mqtt"]["allowed"]
        await client.send_json({"id": 4, "type": "system_hub/security_allow_addon", "slug": "ssh", "allow": False})
        assert (await client.receive_json())["result"] == {"allowed": []}


async def test_credentials_in_clear_ignored(hass: HomeAssistant, hass_ws_client) -> None:
    """A credential the scan can't tell is not one is ignored from the panel: still listed, flagged, not counted."""
    entry = await _setup(hass)
    found = [
        {"file": "zigbee2mqtt/configuration.yaml", "line": 3, "key": "password", "id": "z:password", "backup": False}
    ]
    client = await hass_ws_client(hass)
    with (
        patch("custom_components.system_hub.security._addons", AsyncMock(return_value=[])),
        patch("custom_components.system_hub.security.scan_config", return_value=found),
    ):
        await client.send_json({"id": 1, "type": "system_hub/security", "force": True})
        assert [c["ignored"] for c in (await client.receive_json())["result"]["config"]] == [False]
        await client.send_json({"id": 2, "type": "system_hub/security_ignore_clear", "item": "z:password"})
        assert (await client.receive_json())["result"] == {"ignored": ["z:password"]}
        await hass.async_block_till_done()
        assert entry.options["security"]["ignored_clear"] == ["z:password"]
        await client.send_json({"id": 3, "type": "system_hub/security"})
        assert [c["ignored"] for c in (await client.receive_json())["result"]["config"]] == [True]
        await client.send_json(
            {"id": 4, "type": "system_hub/security_ignore_clear", "item": "z:password", "ignore": False}
        )
        assert (await client.receive_json())["result"] == {"ignored": []}


async def test_accounts_without_2fa_ignored(hass: HomeAssistant, hass_ws_client, hass_admin_user) -> None:
    """An administrator that can't have 2FA is ignored from the panel: still listed, flagged, in the settings."""
    entry = await _setup(hass, ignored_mfa=["gone"])
    client = await hass_ws_client(hass)

    async def ignored(msg_id: int) -> bool:
        await client.send_json({"id": msg_id, "type": "system_hub/security"})
        users = (await client.receive_json())["result"]["users"]
        return next(u["mfa_ignored"] for u in users if u["id"] == hass_admin_user.id)

    assert await ignored(1) is False
    await client.send_json({"id": 2, "type": "system_hub/security_ignore_mfa", "user_id": hass_admin_user.id})
    assert (await client.receive_json())["result"] == {"ignored": sorted(["gone", hass_admin_user.id])}
    await hass.async_block_till_done()
    assert entry.options["security"]["ignored_mfa"] == sorted(["gone", hass_admin_user.id])
    assert await ignored(3) is True

    # The settings: the administrators by name, one ignored before and since removed kept by its ID
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "security"})
    field = next(k for k in result["data_schema"].schema if k == "ignored_mfa")
    options = result["data_schema"].schema[field].config["options"]
    assert {"value": hass_admin_user.id, "label": hass_admin_user.name} in options
    assert options[-1] == {"value": "gone", "label": "gone"}

    await client.send_json(
        {"id": 4, "type": "system_hub/security_ignore_mfa", "user_id": hass_admin_user.id, "ignore": False}
    )
    assert (await client.receive_json())["result"] == {"ignored": ["gone"]}
    assert await ignored(5) is False


async def test_administrators_told_apart(hass: HomeAssistant) -> None:
    """Without a name, or two of the same name: the start of the ID follows; system accounts and users left out."""
    alone = await hass.auth.async_create_user("Alone", group_ids=[GROUP_ID_ADMIN])
    twins = [await hass.auth.async_create_user("Twin", group_ids=[GROUP_ID_ADMIN]) for _ in range(2)]
    unnamed = await hass.auth.async_create_user("", group_ids=[GROUP_ID_ADMIN])
    guest = await hass.auth.async_create_user("Guest", group_ids=[GROUP_ID_USER])
    system = await hass.auth.async_create_system_user("System", group_ids=[GROUP_ID_ADMIN])
    names = dict(await administrators(hass))
    assert names[alone.id] == "Alone"
    assert [names[u.id] for u in twins] == [f"Twin ({u.id[:8]})" for u in twins]
    assert names[unnamed.id] == f"? ({unnamed.id[:8]})"
    assert guest.id not in names and system.id not in names


async def test_settings_offer_the_installed_addons(hass: HomeAssistant) -> None:
    entry = await _setup(hass, allowed_addons=["gone"])
    with patch(
        "custom_components.system_hub.security.flow.installed_addons",
        AsyncMock(return_value=[("a0d7b954_ssh", "Advanced SSH & Web Terminal")]),
    ):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "security"})
    field = next(k for k in result["data_schema"].schema if k == "allowed_addons")
    options = result["data_schema"].schema[field].config["options"]
    # The installed ones by name, one allowed before and since removed kept by its slug
    assert options == [
        {"value": "a0d7b954_ssh", "label": "Advanced SSH & Web Terminal"},
        {"value": "gone", "label": "gone"},
    ]


async def test_failed_setup_leaves_no_log_handler(hass: HomeAssistant) -> None:
    """A step after the Security module failing: its handler on the ban logger is removed with the failed setup."""
    logger = logging.getLogger(BAN_LOGGER)
    before = list(logger.handlers)
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["security", "database"]})
    entry.add_to_hass(hass)
    with patch("custom_components.system_hub.DatabaseMonitor.async_start", AsyncMock(side_effect=RuntimeError("boom"))):
        assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert logger.handlers == before


async def test_unload_removes_log_handler(hass: HomeAssistant) -> None:
    logger = logging.getLogger(BAN_LOGGER)
    before = list(logger.handlers)
    entry = await _setup(hass)
    assert len(logger.handlers) == len(before) + 1
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert logger.handlers == before


async def test_ban_tracking_turned_off(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    # A ban recorded while tracking was on: dropped once it is turned off
    hass_storage["system_hub.security"] = {
        "version": 1,
        "key": "system_hub.security",
        "data": {"attempts": [], "banned": {"9.9.9.9": time.time()}, "acked": {}},
    }
    entry = await _setup(hass, track_bans=False)
    assert entry.runtime_data.security.banned == {}
    log = logging.getLogger(BAN_LOGGER)
    log.warning(REFUSED.format(host="dns.google", ip="8.8.8.8"))
    log.warning("Banned IP 8.8.8.8 for too many login attempts")
    await hass.async_block_till_done()
    # The refused logins are still recorded, the ban is not
    assert [r["ip"] for r in entry.runtime_data.security.refused()] == ["8.8.8.8"]
    assert entry.runtime_data.security.banned == {}
    client = await hass_ws_client(hass)
    with patch("custom_components.system_hub.security._addons", AsyncMock(return_value=None)):
        await client.send_json({"id": 1, "type": "system_hub/security", "force": True})
        result = (await client.receive_json())["result"]
    assert result["bans"] == [] and result["bans_tracked"] is False


def test_credentials_alike_told_apart(tmp_path) -> None:
    """Two keys alike in one file have their own id: ignoring one leaves the other; an id saved by an older version
    (file:key) still ignores a key alone in its file, never two."""
    (tmp_path / "configuration.yaml").write_text(
        "mqtt:\n  password: hunter2\nnotify:\n"
        "  - name: mail\n    password: other\n  - name: sms\n    password: third\n",
        encoding="utf-8",
    )
    found = scan_config(str(tmp_path))
    assert [c["id"] for c in found] == [
        "configuration.yaml:mqtt.password",
        "configuration.yaml:notify.password",
        "configuration.yaml:notify.password#2",
    ]
    ignored = _clear_ignored(found, {"configuration.yaml:mqtt.password"})
    assert [c["ignored"] for c in ignored] == [True, False, False]
    # The older file:key: three passwords in that file, so it ignores none of them
    assert [c["ignored"] for c in _clear_ignored(found, {"configuration.yaml:password"})] == [False, False, False]
    (tmp_path / "configuration.yaml").write_text("mqtt:\n  password: hunter2\n", encoding="utf-8")
    assert [c["ignored"] for c in _clear_ignored(scan_config(str(tmp_path)), {"configuration.yaml:password"})] == [True]

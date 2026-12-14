"""Host health: the Supervisor's resolution center and the host's vitals, read in the background, fixes applied."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import UUID

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import host
from custom_components.system_hub.const import CONF_MODULES, DOMAIN

ISSUE = UUID("0123456789abcdef0123456789abcdef")
FIX = UUID("fedcba9876543210fedcba9876543210")


def _client() -> SimpleNamespace:
    resolution = SimpleNamespace(
        info=AsyncMock(
            return_value=SimpleNamespace(
                unhealthy=["docker"],
                unsupported=[SimpleNamespace(value="software")],
                issues=[SimpleNamespace(uuid=ISSUE, type="reboot_required", context="system", reference=None)],
                suggestions=[],
                checks=[],
            )
        ),
        suggestions_for_issue=AsyncMock(return_value=[SimpleNamespace(uuid=FIX, type="execute_reboot", auto=False)]),
        apply_suggestion=AsyncMock(),
        dismiss_issue=AsyncMock(),
    )
    info = SimpleNamespace(
        disk_life_time=92.0,
        dt_synchronized=False,
        use_ntp=True,
        operating_system="Home Assistant OS 17.0",
        chassis="embedded",
        deployment=None,
    )
    return SimpleNamespace(resolution=resolution, host=SimpleNamespace(info=AsyncMock(return_value=info)))


async def _setup(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: []})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_host_health(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    client = _client()
    hass.config.components.add("hassio")
    with patch.object(host, "_client", return_value=client):
        ws = await hass_ws_client(hass)
        # The state starts the read in the background, then carries it
        await ws.send_json_auto_id({"type": "system_hub/state"})
        assert (await ws.receive_json())["result"]["host"] == {"available": True, "loading": True}
        await hass.async_block_till_done()
        await ws.send_json_auto_id({"type": "system_hub/state"})
        data = (await ws.receive_json())["result"]["host"]
        assert data["unhealthy"] == ["docker"]
        assert data["unsupported"] == ["software"]
        assert data["reboot"] is True
        assert data["issues"][0]["suggestions"] == [{"uuid": str(FIX), "type": "execute_reboot", "auto": False}]
        assert data["host"]["disk_life_time"] == 92.0
        assert data["tone"] == "bad"
        await ws.send_json_auto_id({"type": "system_hub/host_fix", "action": "apply", "uuid": str(FIX)})
        assert (await ws.receive_json())["success"]
        client.resolution.apply_suggestion.assert_awaited_once_with(FIX)
        await ws.send_json_auto_id({"type": "system_hub/host_fix", "action": "dismiss", "uuid": str(ISSUE)})
        assert (await ws.receive_json())["success"]
        client.resolution.dismiss_issue.assert_awaited_once_with(ISSUE)
        # Read again on demand; a failure keeps the last good read with the error
        client.resolution.info.side_effect = RuntimeError("boom")
        await ws.send_json_auto_id({"type": "system_hub/host"})
        result = (await ws.receive_json())["result"]
        assert result["error"] == "boom"
        assert result["unhealthy"] == ["docker"]


async def test_no_supervisor(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": "system_hub/state"})
    assert (await ws.receive_json())["result"]["host"] is None
    await ws.send_json_auto_id({"type": "system_hub/host"})
    assert (await ws.receive_json())["error"]["code"] == "not_supported"


def test_summary() -> None:
    assert host.summary({"unhealthy": [], "unsupported": [], "issues": [], "host": {}})["tone"] == "good"
    assert (
        host.summary({"unhealthy": [], "unsupported": [], "issues": [], "host": {"disk_life_time": 80}})["tone"]
        == "warn"
    )
    assert host.summary({"unhealthy": [], "unsupported": [], "issues": [], "under_voltage": True})["tone"] == "warn"
    assert (
        host.summary({"unhealthy": [], "unsupported": [], "issues": [], "host": {"dt_synchronized": False}})["tone"]
        == "warn"
    )
    assert host.summary({"unhealthy": ["docker"], "unsupported": [], "issues": []})["tone"] == "bad"

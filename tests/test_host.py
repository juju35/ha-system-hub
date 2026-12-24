"""Host health: the Supervisor's resolution center and the host's vitals, read in the background, fixes applied."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import UUID

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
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
        healthcheck=AsyncMock(),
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
        # Check again: the Supervisor runs its checks first, then the result is read
        await ws.send_json_auto_id({"type": "system_hub/host", "recheck": True})
        assert (await ws.receive_json())["success"]
        client.resolution.healthcheck.assert_awaited_once()
        # A recheck that fails (one already running, timeout) still reads the current state
        client.resolution.healthcheck.side_effect = RuntimeError("busy")
        client.resolution.info.return_value.unhealthy = []
        await ws.send_json_auto_id({"type": "system_hub/host", "recheck": True})
        result = (await ws.receive_json())["result"]
        assert "error" not in result
        assert result["unhealthy"] == []
        # Read again on demand without a recheck; a failure keeps the last good read with the error
        client.resolution.info.side_effect = RuntimeError("boom")
        await ws.send_json_auto_id({"type": "system_hub/host"})
        result = (await ws.receive_json())["result"]
        assert result["error"] == "boom"
        assert result["unhealthy"] == []


async def test_always_ignored_issue(hass: HomeAssistant, hass_ws_client) -> None:
    """Remembered by its type, context and reference (#355): the uuid changes each time it is raised again."""
    await _setup(hass)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    client = _client()
    info = client.resolution.info.return_value
    info.unhealthy, info.unsupported = [], []
    client.host.info.return_value.disk_life_time = None
    client.host.info.return_value.dt_synchronized = True

    def raised(uuid: UUID, kind: str = "rpi_firmware_update_blocked") -> SimpleNamespace:
        return SimpleNamespace(uuid=uuid, type=kind, context="system", reference=None)

    info.issues = [raised(ISSUE)]
    key = "rpi_firmware_update_blocked|system|"
    hass.config.components.add("hassio")
    with patch.object(host, "_client", return_value=client):
        ws = await hass_ws_client(hass)

        async def ask(**msg) -> dict:
            await ws.send_json_auto_id(msg)
            return await ws.receive_json()

        data = (await ask(type="system_hub/host"))["result"]
        assert (data["tone"], data["issues"][0]["key"], data["ignored_issues"]) == ("warn", key, [])
        data = (await ask(type="system_hub/host_ignore", key=key))["result"]
        assert (data["tone"], data["issues"]) == ("good", [])
        ignored = {"key": key, "type": "rpi_firmware_update_blocked", "context": "system", "reference": None}
        assert data["ignored_issues"] == [{**ignored, "raised": True}]
        assert entry.options["system"]["ignored_issues"] == [key]
        # Raised again under another uuid: still ignored; another issue counts
        info.issues = [raised(FIX), raised(ISSUE, "free_space")]
        data = (await ask(type="system_hub/host"))["result"]
        assert [i["type"] for i in data["issues"]] == ["free_space"]
        assert data["tone"] == "warn"
        # The thresholds saved from the settings keep the list
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "system"})
        form = flow["data_schema"]({})
        await hass.config_entries.options.async_configure(flow["flow_id"], form)
        await hass.async_block_till_done()
        assert entry.options["system"]["ignored_issues"] == [key]
        # Taken back, even while not raised
        info.issues = []
        data = (await ask(type="system_hub/host"))["result"]
        assert data["ignored_issues"] == [{**ignored, "raised": False}]
        data = (await ask(type="system_hub/host_ignore", key=key, ignore=False))["result"]
        assert data["ignored_issues"] == []
        assert (await ask(type="system_hub/host_ignore", key="<b>"))["error"]["code"] == "invalid_format"


def test_ignored_issues_read_from_the_options() -> None:
    assert host.ignored_issues({}) == []
    assert host.ignored_issues({"system": {"ignored_issues": "x"}}) == []
    # Written by hand in YAML, without the reference; one add-on's issue does not hide another's
    found = host.without_ignored(
        {"issues": [{"type": "boot_fail", "context": "addon", "reference": "a"}]}, ["free_space", "boot_fail|addon|b"]
    )
    assert [i["reference"] for i in found["issues"]] == ["a"]
    assert [(i["type"], i["context"], i["reference"]) for i in found["ignored_issues"]] == [
        ("free_space", "", None),
        ("boot_fail", "addon", "b"),
    ]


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
    assert (
        host.summary(
            {
                "unhealthy": [],
                "unsupported": [],
                "issues": [{"type": "no_current_backup"}],
                "backup_check": {"status": "covered"},
            }
        )["tone"]
        == "good"
    )
    assert (
        host.summary(
            {
                "unhealthy": [],
                "unsupported": [],
                "issues": [{"type": "no_current_backup"}],
                "backup_check": {"status": "partial"},
            }
        )["tone"]
        == "warn"
    )
    assert (
        host.summary(
            {
                "unhealthy": [],
                "unsupported": [],
                "issues": [{"type": "no_current_backup"}],
                "backup_check": {"status": "unknown"},
            }
        )["tone"]
        == "warn"
    )
    assert (
        host.summary(
            {
                "unhealthy": [],
                "unsupported": [],
                "issues": [{"type": "no_current_backup"}],
                "backup_check": {"status": "none"},
            }
        )["tone"]
        == "bad"
    )


def _backup_client(
    *,
    backups: list[SimpleNamespace],
    addons: list[SimpleNamespace] | None = None,
    details_by_slug: dict[str, SimpleNamespace] | None = None,
    default_mount: str | None = None,
    days_until_stale: int = 30,
) -> SimpleNamespace:
    resolution = SimpleNamespace(
        info=AsyncMock(
            return_value=SimpleNamespace(
                unhealthy=[],
                unsupported=[],
                issues=[SimpleNamespace(uuid=ISSUE, type="no_current_backup", context="system", reference=None)],
            )
        ),
        suggestions_for_issue=AsyncMock(
            return_value=[SimpleNamespace(uuid=FIX, type="create_full_backup", auto=False)]
        ),
    )
    backups_api = SimpleNamespace(
        info=AsyncMock(return_value=SimpleNamespace(days_until_stale=days_until_stale, backups=backups)),
        backup_info=AsyncMock(side_effect=lambda slug: (details_by_slug or {})[slug]),
    )
    return SimpleNamespace(
        resolution=resolution,
        host=SimpleNamespace(
            info=AsyncMock(
                return_value=SimpleNamespace(
                    disk_life_time=10.0,
                    dt_synchronized=True,
                    use_ntp=True,
                    operating_system="Home Assistant OS 17.0",
                    chassis="embedded",
                    deployment=None,
                )
            )
        ),
        addons=SimpleNamespace(list=AsyncMock(return_value=addons or [])),
        backups=backups_api,
        mounts=SimpleNamespace(info=AsyncMock(return_value=SimpleNamespace(default_backup_mount=default_mount))),
    )


async def test_backup_cross_check_levels(hass: HomeAssistant) -> None:
    """#259: cross-check no_current_backup against actual backup coverage and target location."""
    now = dt_util.utcnow()
    addons = [
        SimpleNamespace(slug="core_mosquitto", name="Mosquitto broker"),
        SimpleNamespace(slug="core_ssh", name="Terminal & SSH"),
    ]
    # 1. Newer addon-only backup + slightly older partial backup covering all essential parts (only media excluded)
    covered_backup = SimpleNamespace(
        slug="bk_auto",
        name="Automatic 2026.12",
        date=now - timedelta(hours=12),
        type="partial",
        location_attributes={".local": SimpleNamespace(protected=True, size_bytes=1024)},
        content=SimpleNamespace(
            homeassistant=True,
            addons=["core_mosquitto", "core_ssh"],
            folders=["share", "ssl"],
        ),
    )
    addon_only = SimpleNamespace(
        slug="bk_addon",
        name="Pre-update ssh",
        date=now - timedelta(hours=2),
        type="partial",
        location_attributes={".local": SimpleNamespace(protected=False, size_bytes=256)},
        content=SimpleNamespace(homeassistant=False, addons=["core_ssh"], folders=[]),
    )
    client = _backup_client(
        backups=[addon_only, covered_backup],
        addons=addons,
        details_by_slug={"bk_auto": SimpleNamespace(homeassistant_exclude_database=False)},
        default_mount="nas_backup",
    )
    with patch.object(host, "_client", return_value=client):
        data = await host.async_refresh(hass)
    assert data["backup_check"]["status"] == "covered"
    assert data["backup_check"]["backup_name"] == "Automatic 2026.12"
    assert data["backup_check"]["excluded_optional"] == ["media", "addons/local"]
    assert data["backup_target"] == {"encrypted": False, "location": "mount", "mount": "nas_backup"}
    assert host.summary(data)["tone"] == "good"

    # 2. Incomplete: missing database + Mosquitto + share folder
    partial_backup = SimpleNamespace(
        slug="bk_partial",
        name="Partial",
        date=now - timedelta(days=1),
        type="partial",
        location_attributes={".local": SimpleNamespace(protected=True, size_bytes=512)},
        content=SimpleNamespace(homeassistant=True, addons=["core_ssh"], folders=["ssl"]),
    )
    client = _backup_client(
        backups=[partial_backup],
        addons=addons,
        details_by_slug={"bk_partial": SimpleNamespace(homeassistant_exclude_database=True)},
        default_mount=None,
    )
    with patch.object(host, "_client", return_value=client):
        data = await host.async_refresh(hass)
    assert data["backup_check"]["status"] == "partial"
    assert data["backup_check"]["missing"] == [
        {"kind": "database"},
        {"kind": "folder", "id": "share"},
        {"kind": "addon", "slug": "core_mosquitto", "name": "Mosquitto broker"},
    ]
    assert data["backup_target"] == {"encrypted": False, "location": "local", "mount": None}
    assert host.summary(data)["tone"] == "warn"

    # 3. None: only stale backup (> days_until_stale)
    stale_backup = SimpleNamespace(
        slug="bk_old",
        name="Old",
        date=now - timedelta(days=45),
        type="full",
        location_attributes={".local": SimpleNamespace(protected=True, size_bytes=512)},
        content=SimpleNamespace(homeassistant=True, addons=["core_mosquitto", "core_ssh"], folders=["share", "ssl"]),
    )
    client = _backup_client(backups=[stale_backup], addons=addons, days_until_stale=30)
    with patch.object(host, "_client", return_value=client):
        data = await host.async_refresh(hass)
    assert data["backup_check"]["status"] == "none"
    assert host.summary(data)["tone"] == "bad"

    # 4. Unknown: database inclusion unknown (homeassistant_exclude_database=None)
    client = _backup_client(
        backups=[covered_backup],
        addons=addons,
        details_by_slug={"bk_auto": SimpleNamespace(homeassistant_exclude_database=None)},
    )
    with patch.object(host, "_client", return_value=client):
        data = await host.async_refresh(hass)
    assert data["backup_check"]["status"] == "unknown"
    assert data["backup_check"]["reason"] == "database_unverified"
    assert host.summary(data)["tone"] == "warn"

    # 5. Cloud-only backup via BackupManager fallback when Supervisor has no recent backups
    client = _backup_client(backups=[], addons=addons)
    cloud_backup = SimpleNamespace(
        backup_id="cloud_1",
        name="Cloud nightly",
        date=(now - timedelta(hours=6)).isoformat(),
        agents={"cloud.backup": SimpleNamespace(protected=True, size=2048)},
        homeassistant_included=True,
        database_included=True,
        addons=[SimpleNamespace(slug="core_mosquitto"), SimpleNamespace(slug="core_ssh")],
        folders=["share", "ssl"],
        failed_addons=[],
        failed_folders=[],
    )
    hass.data["backup"] = SimpleNamespace(async_get_backups=AsyncMock(return_value=({"cloud_1": cloud_backup}, {})))
    try:
        with patch.object(host, "_client", return_value=client):
            data = await host.async_refresh(hass)
    finally:
        hass.data.pop("backup", None)
    assert data["backup_check"]["status"] == "covered"
    assert data["backup_check"]["backup_name"] == "Cloud nightly"
    assert host.summary(data)["tone"] == "good"

    # 6. The database in an add-on: Home Assistant's own file left out is not a gap, for either source
    client = _backup_client(
        backups=[covered_backup],
        addons=addons,
        details_by_slug={"bk_auto": SimpleNamespace(homeassistant_exclude_database=True)},
    )
    for addon, status in (("core_mariadb", "covered"), (None, "partial")):
        with (
            patch.object(host, "_client", return_value=client),
            patch.object(host, "database_addon", return_value=addon),
        ):
            data = await host.async_refresh(hass)
        assert data["backup_check"]["status"] == status

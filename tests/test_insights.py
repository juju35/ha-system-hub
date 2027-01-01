"""3.21.0: breaking changes, broken references, startup, disk forecast, certificates, inactive automations, firmware,
maintenance mode and weekly report."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.system_hub import forecast, maintenance, report, startup
from custom_components.system_hub.automations.inactive import inactive
from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.forecast import growth, measure, projection, slope
from custom_components.system_hub.marketplace import breaking
from custom_components.system_hub.orphans import leftovers
from custom_components.system_hub.orphans.broken import Checker, card_entities
from custom_components.system_hub.orphans.options import deleted_in_options
from custom_components.system_hub.security import certificates
from custom_components.system_hub.silent.firmware import firmware_state

RELEASE = """
<h2 id="whats-new">What's new</h2><p>…</p>
<h2 id="backward-incompatible-changes">Backward-incompatible changes</h2>
<details><summary><strong>MQTT</strong></summary>
<p>The <code>discovery_prefix</code> option is removed from YAML.</p>
<p>([@someone] - [#123]) ([documentation](/integrations/mqtt))</p></details>
<details><summary>Template</summary><p>Legacy template sensors are no longer loaded.</p>
<p>([documentation](https://www.home-assistant.io/integrations/template/))</p></details>
<details><summary>Some Cloud</summary><p>Gone.</p><p>([documentation](/integrations/some_cloud))</p></details>
<h2 id="farewell">Farewell</h2><details><summary>Not this one</summary></details>
"""


async def _setup(hass: HomeAssistant, modules: list[str], **options) -> MockConfigEntry:
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: modules, **options})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _bare(refs: list[dict]) -> list[dict]:
    """The references without what the Cleanup tab adds for snoozing and following (key, fingerprint, state)."""
    return [{k: v for k, v in r.items() if k not in ("key", "fp", "state")} for r in refs]


async def _ws(hass: HomeAssistant, hass_ws_client, msg: dict) -> dict:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(msg)
    return await client.receive_json()


# ── Breaking changes ──


def test_breaking_changes_parsed_and_matched() -> None:
    blocks = breaking.parse(RELEASE)
    assert [b["name"] for b in blocks] == ["MQTT", "Template", "Some Cloud"]
    assert blocks[0]["domains"] == ["mqtt"]
    assert blocks[0]["summary"] == "The discovery_prefix option is removed from YAML."
    found = breaking.relevant(blocks, {"mqtt": "mqtt", "template": "template"})
    assert [(b["name"], b["domain"]) for b in found] == [("MQTT", "mqtt"), ("Template", "template")]
    assert breaking.parse("<h2>Nothing</h2>") == []


async def test_breaking_changes_read_once_and_only_from_the_release_notes(hass: HomeAssistant, aioclient_mock) -> None:
    url = "https://www.home-assistant.io/blog/2026/12/03/release-202612/"
    aioclient_mock.get(url, text=RELEASE)
    hass.config.components.add("mqtt")
    result = await breaking.async_breaking_changes(hass, "2026.12.0", url)
    assert [b["domain"] for b in result["relevant"]] == ["mqtt"]
    assert result["others"] == 2
    await breaking.async_breaking_changes(hass, "2026.12.0", url)
    assert aioclient_mock.call_count == 1
    other = await breaking.async_breaking_changes(hass, "2026.12.0", "https://example.com/notes")
    assert other["error"] == "no_release_notes"
    assert aioclient_mock.call_count == 1


def _core(hass: HomeAssistant, installed: str, latest: str, url: str) -> None:
    attrs = {"installed_version": installed, "latest_version": latest, "release_url": url}
    hass.states.async_set("update.home_assistant_core_update", "on", attrs)


async def test_breaking_changes_command(hass: HomeAssistant, hass_ws_client, aioclient_mock) -> None:
    url = "https://www.home-assistant.io/latest-release-notes/"
    aioclient_mock.get(url, text=RELEASE)
    await _setup(hass, ["marketplace"])
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/breaking_changes"})
    assert response["success"] is True
    assert response["result"] is None  # no Core update
    _core(hass, "2026.11.4", "2026.12.0", url)
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/breaking_changes"})
    assert response["result"]["version"] == "2026.12.0"
    assert response["result"]["others"] == 3  # MQTT and Template are not set up in this test
    assert response["result"]["skipped"] is False
    # Releases skipped in between: only the latest one's notes are read, and the panel says so
    _core(hass, "2026.9.2", "2026.12.0", url)
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/breaking_changes"})
    assert response["result"]["skipped"] is True
    # A patch release: no new breaking change, nothing read
    _core(hass, "2026.12.0", "2026.12.1", url)
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/breaking_changes"})
    assert response["result"] is None


# ── Broken references ──


def test_card_entities() -> None:
    config = {
        "views": [
            {
                "cards": [
                    {"type": "tile", "entity": "light.salon"},
                    {"type": "entities", "entities": ["sensor.a", {"entity": "sensor.b"}, {"type": "divider"}]},
                    {"type": "markdown", "content": "sensor.not_read"},
                    {"type": "picture-glance", "camera_image": "camera.door", "entity": "not an id"},
                ]
            }
        ]
    }
    assert card_entities(config) == {"light.salon", "sensor.a", "sensor.b", "camera.door"}


async def test_broken_references(hass: HomeAssistant, hass_ws_client) -> None:
    assert await async_setup_component(hass, "light", {})
    hass.states.async_set("light.salon_ceiling", "on")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {
                    "id": "evening",
                    "alias": "Evening",
                    "triggers": [{"trigger": "state", "entity_id": "light.salon_ceiling"}],
                    "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.salon_celing_old"}}],
                },
                {
                    "id": "fine",
                    "alias": "Fine",
                    "triggers": [{"trigger": "state", "entity_id": "light.salon_ceiling"}],
                    "actions": [],
                },
            ]
        },
    )
    await hass.async_block_till_done()
    entry = await _setup(hass, ["orphans"])
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/references", "force": True})
    result = response["result"]
    assert result["count"] == 1
    assert result["counts"]["automation"] == 1
    item = result["items"][0]
    assert item["name"] == "Evening"
    assert item["edit"] == "/config/automation/edit/evening"
    assert _bare(item["refs"]) == [
        {"type": "entity", "id": "light.salon_celing_old", "suggestion": "light.salon_ceiling"}
    ]

    key = "automation.evening|light.salon_celing_old"
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/references_ignore", "key": key})
    assert response["result"] == {"ignored": [key]}
    assert entry.options["orphans"]["ignored_references"] == [key]
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/references"})
    assert response["result"]["count"] == 0
    assert response["result"]["ignored"] == 1
    state = await _ws(hass, hass_ws_client, {"type": "system_hub/state"})
    assert state["result"]["orphans"]["broken"] == 0


async def test_broken_references_of_every_kind(hass: HomeAssistant, hass_ws_client) -> None:
    """Actions, notifications, zones, trigger IDs, areas, helper sources and group members gone."""
    assert await async_setup_component(hass, "light", {})
    hass.states.async_set("light.hall", "on")
    hass.states.async_set("binary_sensor.motion", "off")
    hass.states.async_set("sensor.dryer_power", "12")
    area = ar.async_get(hass).async_create("Hall")
    hass.services.async_register("notify", "mobile_app_pixel_9", lambda call: None)
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {
                    "id": "night",
                    "alias": "Night",
                    "triggers": [
                        {"trigger": "state", "entity_id": "binary_sensor.motion", "id": "evening"},
                        {
                            "trigger": "zone",
                            "entity_id": "binary_sensor.motion",
                            "zone": "zone.office",
                            "event": "enter",
                        },
                    ],
                    "conditions": [{"condition": "trigger", "id": "night"}],
                    "actions": [
                        {"action": "light.turn_onn", "target": {"area_id": [area.id, "attic"]}},
                        {"action": "notify.mobile_app_pixel_6", "data": {"message": "hi"}},
                        {"action": "notify.{{ 'x' }}"},
                        {"choose": [{"conditions": [{"condition": "trigger", "id": "evening"}], "sequence": []}]},
                    ],
                },
            ]
        },
    )
    helper = MockConfigEntry(
        domain="min_max", title="Total power", options={"entity_ids": ["sensor.dryer_power", "sensor.gone_plug"]}
    )
    helper.add_to_hass(hass)
    hass.states.async_set(
        "group.downstairs", "on", {"entity_id": ["light.hall", "light.old_lamp"], "friendly_name": "Downstairs"}
    )
    await hass.async_block_till_done()
    await _setup(hass, ["orphans"])
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/references", "force": True})
    result = response["result"]
    by_kind = {i["kind"]: i for i in result["items"]}
    refs = {(r["type"], r["id"]): r for r in by_kind["automation"]["refs"]}
    assert set(refs) == {
        ("area", "attic"),
        ("zone", "zone.office"),
        ("action", "light.turn_onn"),
        ("notify", "notify.mobile_app_pixel_6"),
        ("trigger_id", "night"),
    }
    assert refs[("action", "light.turn_onn")]["suggestion"] == "light.turn_on"
    assert refs[("notify", "notify.mobile_app_pixel_6")]["suggestion"] == "notify.mobile_app_pixel_9"
    assert refs[("trigger_id", "night")]["known"] == ["1", "evening"]
    assert _bare(by_kind["helper"]["refs"]) == [{"type": "source", "id": "sensor.gone_plug", "suggestion": None}]
    assert by_kind["helper"]["edit"] == "/config/integrations/integration/min_max"
    assert _bare(by_kind["group"]["refs"]) == [{"type": "member", "id": "light.old_lamp", "suggestion": None}]
    assert result["counts"]["helper"] == 1
    assert result["counts"]["group"] == 1
    assert result["types"] == {
        "area": 1,
        "zone": 1,
        "action": 1,
        "notify": 1,
        "trigger_id": 1,
        "source": 1,
        "member": 1,
    }
    assert result["count"] == 7


# ── Startup ──


async def test_deleted_entities_in_the_options_of_an_integration(hass: HomeAssistant, hass_ws_client) -> None:
    registry = er.async_get(hass)
    for name in ("deleted", "back", "kept"):
        registry.async_get_or_create("sensor", "demo", name, suggested_object_id=name)
    for name in ("deleted", "back"):
        registry.async_remove(f"sensor.{name}")
    hass.states.async_set("sensor.back", "1")
    options = {
        "rooms": [{"name": "Attic", "sensor": "sensor.deleted"}, {"sensor": "sensor.kept"}],
        "offsets": {"sensor.deleted": 2, "My secret key": {"sensors": ["sensor.back", "sensor.deleted"]}},
        "never": "sensor.never_existed",
        "note": "sensor.deleted was in the attic",
        "token": "s3cr3t",
    }
    MockConfigEntry(domain="demo", title="Comfort", options=options).add_to_hass(hass)
    MockConfigEntry(domain="demo", title="Off", options=options, disabled_by=ConfigEntryDisabler.USER).add_to_hass(hass)
    MockConfigEntry(domain="min_max", title="Mean", options={"entity_ids": ["sensor.deleted"]}).add_to_hass(hass)
    await _setup(hass, ["orphans"])
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/references", "force": True})
    result = response["result"]
    assert result["counts"]["integration"] == 1
    # The helper keeps its own finding, once
    assert result["types"] == {"option": 1, "source": 1}
    item = next(i for i in result["items"] if i["kind"] == "integration")
    assert (item["name"], item["domain"], item["edit"]) == (
        "Comfort",
        "demo",
        "/config/integrations/integration/demo",
    )
    assert "fixable" not in item
    assert _bare(item["refs"]) == [
        {
            "type": "option",
            "id": "sensor.deleted",
            "suggestion": None,
            # Where, never what the options hold: a key the user typed is hidden too
            "paths": ["offsets.sensor.deleted", "offsets.….sensors[1]", "rooms[0].sensor"],
        }
    ]
    assert "s3cr3t" not in str(result)
    assert "secret" not in str(result)


async def test_deleted_entity_in_many_places(hass: HomeAssistant) -> None:
    registry = er.async_get(hass)
    registry.async_get_or_create("sensor", "demo", "deleted", suggested_object_id="deleted")
    registry.async_remove("sensor.deleted")
    MockConfigEntry(domain="demo", options={"sensors": ["sensor.deleted"] * 7}).add_to_hass(hass)
    ref = deleted_in_options(hass, Checker(hass))[0]["refs"][0]
    assert (len(ref["paths"]), ref["more"]) == (5, 2)


def test_startup_summary() -> None:
    runs = [
        {
            "at": f"2026-12-0{i}T08:00:00+00:00",
            "duration": 40.0 + i,
            "version": "2026.11.4",
            "timings": {"matter": 7.0, "zha": 5.0},
        }
        for i in range(1, 5)
    ]
    runs.append(
        {
            "at": "2026-12-05T08:00:00+00:00",
            "duration": 52.0,
            "version": "2026.12.0",
            "timings": {"matter": 11.2, "zha": 5.1, "new": 1.0},
        }
    )
    result = startup.summary(runs)
    assert result["median"] == 42.5
    assert result["delta"] == 9.5
    assert [i["domain"] for i in result["integrations"]] == ["matter", "zha", "new"]
    assert result["integrations"][0] | {} == {
        "domain": "matter",
        "seconds": 11.2,
        "median": 7.0,
        "delta": 4.2,
        "slower": True,
    }
    assert result["integrations"][1]["slower"] is False
    assert result["integrations"][2]["median"] is None
    assert result["slower"] == ["matter"]
    assert startup.summary([])["last"] is None
    # Thresholds raised: +4.2 s is not 5 s over
    assert startup.summary(runs, {"slower_seconds": 5})["slower"] == []
    assert startup.summary(runs, {"slower_percent": 70})["slower"] == []
    assert startup.settings({"slower_seconds": "x", "slower_percent": -3}) == {
        "slower_seconds": 1.0,
        "slower_percent": 0,
    }
    # Acknowledged: still listed, no longer a warning; a newer start warns again
    acked = startup.summary(runs, None, runs[-1]["at"])
    assert acked["slower"] == []
    assert acked["acknowledged"] == ["matter"]
    assert startup.summary(runs, None, runs[-2]["at"])["slower"] == ["matter"]


async def test_startup_acknowledged_and_set(hass: HomeAssistant, hass_ws_client, hass_storage: dict) -> None:
    run = {"at": "2026-12-05T08:00:00+00:00", "duration": 60.0, "version": "2026.12.0", "timings": {"zha": 9.0}}
    before = [{**run, "at": f"2026-12-0{i}T08:00:00+00:00", "duration": 40.0, "timings": {"zha": 3.0}} for i in (1, 2)]
    entry = await _setup(hass, ["startup"], startup={"slower_seconds": 2, "slower_percent": 50})
    entry.runtime_data.startup.runs = [*before, run]
    state = entry.runtime_data.startup.state()
    assert state["slower"] == ["zha"]
    assert (state["slower_seconds"], state["slower_percent"]) == (2.0, 50)
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/startup_ack"})
    assert response["result"]["slower"] == []
    assert response["result"]["acknowledged"] == ["zha"]
    await hass.async_block_till_done()
    assert hass_storage["system_hub.startup"]["data"]["acknowledged"] == run["at"]


async def test_startup_recorded_once_per_run(hass: HomeAssistant, hass_ws_client, hass_storage: dict) -> None:
    with patch.object(startup, "async_get_setup_timings", return_value={"zha": 3.0, "matter": 6.0}):
        entry = await _setup(hass, ["startup"])
        state = (await _ws(hass, hass_ws_client, {"type": "system_hub/state"}))["result"]
        # Set up after the start: its timings, without a duration
        assert state["startup"]["last"]["duration"] is None
        assert [i["domain"] for i in state["startup"]["integrations"]] == ["matter", "zha"]
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert len(hass_storage["system_hub.startup"]["data"]["runs"]) == 1


def test_process_started_reads_proc() -> None:
    started = startup.process_started()
    assert started is None or started > 1_000_000_000


async def test_startup_waits_again_after_an_early_reload(hass: HomeAssistant) -> None:
    """Unloaded before Home Assistant has started: the tracker of the reloaded entry waits for the start instead."""
    from homeassistant.core import CoreState

    hass.set_state(CoreState.starting)
    tracker = startup.StartupTracker(hass)
    await tracker.async_start()
    assert hass.data[DOMAIN]["startup"] is True
    tracker.async_stop()
    assert "startup" not in hass.data[DOMAIN]
    hass.set_state(CoreState.running)


async def test_startup_turned_on_by_the_migration(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, minor_version=1, options={CONF_MODULES: ["watchdog"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.minor_version == 3
    assert entry.options[CONF_MODULES] == ["startup", "watchdog"]


# ── Disk forecast ──


def test_disk_projection() -> None:
    points = [(float(d), 50 + d * 0.5) for d in range(30)]
    assert round(slope(points), 3) == 0.5
    today = dt.datetime(2026, 12, 5, tzinfo=dt.UTC)
    result = projection(points, 65.0, today)
    assert result == {"per_week": 3.5, "days": 70, "full": "2027-02-13", "tone": "good"}
    assert projection(points, 90.0, today)["tone"] == "warn"
    assert projection(points, 98.0, today)["tone"] == "bad"
    assert projection([(0.0, 50.0)] * 3, 50.0, today)["tone"] is None
    flat = [(float(d), 50.0) for d in range(10)]
    assert projection(flat, 50.0, today) == {"per_week": 0.0, "days": None, "full": None, "tone": "good"}


def test_folder_growth(tmp_path: Path) -> None:
    (tmp_path / "backup").mkdir()
    (tmp_path / "backup" / "full.tar").write_bytes(b"z" * 50)
    (tmp_path / "home-assistant_v2.db").write_bytes(b"x" * 1000)
    (tmp_path / "mcp_backups").mkdir()
    (tmp_path / "mcp_backups" / "a.yaml").write_bytes(b"y" * 300)
    # Never the test machine's own /backup, /media, /share
    with patch.object(forecast, "FOLDERS", (("backups", str(tmp_path / "backup")),)):
        sizes = measure(str(tmp_path), ["mcp_backups", "missing"])
    assert sizes["backups"] == 50
    assert "media" not in sizes
    assert sizes["database"] == 1000
    assert sizes["folder:mcp_backups"] == 300
    assert "folder:missing" not in sizes
    snapshots = {
        "2026-11-28": {"database": 1000, "media": 10},
        "2026-12-05": {"database": 8000, "media": 10, "logs": 5},
    }
    assert growth(snapshots) == [
        {"key": "database", "size": 8000, "weekly": 7000},
        {"key": "media", "size": 10, "weekly": 0},
        {"key": "logs", "size": 5, "weekly": None},
    ]


async def test_forecast_command(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass, [])
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/forecast"})
    assert response["success"] is True
    assert response["result"]["disks"] == []


async def test_forecast_from_the_recorder(hass: HomeAssistant, hass_ws_client) -> None:
    """The disk's day means of 30 days: +1 point a day from 80 %, full in 20 days."""
    er.async_get(hass).async_get_or_create(
        "sensor",
        "systemmonitor",
        "disk_use_percent_/",
        suggested_object_id="disk_use",
        translation_key="disk_use_percent",
    )
    hass.states.async_set("sensor.disk_use", "80", {"friendly_name": "Disk usage /"})
    hass.config.components.add("recorder")
    seen = {}

    def stats(_hass, start, _end, ids, period, _units, types):
        seen.update(ids=ids, period=period, types=types)
        return {"sensor.disk_use": [{"start": start.timestamp() + i * 86400, "mean": 70.0 + i} for i in range(11)]}

    recorder = AsyncMock()
    recorder.async_add_executor_job = hass.async_add_executor_job
    await _setup(hass, [])
    with (
        patch("homeassistant.components.recorder.get_instance", return_value=recorder),
        patch("homeassistant.components.recorder.statistics.statistics_during_period", side_effect=stats),
    ):
        response = await _ws(hass, hass_ws_client, {"type": "system_hub/forecast"})
    assert seen == {"ids": {"sensor.disk_use"}, "period": "day", "types": {"mean"}}
    [disk] = response["result"]["disks"]
    assert disk["entity_id"] == "sensor.disk_use"
    assert disk["percent"] == 80.0
    assert len(disk["history"]) == 11
    assert disk["days"] == 20
    assert disk["tone"] == "warn"


# ── Certificates ──


def _certificate(path: Path, days: int, common: str = "ha.example.org", ca: bool = False) -> x509.Certificate:
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, common)])
    now = dt.datetime.now(dt.UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(1)
        .not_valid_before(now - dt.timedelta(days=90))
        .not_valid_after(now + dt.timedelta(days=days, hours=1))
        .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cert


async def test_certificates(hass: HomeAssistant, tmp_path: Path) -> None:
    _certificate(tmp_path / "fullchain.pem", 12)
    _certificate(tmp_path / "other.crt", 200, "other.example.org")
    # Left out: a CA's chain, certbot's archive, a renewal's older twin
    _certificate(tmp_path / "chain.pem", 2, "R11", ca=True)
    _certificate(tmp_path / "archive" / "ha.example.org" / "cert1.pem", -40)
    _certificate(tmp_path / "old" / "fullchain.pem", 3)
    (tmp_path / "privkey.pem").write_text("-----BEGIN PRIVATE KEY-----\n")
    (tmp_path / "notes.pem").write_text("not a certificate")
    with patch.object(certificates, "SSL_DIR", tmp_path):
        found = await certificates.async_certificates(hass, 30)
    assert [(c["where"].rsplit("/", 1)[-1], c["days"], c["tone"]) for c in found] == [
        ("fullchain.pem", 12, "warn"),
        ("other.crt", 200, "good"),
    ]
    assert found[0]["names"] == ["ha.example.org"]
    assert found[0]["self_signed"] is True
    assert certificates.tone(-1, 30) == "bad"


async def test_certificate_of_the_external_address(hass: HomeAssistant, tmp_path: Path) -> None:
    cert = _certificate(tmp_path / "site.pem", 5, "home.example.org")
    der = cert.public_bytes(serialization.Encoding.DER)
    ssl_object = type("SSLObject", (), {"getpeercert": lambda self, binary_form: der})()
    writer = AsyncMock()
    writer.close = lambda: None
    writer.get_extra_info = lambda name: ssl_object
    hass.config.external_url = "https://home.example.org:8443"
    with (
        patch.object(certificates, "SSL_DIR", tmp_path / "none"),
        patch("asyncio.open_connection", AsyncMock(return_value=(None, writer))) as connect,
    ):
        found = await certificates.async_certificates(hass, 30)
    assert connect.await_args.args[:2] == ("home.example.org", 8443)
    assert connect.await_args.kwargs["server_hostname"] == "home.example.org"
    assert [(c["source"], c["where"], c["days"], c["tone"]) for c in found] == [
        ("url", "home.example.org:8443", 5, "warn")
    ]
    assert await certificates.read_url("http://home.example.org", dt_util.utcnow()) is None


# ── Inactive automations ──


async def test_inactive_automations(hass: HomeAssistant, hass_ws_client) -> None:
    now = dt_util.utcnow()
    hass.states.async_set(
        "automation.recent", "on", {"last_triggered": (now - dt.timedelta(days=2)).isoformat(), "id": "1"}
    )
    hass.states.async_set(
        "automation.old", "on", {"last_triggered": (now - dt.timedelta(days=90)).isoformat(), "id": "2"}
    )
    hass.states.async_set("automation.never", "on", {"last_triggered": None})
    hass.states.async_set("automation.off", "off", {"last_triggered": None})
    # Created yesterday: not inactive yet, though it never ran
    er.async_get(hass).async_get_or_create("automation", "automation", "new", suggested_object_id="new")
    hass.states.async_set("automation.new", "on", {"last_triggered": None})
    found = inactive(hass, {"inactive_days": 30})
    assert [(a["entity_id"], a["enabled"]) for a in found["list"]] == [
        ("automation.never", True),
        ("automation.old", True),
        ("automation.off", False),
    ]
    assert found["list"][1]["edit"] == "/config/automation/edit/2"
    entry = await _setup(hass, ["automations"], automations={"inactive_days": 30})
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/automations_ignore", "entity_id": "automation.old"})
    assert response["result"] == {"ignored": ["automation.old"]}
    assert entry.options["automations"]["ignored_inactive"] == ["automation.old"]
    state = (await _ws(hass, hass_ws_client, {"type": "system_hub/state"}))["result"]
    assert [a["entity_id"] for a in state["automations"]["inactive"]["list"]] == ["automation.never", "automation.off"]


# ── Firmware ──


async def test_firmware(hass: HomeAssistant, hass_ws_client) -> None:
    zha = MockConfigEntry(domain="zha")
    zha.add_to_hass(hass)
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    coordinator = devices.async_get_or_create(
        config_entry_id=zha.entry_id,
        identifiers={("zha", "00:11")},
        name="Coordinator",
        model="EZSP",
        sw_version="7.4.4",
    )
    plug = devices.async_get_or_create(config_entry_id=zha.entry_id, identifiers={("zha", "00:22")}, name="Plug")
    remote = devices.async_get_or_create(config_entry_id=zha.entry_id, identifiers={("zha", "00:33")}, name="Remote")
    # Some integrations give identifiers of three parts: read, never a crash
    other = MockConfigEntry(domain="other")
    other.add_to_hass(hass)
    devices.async_get_or_create(config_entry_id=other.entry_id, identifiers={("other", "cn", "123")}, name="Heater")
    # Routed through the coordinator (set after: via_device is deprecated in async_get_or_create)
    plug = devices.async_update_device(plug.id, via_device_id=coordinator.id)
    remote = devices.async_update_device(remote.id, via_device_id=coordinator.id)
    for device, object_id, on in ((plug, "plug_firmware", True), (remote, "remote_firmware", True)):
        entities.async_get_or_create("update", "zha", object_id, device_id=device.id, suggested_object_id=object_id)
        hass.states.async_set(
            f"update.{object_id}", "on" if on else "off", {"installed_version": "1", "latest_version": "2"}
        )
    entities.async_get_or_create(
        "sensor", "zha", "remote_battery", device_id=remote.id, original_device_class="battery"
    )
    # An MQTT device on Wi-Fi (Tasmota): not a radio network's
    tasmota = MockConfigEntry(domain="mqtt")
    tasmota.add_to_hass(hass)
    wifi = devices.async_get_or_create(
        config_entry_id=tasmota.entry_id, identifiers={("mqtt", "tasmota_1")}, name="Wi-Fi plug"
    )
    entities.async_get_or_create(
        "update", "mqtt", "wifi_plug_firmware", device_id=wifi.id, suggested_object_id="wifi_fw"
    )
    hass.states.async_set("update.wifi_fw", "on", {"installed_version": "1", "latest_version": "2"})
    state = firmware_state(hass)
    assert [(c["name"], c["network"], c["version"]) for c in state["coordinators"]] == [
        ("Coordinator", "zigbee", "7.4.4")
    ]
    # Mains devices first, battery ones last
    assert [(u["name"], u["battery"]) for u in state["updates"]] == [("Plug", False), ("Remote", True)]
    assert coordinator.id not in {u["device_id"] for u in state["updates"]}
    await _setup(hass, ["silent"])
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/firmware"})
    assert len(response["result"]["updates"]) == 2


# ── Maintenance mode ──


async def test_maintenance_mode(hass: HomeAssistant, hass_ws_client, freezer, hass_storage: dict) -> None:
    await _setup(hass, ["batteries"])
    switch = "switch.system_hub_maintenance_mode"
    assert hass.states.get(switch).state == "off"
    response = await _ws(
        hass, hass_ws_client, {"type": "system_hub/maintenance", "action": "start", "minutes": 30, "reason": "Zigbee"}
    )
    assert response["result"]["active"] is True
    assert response["result"]["reason"] == "Zigbee"
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == "on"
    assert maintenance.active(hass)
    assert hass_storage["system_hub.maintenance"]["data"]["reason"] == "Zigbee"
    state = (await _ws(hass, hass_ws_client, {"type": "system_hub/state"}))["result"]
    assert state["maintenance"]["active"] is True

    response = await _ws(hass, hass_ws_client, {"type": "system_hub/maintenance", "action": "extend", "minutes": 60})
    until = dt_util.parse_datetime(response["result"]["until"])
    assert 89 <= (until - dt_util.utcnow()).total_seconds() / 60 <= 91

    freezer.tick(dt.timedelta(minutes=91))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert not maintenance.active(hass)
    assert hass.states.get(switch).state == "off"

    # From the switch (anyone, a voice assistant): a week at most
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    mode = maintenance.get(hass)
    assert mode.until - mode.started == dt.timedelta(minutes=maintenance.MAX_MINUTES)
    await hass.services.async_call(DOMAIN, "maintenance_stop", {}, blocking=True)
    assert not maintenance.active(hass)
    await hass.services.async_call(DOMAIN, "maintenance_start", {"duration": 5, "reason": "x"}, blocking=True)
    assert maintenance.active(hass)


async def test_maintenance_silences_the_notifications(hass: HomeAssistant) -> None:
    from custom_components.system_hub.notify import async_send_notify  # noqa: F401 - the notify path itself

    entry = await _setup(hass, ["batteries"])
    await maintenance.get(hass).async_start(10)
    await entry.runtime_data.batteries._async_send("Title", "Message")
    assert not persistent_notification._async_get_or_create_notifications(hass)


async def test_maintenance_restored_after_a_restart(hass: HomeAssistant, hass_storage: dict) -> None:
    until = (dt_util.utcnow() + dt.timedelta(hours=1)).isoformat()
    hass_storage["system_hub.maintenance"] = {
        "version": 1,
        "key": "system_hub.maintenance",
        "data": {"started": dt_util.utcnow().isoformat(), "until": until, "reason": "migration"},
    }
    await _setup(hass, [])
    assert maintenance.active(hass)
    assert maintenance.get(hass).reason == "migration"


# ── Weekly report ──


def test_report_settings() -> None:
    assert report.settings(None) == {
        "enabled": False,
        "weekday": "sun",
        "time": "19:00",
        "notify_services": [],
        "persistent": True,
        "skip_if_ok": False,
        "sections": list(report.SECTIONS),
    }
    assert report.settings({"time": "25:99", "weekday": "x", "sections": ["disk", "nope"]})["time"] == "19:00"
    assert report.settings({"sections": ["disk", "nope"]})["sections"] == ["disk"]
    assert report.settings_options({"time": "07:30:00"})["time"] == "07:30"


async def test_report_sent(hass: HomeAssistant) -> None:
    hass.states.async_set("update.mushroom", "on", {"title": "Mushroom"})
    entry = await _setup(
        hass, ["batteries"], report={"enabled": True, "sections": ["updates", "batteries", "containers"]}
    )
    await hass.services.async_call(DOMAIN, "report_send", {}, blocking=True)
    notes = persistent_notification._async_get_or_create_notifications(hass)
    note = notes[report.NOTIFICATION_ID]
    assert note["title"].startswith("System Hub weekly report")
    # The containers' line is left out: that module is off
    assert note["message"].splitlines() == ["🟠 1 updates waiting: Mushroom", "🟢 No battery low"]

    chosen = report.settings({"skip_if_ok": True, "sections": ["batteries"]})
    persistent_notification.async_dismiss(hass, report.NOTIFICATION_ID)
    assert await report.async_send(hass, entry.runtime_data, chosen) is False
    chosen = report.settings({"sections": ["updates"]})
    await maintenance.get(hass).async_start(10)
    assert await report.async_send(hass, entry.runtime_data, chosen) is False
    assert await report.async_send(hass, entry.runtime_data, chosen, preview=True) is True


async def test_report_settings_section(hass: HomeAssistant, hass_ws_client) -> None:
    """The Settings tab's section: each part as it reads now, saved without a reload and scheduled at once."""
    hass.states.async_set("update.mushroom", "on", {"title": "Mushroom"})
    entry = await _setup(hass, ["batteries"])
    state = (await _ws(hass, hass_ws_client, {"type": "system_hub/report"}))["result"]
    assert state["settings"]["enabled"] is False
    assert state["weekdays"][0] == "mon"
    parts = {p["key"]: p for p in state["parts"]}
    assert parts["updates"]["tone"] == "warn"
    assert parts["updates"]["text"] == "1 updates waiting: Mushroom"
    assert parts["batteries"]["tone"] == "good"
    # Its module off, named: no line; a part that fails says so, the others still read
    assert {k: parts["firmware"][k] for k in ("text", "module", "off", "failed")} == {
        "text": None,
        "module": "silent",
        "off": True,
        "failed": False,
    }
    with patch.dict(report.PARTS, {"disk": Mock(side_effect=RuntimeError("boom"))}):
        failed = {
            p["key"]: p for p in (await _ws(hass, hass_ws_client, {"type": "system_hub/report"}))["result"]["parts"]
        }
    assert (failed["disk"]["failed"], failed["disk"]["off"]) == (True, False)
    assert failed["updates"]["text"] == "1 updates waiting: Mushroom"

    chosen = {
        "enabled": True,
        "weekday": "mon",
        "time": "08:30",
        "notify_services": [],
        "persistent": True,
        "skip_if_ok": False,
        "sections": ["updates"],
    }
    # A preview with the settings on screen, not saved
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/report_save", "settings": chosen, "send": True})
    assert response["success"] is True
    assert report.NOTIFICATION_ID in persistent_notification._async_get_or_create_notifications(hass)
    assert "report" not in entry.options
    persistent_notification.async_dismiss(hass, report.NOTIFICATION_ID)

    setups = entry.runtime_data
    assert setups.report_unsub is None  # off
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/report_save", "settings": chosen})
    await hass.async_block_till_done()
    assert response["success"] is True
    assert entry.options["report"] == chosen
    assert entry.runtime_data is setups  # saved without a reload
    assert setups.report_unsub is not None  # scheduled at once

    bad = await _ws(hass, hass_ws_client, {"type": "system_hub/report_save", "settings": {**chosen, "time": "25:00"}})
    assert bad["success"] is False


async def test_report_week_parts_and_trend(hass: HomeAssistant, freezer) -> None:
    """Recurring faults and the devices behind an upstream from the outages, lingering repairs, the Sentinel's
    recovery rate; the figures kept per week, the move since the previous week in the report."""
    from homeassistant.helpers import issue_registry as ir  # noqa: PLC0415

    freezer.move_to("2026-12-10 10:00:00+00:00")
    entry = await _setup(hass, ["watchdog"])
    ir.async_create_issue(hass, "demo", "old", is_fixable=False, severity=ir.IssueSeverity.WARNING, translation_key="x")
    data = entry.runtime_data
    now = dt_util.utcnow()
    data.watchdog.history[:] = [
        {"kind": "reloaded", "at": now.isoformat()},
        {"kind": "reloaded", "at": now.isoformat()},
        {"kind": "reload_failed", "at": now.isoformat()},
        {"kind": "reloaded", "at": (now - dt.timedelta(days=9)).isoformat()},
    ]
    up = {"id": "router", "name": "Hall router", "count": 2, "behind": 11}
    incidents = [
        {"first": "plug", "devices": [{"id": "plug", "name": "Freezer plug"}], "upstream": None},
        {"first": "plug", "devices": [{"id": "plug", "name": "Freezer plug"}], "upstream": None},
        {"first": "plug", "devices": [{"id": "plug", "name": "Freezer plug"}], "upstream": up},
        {"first": "lamp", "devices": [{"id": "lamp", "name": "Lamp"}], "upstream": None},
    ]
    found = {"available": True, "incidents": incidents, "total": 4}
    chosen = report.settings({"sections": ["recurring", "dependencies", "repairs", "recovery"]})
    with patch("custom_components.system_hub.outages.async_outages", AsyncMock(return_value=found)):
        _title, body, _ok = await report.async_build(hass, data, chosen)
        lines = body.splitlines()
        # The issue is new: not lingering yet
        assert lines == [
            "🟠 Recurring faults: 1 (Freezer plug (3))",
            "🟠 High-impact dependencies: Hall router (11) (devices behind)",
            "🟢 No repair open for more than 7 days",
            "🟠 Sentinel recovery: 2 of 3 (67 %)",
        ]
        # A week later: the repair lingers, the trend moved
        freezer.tick(dt.timedelta(days=8))
        found["total"] = 2
        _title, body, _ok = await report.async_build(hass, data, chosen)
    assert "🟠 1 repairs open for more than 7 days (oldest: 8 days)" in body
    assert body.splitlines()[-1] == "Since last week: faults 4 → 2"
    weeks = await report.async_trend(hass)
    assert [w["faults"] for w in weeks] == [4, 2]
    assert weeks[0]["recovery"] == 67


async def test_report_scheduled(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-06 18:59:00+01:00")  # a Sunday
    await hass.config.async_set_time_zone("Europe/Paris")
    with patch.object(report, "async_send", AsyncMock()) as send:
        await _setup(hass, [], report={"enabled": True, "weekday": "sun", "time": "19:00"})
        freezer.tick(dt.timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert send.await_count == 1


async def test_report_settings_step(hass: HomeAssistant) -> None:
    entry = await _setup(hass, [])
    result = await hass.config_entries.options.async_init(entry.entry_id, context={"source": "system_hub_panel"})
    assert "report" in result["menu_options"]
    form = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "report"})
    assert form["step_id"] == "report"
    done = await hass.config_entries.options.async_configure(
        form["flow_id"],
        {
            "enabled": True,
            "weekday": "mon",
            "time": "08:15:00",
            "notify_services": [],
            "persistent": True,
            "skip_if_ok": True,
            "sections": ["disk"],
        },
    )
    assert done["type"] == "create_entry"
    assert entry.options["report"]["time"] == "08:15"
    assert entry.options["report"]["weekday"] == "mon"
    # The options saved reload System Hub: ended before the test, or its timers start once Home Assistant has stopped
    await hass.async_block_till_done()


async def test_startup_recorded_again_once_added_back(hass: HomeAssistant) -> None:
    """Removed then added back without a restart: the flag that records a start once per run is gone."""
    hass.data.setdefault(DOMAIN, {})[startup.DATA_KEY] = True
    await startup.async_remove(hass)
    assert startup.DATA_KEY not in hass.data[DOMAIN]


async def test_notifications_command(hass: HomeAssistant, hass_ws_client) -> None:
    """Settings → Notifications: where each module turned on sends its notifications, the report last."""
    await _setup(
        hass,
        ["security", "batteries", "containers"],
        security={"notify": True, "notify_services": ["notify.mobile_app_phone"]},
        containers={"notify": False},
        batteries={"notify_services": ["notify.mobile_app_tablet"]},
    )
    result = (await _ws(hass, hass_ws_client, {"type": "system_hub/notifications"}))["result"]
    assert result["maintenance"] is False
    assert result["modules"] == [
        {"module": "security", "on": True, "services": ["notify.mobile_app_phone"], "persistent": True},
        {"module": "containers", "on": False, "services": [], "persistent": False},
        {"module": "batteries", "on": True, "services": ["notify.mobile_app_tablet"], "persistent": True},
        {"module": "report", "on": False, "services": [], "persistent": True},
    ]


async def test_firmware_stick_and_coordinator_one_tile(hass: HomeAssistant) -> None:
    """A ZBT-2 and the ZHA coordinator running on it: one tile, named as the stick, with ZHA's firmware version and
    the stick's update."""
    from custom_components.system_hub.silent.firmware import firmware_state  # noqa: PLC0415

    zha = MockConfigEntry(domain="zha")
    stick_entry = MockConfigEntry(domain="homeassistant_connect_zbt2")
    zha.add_to_hass(hass)
    stick_entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    devices.async_get_or_create(
        config_entry_id=zha.entry_id,
        identifiers={("zha", "e0:72:a1")},
        name="Home Assistant Connect ZBT-2 (E072A1DAAFB4)",
        manufacturer="Nabu Casa",
        model="Home Assistant Connect ZBT-2",
        sw_version="EmberZNet 7.4.4.0",
    )
    stick = devices.async_get_or_create(
        config_entry_id=stick_entry.entry_id,
        identifiers={("homeassistant_connect_zbt2", "E072A1DAAFB4")},
        name="Home Assistant Connect ZBT-2",
        manufacturer="Nabu Casa",
        model="Home Assistant Connect ZBT-2",
    )
    er.async_get(hass).async_get_or_create(
        "update", "homeassistant_connect_zbt2", "fw", device_id=stick.id, suggested_object_id="zbt2_firmware"
    )
    hass.states.async_set("update.zbt2_firmware", "off", {"installed_version": None, "latest_version": None})
    [tile] = firmware_state(hass)["coordinators"]
    assert tile["name"] == "Home Assistant Connect ZBT-2"
    assert tile["version"] == "EmberZNet 7.4.4.0"
    assert tile["entity_id"] == "update.zbt2_firmware"
    assert "stick" not in tile


async def test_firmware_inventory(hass: HomeAssistant) -> None:
    """Every device of the networks with its firmware: not checked (its update knows no newer version, the ZLinky with
    no image in ZHA's folder), up to date, no update entity (a Matter device without OTA)."""
    from custom_components.system_hub.silent.firmware import firmware_state  # noqa: PLC0415

    zha, matter = MockConfigEntry(domain="zha"), MockConfigEntry(domain="matter")
    zha.add_to_hass(hass)
    matter.add_to_hass(hass)
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    coordinator = devices.async_get_or_create(
        config_entry_id=zha.entry_id, identifiers={("zha", "00:01")}, name="Coord"
    )
    zlinky = devices.async_get_or_create(config_entry_id=zha.entry_id, identifiers={("zha", "00:02")}, name="ZLinky")
    zlinky = devices.async_update_device(zlinky.id, via_device_id=coordinator.id)
    devices.async_get_or_create(
        config_entry_id=matter.entry_id, identifiers={("matter", "b")}, name="Blind", sw_version="2.1"
    )
    light = devices.async_get_or_create(config_entry_id=matter.entry_id, identifiers={("matter", "l")}, name="Light")
    for device, object_id, state, attrs in (
        (zlinky, "zlinky_fw", "unknown", {"installed_version": "0x00000001", "latest_version": None}),
        (light, "light_fw", "off", {"installed_version": "4.1.3", "latest_version": "4.1.3"}),
    ):
        platform = "zha" if device is zlinky else "matter"
        entities.async_get_or_create("update", platform, object_id, device_id=device.id, suggested_object_id=object_id)
        hass.states.async_set(f"update.{object_id}", state, attrs)
    found = {d["name"]: d for d in firmware_state(hass)["devices"]}
    assert set(found) == {"ZLinky", "Light", "Blind"}  # the coordinator apart
    assert (found["ZLinky"]["status"], found["ZLinky"]["version"]) == ("unknown", "0x00000001")
    assert (found["Light"]["status"], found["Light"]["network"]) == ("current", "matter")
    assert (found["Blind"]["status"], found["Blind"]["version"], found["Blind"]["entity_id"]) == ("none", "2.1", None)
    assert [d["status"] for d in firmware_state(hass)["devices"]] == ["unknown", "current", "none"]


async def test_firmware_device_with_two_updates(hass: HomeAssistant) -> None:
    """An ESPHome node with two update entities: shown with the one that has an update, whatever their order."""
    from custom_components.system_hub.silent.firmware import firmware_state  # noqa: PLC0415

    esphome = MockConfigEntry(domain="esphome")
    esphome.add_to_hass(hass)
    node = dr.async_get(hass).async_get_or_create(
        config_entry_id=esphome.entry_id, identifiers={("esphome", "aa")}, name="Proxy"
    )
    entities = er.async_get(hass)
    for object_id, state, latest in (("proxy_fw", "on", "2026.11.2"), ("proxy_other", "off", "1.0")):
        entities.async_get_or_create("update", "esphome", object_id, device_id=node.id, suggested_object_id=object_id)
        hass.states.async_set(
            f"update.{object_id}", state, {"installed_version": "2026.10.3", "latest_version": latest}
        )
    [device] = firmware_state(hass)["devices"]
    assert (device["status"], device["entity_id"], device["latest"]) == ("update", "update.proxy_fw", "2026.11.2")


async def test_firmware_zha_and_zigbee2mqtt(hass: HomeAssistant) -> None:
    """ZHA and Zigbee2MQTT side by side: each device names its integration; Zigbee2MQTT's bridge gives its
    coordinator's firmware (hw_version), not its own version; MQTT devices outside the bridge (Tasmota) are left out."""
    from custom_components.system_hub.silent.firmware import firmware_state  # noqa: PLC0415

    zha, mqtt = MockConfigEntry(domain="zha"), MockConfigEntry(domain="mqtt")
    zha.add_to_hass(hass)
    mqtt.add_to_hass(hass)
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    coordinator = devices.async_get_or_create(
        config_entry_id=zha.entry_id, identifiers={("zha", "00:01")}, name="ZHA coordinator", sw_version="7.4.4"
    )
    plug = devices.async_get_or_create(config_entry_id=zha.entry_id, identifiers={("zha", "00:02")}, name="Plug")
    devices.async_update_device(plug.id, via_device_id=coordinator.id)
    bridge = devices.async_get_or_create(
        config_entry_id=mqtt.entry_id,
        identifiers={("mqtt", "zigbee2mqtt_bridge_0x00124b")},
        name="Zigbee2MQTT Bridge",
        model="Bridge",
        sw_version="2.1.3",
        hw_version="EmberZNet 7.4.4 [GA]",
    )
    sensor = devices.async_get_or_create(
        config_entry_id=mqtt.entry_id, identifiers={("mqtt", "zigbee2mqtt_0x00158d")}, name="Z2M sensor"
    )
    devices.async_update_device(sensor.id, via_device_id=bridge.id)
    devices.async_get_or_create(config_entry_id=mqtt.entry_id, identifiers={("mqtt", "tasmota_1")}, name="Tasmota")
    entities.async_get_or_create("update", "mqtt", "z2m_fw", device_id=sensor.id, suggested_object_id="z2m_fw")
    hass.states.async_set("update.z2m_fw", "on", {"installed_version": "1", "latest_version": "2"})

    state = firmware_state(hass)
    coordinators = {c["name"]: c for c in state["coordinators"]}
    assert coordinators["Zigbee2MQTT Bridge"]["version"] == "EmberZNet 7.4.4 [GA]"
    assert coordinators["Zigbee2MQTT Bridge"]["model"] == "Zigbee2MQTT 2.1.3"
    assert coordinators["Zigbee2MQTT Bridge"]["integration"] == "z2m"
    assert coordinators["ZHA coordinator"]["integration"] == "zha"
    inventory = {d["name"]: d for d in state["devices"]}
    assert set(inventory) == {"Plug", "Z2M sensor"}
    assert (inventory["Z2M sensor"]["integration"], inventory["Z2M sensor"]["status"]) == ("z2m", "update")
    assert (inventory["Plug"]["integration"], inventory["Plug"]["status"]) == ("zha", "none")
    [update] = state["updates"]
    assert (update["integration"], update["network"]) == ("z2m", "zigbee")


async def test_leftovers(hass: HomeAssistant, hass_ws_client, tmp_path: Path) -> None:
    """Missing and duplicate resources, unused www files and card folders, custom integrations; the places and
    blueprints nothing uses are in Inventory."""
    hass.config.config_dir = str(tmp_path)
    www = tmp_path / "www"
    (www / "community" / "used-card").mkdir(parents=True)
    (www / "community" / "used-card" / "used-card.js").write_text("x")
    (www / "community" / "old-card").mkdir()
    (www / "community" / "old-card" / "old-card.js").write_text("xx")
    (www / "button-card.js").write_text("x")
    (www / "floorplan.png").write_bytes(b"0" * 1000)
    (www / "named.png").write_text("x")
    (tmp_path / "configuration.yaml").write_text("homeassistant:\n  customize: !include named.png real.png\n")
    # Named only in .storage (a person's picture), or by another file of www/ (a page loading its script): used
    (tmp_path / ".storage").mkdir(exist_ok=True)
    (tmp_path / ".storage" / "person").write_text('{"picture": "/local/me.jpg"}')
    (www / "me.jpg").write_text("x")
    (www / "plan").mkdir()
    (www / "plan" / "index.html").write_text('<script src="app.js"></script>')
    (www / "plan" / "app.js").write_text("// app.js")
    # A link nothing names: listed, and removing it leaves what it points at
    (www / "real.png").write_text("x")
    (www / "link.png").symlink_to(www / "real.png")
    blueprint = tmp_path / "blueprints" / "automation" / "me"
    blueprint.mkdir(parents=True)
    (blueprint / "motion.yaml").write_text("blueprint: {}\n")
    (tmp_path / "custom_components" / "old_tuya").mkdir(parents=True)
    (tmp_path / "custom_components" / "old_tuya" / "manifest.json").write_text(
        '{"domain": "old_tuya", "name": "Old Tuya", "version": "1.0"}'
    )
    (tmp_path / "custom_components" / "noversion").mkdir()
    (tmp_path / "custom_components" / "noversion" / "manifest.json").write_text(
        '{"domain": "noversion", "name": "No version"}'
    )
    assert await async_setup_component(hass, "lovelace", {})
    resources = leftovers._resources_collection(hass)
    await resources.async_get_info()
    for url in (
        "/hacsfiles/used-card/used-card.js",
        "/local/button-card.js",
        "/local/sub/button-card.js?v=2",
        "/local/gone.js",
    ):
        await resources.async_create_item({"res_type": "module", "url": url})
    lr.async_get(hass).async_create("Unused label")
    ar.async_get(hass).async_create("Workshop")
    fr.async_get(hass).async_create("Attic")
    await _setup(hass, ["orphans"])
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/leftovers", "force": True})
    result = response["result"]
    problems = {r["url"]: r["problem"] for r in result["resource"]}
    assert problems == {"/local/gone.js": "missing", "/local/sub/button-card.js?v=2": "missing"}
    files = {f["id"]: f for f in result["file"]}
    # The resource's own file and a name in the YAML are used; the card folder no resource loads is one item
    assert set(files) == {"community/old-card", "floorplan.png", "plan/index.html", "link.png"}
    assert files["community/old-card"]["folder"] is True
    assert result["size"] == 1002 + len('<script src="app.js"></script>') + 1
    assert "blueprint" not in result
    assert {i["id"]: i["broken"] for i in result["integration"]} == {"noversion": True, "old_tuya": False}
    assert not {"label", "area", "floor"} & set(result)
    state = await _ws(hass, hass_ws_client, {"type": "system_hub/state"})
    assert state["result"]["orphans"]["leftovers"] == 8
    inventory = (await _ws(hass, hass_ws_client, {"type": "system_hub/inventory", "force": True}))["result"]
    by = {(i["kind"], i["name"]): i for i in inventory["items"]}
    assert by[("label", "Unused label")]["verdict"] == "unused"
    assert ("area", "Workshop") in by
    assert ("floor", "Attic") in by
    assert ("blueprint", "motion") in by

    # Removed: the files (under www/ only), a resource, the label; a path out of www/ is refused
    response = await _ws(
        hass,
        hass_ws_client,
        {
            "type": "system_hub/leftovers_remove",
            "kind": "file",
            "ids": ["floorplan.png", "community/old-card", "link.png", "../configuration.yaml"],
        },
    )
    assert sorted(response["result"]["removed"]) == ["community/old-card", "floorplan.png", "link.png"]
    assert not (www / "link.png").is_symlink()
    assert (www / "real.png").exists()
    assert not (www / "floorplan.png").exists()
    assert (tmp_path / "configuration.yaml").exists()
    gone = next(r["id"] for r in result["resource"] if r["url"] == "/local/gone.js")
    response = await _ws(
        hass, hass_ws_client, {"type": "system_hub/leftovers_remove", "kind": "resource", "ids": [gone]}
    )
    assert response["result"]["removed"] == [gone]
    label_id = by[("label", "Unused label")]["id"]
    response = await _ws(
        hass, hass_ws_client, {"type": "system_hub/leftovers_remove", "kind": "label", "ids": [label_id]}
    )
    assert not response["success"]
    response = await _ws(
        hass, hass_ws_client, {"type": "system_hub/inventory_remove", "kind": "label", "item_id": label_id}
    )
    assert response["success"], response
    assert lr.async_get(hass).async_get_label(label_id) is None
    # Ignored: left out
    response = await _ws(hass, hass_ws_client, {"type": "system_hub/leftovers_ignore", "key": "integration|old_tuya"})
    assert response["result"] == {"ignored": ["integration|old_tuya"]}
    result = (await _ws(hass, hass_ws_client, {"type": "system_hub/leftovers"}))["result"]
    assert [i["id"] for i in result["integration"]] == ["noversion"]
    assert result["ignored"] == 1


async def test_resource_identity_and_indirect_use(hass: HomeAssistant, tmp_path: Path) -> None:
    for folder in ("a", "b", "community/demo"):
        target = tmp_path / "www" / folder
        target.mkdir(parents=True)
        (target / "card.js").write_text("test")
    assert await async_setup_component(hass, "lovelace", {})
    resources = leftovers._resources_collection(hass)
    await resources.async_get_info()
    for url in ("/local/a/card.js", "/local/b/card.js", "/hacsfiles/demo/card.js", "/local/community/demo/card.js?v=2"):
        await resources.async_create_item({"res_type": "module", "url": url})
    _, bad = await leftovers._resources(hass, tmp_path)
    assert [(r["url"], r["of"]) for r in bad] == [("/hacsfiles/demo/card.js", "/local/community/demo/card.js?v=2")]
    files, _ = leftovers._scan_files(tmp_path, "/local/community/demo/card.js", set())
    assert not any(f["folder"] for f in files)

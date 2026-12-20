"""Expected updates, state storms and extension health: the checks, their panel commands and settings."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.system_hub.const import DOMAIN
from custom_components.system_hub.database.storms import StormWatcher
from custom_components.system_hub.marketplace.health import (
    ARCHIVED,
    BRANCH,
    NEEDS_HA,
    PRERELEASE,
    REMOVED,
    SECURITY,
    STALE,
    async_extension_health,
    checked_key,
    repository_findings,
)
from custom_components.system_hub.silent.expected import expected_settings, expected_state

from .conftest import make_repo


async def _setup(hass: HomeAssistant, hass_ws_client, modules: list[str], **options):
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, options={"modules": modules, **options})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, await hass_ws_client(hass)


async def _ws(client, **msg):
    await client.send_json_auto_id(msg)
    return await client.receive_json()


# Expected updates


def test_expected_settings_cleans_the_list() -> None:
    items = expected_settings(
        {
            "expected_updates": [
                {"entity_id": "sensor.a", "minutes": 30},
                {"entity_id": "sensor.a", "minutes": 5},
                {"entity_id": "nope", "minutes": 5},
                {"entity_id": "sensor.b", "minutes": 0},
                {"entity_id": "sensor.c", "minutes": "x"},
                "junk",
            ]
        }
    )
    assert items == [
        {"entity_id": "sensor.a", "minutes": 30},
        {"entity_id": "sensor.b", "minutes": 1},
        {"entity_id": "sensor.c", "minutes": 60},
    ]
    assert expected_settings(None) == []


async def test_expected_state(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    hass.states.async_set("sensor.fresh", "20")
    hass.states.async_set("sensor.frozen", "18")
    hass.states.async_set("sensor.down", "unavailable")
    hass.states.async_set("sensor.restored", "1", {"restored": True})
    freezer.tick(timedelta(minutes=45))
    # The same value sent again on time: reported, not late
    hass.states.async_set("sensor.fresh", "20", force_update=True)
    items = expected_settings(
        {
            "expected_updates": [
                {"entity_id": e, "minutes": 30}
                for e in ("sensor.fresh", "sensor.frozen", "sensor.down", "sensor.restored", "sensor.gone")
            ]
        }
    )
    state = expected_state(hass, items)
    status = {r["entity_id"]: r["status"] for r in state["items"]}
    assert status == {
        "sensor.fresh": "ok",
        "sensor.frozen": "late",
        "sensor.down": "unavailable",
        "sensor.restored": "restored",
        "sensor.gone": "missing",
    }
    assert state["items"][0]["entity_id"] == "sensor.frozen"
    assert state["late"] == 1
    # During a maintenance: not late
    assert expected_state(hass, items, maintenance=True)["late"] == 0


async def test_expected_powered_off_device_is_not_late(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    acme = MockConfigEntry(domain="acme")
    acme.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=acme.entry_id, identifiers={("acme", "tv")})
    entity = er.async_get(hass).async_get_or_create("sensor", "acme", "tv", device_id=device.id, config_entry=acme)
    hass.states.async_set(entity.entity_id, "1")
    freezer.tick(timedelta(hours=2))
    items = [{"entity_id": entity.entity_id, "minutes": 10}]
    assert expected_state(hass, items)["late"] == 1
    assert expected_state(hass, items, {device.id: {}})["items"][0]["status"] == "powered_off"


async def test_expected_save_and_state(hass: HomeAssistant, hass_ws_client) -> None:
    hass.states.async_set("sensor.outdoor", "12")
    entry, client = await _setup(hass, hass_ws_client, ["silent"])
    result = await _ws(client, type="system_hub/expected_save", items=[{"entity_id": "sensor.nope", "minutes": 5}])
    assert result["error"]["code"] == "unknown_entity"
    result = await _ws(client, type="system_hub/expected_save", items=[{"entity_id": "sensor.outdoor", "minutes": 15}])
    assert result["result"]["items"][0]["status"] == "ok"
    await hass.async_block_till_done()
    # Saved without a reload
    assert entry.options["expected_updates"] == [{"entity_id": "sensor.outdoor", "minutes": 15}]
    state = (await _ws(client, type="system_hub/state"))["result"]
    assert state["silent"]["expected"]["items"][0]["entity_id"] == "sensor.outdoor"


# State storms


async def test_storms(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    watcher = StormWatcher(hass, 10)
    watcher.async_start()
    # Nothing before the window is full: a burst right after a start is not a storm
    for minute in range(5):
        for i in range(30):
            hass.states.async_set("sensor.chatty", str(minute * 100 + i))
        hass.states.async_set("sensor.calm", str(minute))
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        if minute < 4:
            assert watcher.state()["storms"] == []
    state = watcher.state()
    assert [r["entity_id"] for r in state["storms"]] == ["sensor.chatty"]
    assert state["storms"][0]["per_minute"] == 30
    assert state["minutes"] == 5
    # Calm again: it stays one until its average is under half the rate
    for _ in range(5):
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert watcher.state()["storms"] == []
    watcher.async_stop()


async def test_storms_off(hass: HomeAssistant) -> None:
    watcher = StormWatcher(hass, 0)
    watcher.async_start()
    assert not watcher.enabled
    hass.states.async_set("sensor.chatty", "1")
    assert watcher.averages() == {}


async def test_database_settings_storm_rate(recorder_mock, hass: HomeAssistant, hass_ws_client) -> None:
    _entry, client = await _setup(hass, hass_ws_client, ["database"], database={"max_size": 2, "storm_rate": 0})
    state = (await _ws(client, type="system_hub/state"))["result"]
    assert state["database"]["storm_rate"] == 0
    assert state["database"]["storms"] is None


# Extension health


def _repo(full_name: str, **data):
    repo = make_repo(full_name)
    for key, value in data.items():
        setattr(repo.data, key, value)
    return repo


def test_repository_findings() -> None:
    now = dt_util.utcnow()
    old = (now - timedelta(days=500)).isoformat()
    recent = (now - timedelta(days=5)).isoformat()
    removed = SimpleNamespace(reason="Flagged as malicious", removal_type="critical", link="https://example.com")
    marketplace = SimpleNamespace(
        repositories=SimpleNamespace(
            is_removed=lambda name: name in {"bad/one", "gone/two"},
            removed_repository=lambda name: removed if name == "bad/one" else SimpleNamespace(reason="Gone"),
        )
    )
    cases = {
        "fine/repo": ({"last_updated": recent, "last_commit": "a1b2c3d", "releases": True}, None),
        "old/repo": ({"last_updated": old, "last_commit": "a1b2c3d", "archived": True}, [ARCHIVED, STALE]),
        "bad/one": ({"last_commit": recent}, [SECURITY]),
        "gone/two": ({"last_commit": recent}, [REMOVED]),
        "branch/repo": ({"last_commit": recent, "releases": False}, [BRANCH]),
        "future/repo": ({"last_commit": recent, "homeassistant": "2099.1.0"}, [NEEDS_HA]),
    }
    for name, (data, expected) in cases.items():
        row = repository_findings(marketplace, _repo(name, **data), 365, now)
        assert (row["findings"] if row else None) == expected, name
    # Only pre-releases among the releases the Marketplace holds; one stable release is enough to clear it
    beta = _repo("beta/repo", last_commit=recent)
    beta.releases = SimpleNamespace(objects=[SimpleNamespace(prerelease=True), SimpleNamespace(prerelease=True)])
    assert repository_findings(marketplace, beta, 365, now)["findings"] == [PRERELEASE]
    beta.releases.objects.append(SimpleNamespace(prerelease=False))
    assert repository_findings(marketplace, beta, 365, now) is None
    row = repository_findings(marketplace, _repo("bad/one", last_commit=recent), 365, now)
    assert row["link"] == "https://example.com"
    # 0 days: never stale
    assert repository_findings(marketplace, _repo("old/repo", last_commit=old), 0, now) is None


def test_removed_lookup_needs_is_removed_and_https_links() -> None:
    now = dt_util.utcnow()
    looked_up: list[str] = []

    def lookup(name):
        looked_up.append(name)
        return SimpleNamespace(reason="Gone", link="javascript:alert(1)")

    # Without is_removed, the lookup (which would add the repository to the removed ones) is never called
    bare = SimpleNamespace(repositories=SimpleNamespace(removed_repository=lookup))
    assert repository_findings(bare, _repo("some/repo"), 0, now) is None
    assert looked_up == []
    # Removed: listed, a link that isn't https left out
    marketplace = SimpleNamespace(repositories=SimpleNamespace(is_removed=lambda _n: True, removed_repository=lookup))
    row = repository_findings(marketplace, _repo("some/repo"), 0, now)
    assert row["findings"] == [REMOVED]
    assert "link" not in row


async def test_extension_health_and_check(hass: HomeAssistant, hass_ws_client, fake_marketplace) -> None:
    old = (dt_util.utcnow() - timedelta(days=800)).isoformat()
    fake_marketplace.repositories.list_installed = [_repo("someone/abandoned", last_commit=old, archived=True)]
    result = await async_extension_health(hass, {}, [])
    [item] = result["items"]
    assert item["findings"] == [ARCHIVED, STALE]
    assert item["severe"] is True
    assert result["open"] == 1

    entry, client = await _setup(hass, hass_ws_client, ["marketplace"])
    result = (await _ws(client, type="system_hub/extension_health"))["result"]
    assert [i["name"] for i in result["items"]] == ["someone/abandoned"]
    result = await _ws(client, type="system_hub/extension_check", name="someone/abandoned", findings=[ARCHIVED, STALE])
    assert result["result"]["checked"] == [checked_key("someone/abandoned", [ARCHIVED, STALE])]
    await hass.async_block_till_done()
    result = (await _ws(client, type="system_hub/extension_health"))["result"]
    assert result["items"][0]["checked"] is True
    assert result["open"] == 0
    # New findings: shown again
    fake_marketplace.repositories.list_installed[0].data.releases = False
    result = (await _ws(client, type="system_hub/extension_health"))["result"]
    assert result["items"][0]["checked"] is False
    assert entry.options["checked_extensions"]


async def test_addon_findings_idle_and_deprecated(hass: HomeAssistant) -> None:
    from custom_components.system_hub.marketplace import health  # noqa: PLC0415

    hass.config.components.add("hassio")
    infos = {
        "idle": SimpleNamespace(stage="stable", available=True, state="stopped", boot="manual"),
        "auto": SimpleNamespace(stage="stable", available=True, state="stopped", boot="auto"),
        "old": SimpleNamespace(stage="deprecated", available=True, state="started", boot="auto"),
    }

    async def addon_info(slug):
        return infos[slug]

    async def listed():
        return [SimpleNamespace(slug=slug, name=slug.title(), repository="core") for slug in infos]

    async def store_info():
        return SimpleNamespace(repositories=[])

    client = SimpleNamespace(
        addons=SimpleNamespace(list=listed, addon_info=addon_info), store=SimpleNamespace(info=store_info)
    )
    with patch("homeassistant.components.hassio.get_supervisor_client", return_value=client):
        rows = {r["slug"]: r["findings"] for r in await health._addon_findings(hass)}  # noqa: SLF001
    assert rows == {"idle": [health.IDLE], "old": [health.DEPRECATED]}

"""Database module: the recorder's database, its retention and the devices that wrote the most states."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.database import _server_size, _size, engine, settings


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["database"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_top_writers(recorder_mock, hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    for value in range(5):
        hass.states.async_set("sensor.chatty", str(value))
    hass.states.async_set("sensor.quiet", "1")
    await async_wait_recording_done(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/database"})
    result = (await client.receive_json())["result"]
    assert result["engine"] == "sqlite"
    assert result["keep_days"] == 10
    # Each table with its rows, the biggest first; the space a repack would free
    tables = {t["name"]: t for t in result["tables"]}
    assert tables["states"]["rows"] >= 6
    assert isinstance(result["free"], int)
    assert result["entity_id"] == "sensor.system_hub_database_database_size"
    assert result["top"][0] == {
        "device_id": None,
        "name": "chatty",
        "area": None,
        "count": 5,
        "excluded": 0,
        "entity_ids": ["sensor.chatty"],
        "entities": [{"entity_id": "sensor.chatty", "count": 5, "name": "chatty", "excluded": False}],
    }
    assert result["total_day"] >= 6
    # Kept for an hour: a new state is not counted until asked again with force
    hass.states.async_set("sensor.chatty", "9")
    await async_wait_recording_done(hass)
    await client.send_json({"id": 2, "type": "system_hub/database"})
    assert (await client.receive_json())["result"]["top"][0]["count"] == 5
    await client.send_json({"id": 3, "type": "system_hub/database", "force": True})
    assert (await client.receive_json())["result"]["top"][0]["count"] == 6
    await client.send_json({"id": 4, "type": "system_hub/state"})
    database = (await client.receive_json())["result"]["database"]
    assert {k: database[k] for k in ("max_size", "storm_rate")} == {"max_size": 2.0, "storm_rate": 60}
    assert database["storms"]["storms"] == []


async def test_by_device(recorder_mock, hass: HomeAssistant, hass_ws_client) -> None:
    """The states of a device's entities added up, the device named and placed, its entities the most first."""
    entry = await _setup(hass)
    area = ar.async_get(hass).async_create("Garage")
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("test", "linky")}, name="Linky"
    )
    dr.async_get(hass).async_update_device(device.id, area_id=area.id)
    entities = er.async_get(hass)
    for key in ("power", "current"):
        entities.async_get_or_create("sensor", "test", key, suggested_object_id=key, device_id=device.id)
    for value in range(3):
        hass.states.async_set("sensor.power", str(value))
    hass.states.async_set("sensor.current", "1")
    for value in range(2):
        hass.states.async_set("sensor.alone", str(value))
    await async_wait_recording_done(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/database"})
    top = (await client.receive_json())["result"]["top"]
    linky = top[0]
    assert (linky["device_id"], linky["name"], linky["area"], linky["count"]) == (device.id, "Linky", "Garage", 4)
    assert linky["entity_ids"] == ["sensor.power", "sensor.current"]
    assert [e["count"] for e in linky["entities"]] == [3, 1]
    assert top[1]["device_id"] is None
    assert top[1]["entity_ids"] == ["sensor.alone"]


async def test_not_enabled(hass: HomeAssistant, hass_ws_client) -> None:
    hass.config.components.add("system_log")
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["logs"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/database"})
    assert (await client.receive_json())["error"]["code"] == "not_enabled"


def test_size(tmp_path) -> None:
    db = tmp_path / "home-assistant_v2.db"
    db.write_bytes(b"x" * 100)
    (tmp_path / "home-assistant_v2.db-wal").write_bytes(b"x" * 20)
    assert _size(f"sqlite:///{db}") == 120
    assert _size("sqlite://") is None
    assert _size("postgresql://ha@db/ha") is None
    assert settings(None) == {"max_size": 2.0, "storm_rate": 60}


async def test_settings_step(recorder_mock, hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "database" in result["menu_options"]
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "database"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"max_size": 5})
    assert entry.options["database"] == {"max_size": 5.0, "storm_rate": 60}
    # The settings saved reload the entry: done before the test ends (no timer left behind)
    await hass.async_block_till_done()


async def test_size_sensor(recorder_mock, hass: HomeAssistant) -> None:
    """The size followed by a sensor (bytes, shown in MiB), its engine in the attributes."""
    entry = await _setup(hass)
    monitor = entry.runtime_data.database
    monitor.size = 3 * 1048576
    monitor.engine = "mysql"
    for update in list(monitor._listeners):
        update()
    await hass.async_block_till_done()
    state = hass.states.get("sensor.system_hub_database_database_size")
    assert state is not None
    assert float(state.state) == 3.0
    assert state.attributes["unit_of_measurement"] == "MiB"
    assert state.attributes["engine"] == "mysql"
    await monitor.async_refresh()
    assert monitor.engine == "sqlite"
    # In memory for the tests: no file to measure
    assert monitor.size is None or monitor.size >= 0


def test_engine_and_server_size() -> None:
    """MariaDB / MySQL and PostgreSQL are measured by the server; another engine has no query."""

    class Instance:
        dialect_name = None
        db_url = "mysql+pymysql://ha@db/ha"

    assert engine(Instance()) == "mysql"
    Instance.db_url = "sqlite://"
    assert _server_size(Instance()) is None


async def test_stop_after_start_logs_nothing(recorder_mock, hass: HomeAssistant, caplog) -> None:
    """Set up before the start, then unloaded once started: no unknown job listener to remove."""
    from homeassistant.const import EVENT_HOMEASSISTANT_STARTED  # noqa: PLC0415
    from homeassistant.core import CoreState  # noqa: PLC0415

    hass.set_state(CoreState.starting)
    entry = await _setup(hass)
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert entry.runtime_data.database.engine == "sqlite"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert "Unable to remove unknown job listener" not in caplog.text


def test_compact_wildcards() -> None:
    """Wildcards only where they reach nothing else; the narrowest domain when it covers as much; the rest alone."""
    from custom_components.system_hub.database.advice import compact, prefix_index  # noqa: PLC0415

    chosen = [
        "sensor.nas_cpu",
        "sensor.nas_ram",
        "sensor.nas_disk",
        "switch.nas_stacks_a",
        "switch.nas_stacks_b",
        "switch.nas_stacks_c",
        "binary_sensor.nas_online",
    ]
    everything = [*chosen, "device_tracker.nas_juju", "sensor.ugreen_nas_cpu", "sensor.old_one"]
    lines = compact(chosen, lambda e: e == "sensor.old_one", prefix_index(everything))
    # *.nas_* would reach device_tracker.nas_juju
    assert lines == {
        "entity_globs": ["sensor.nas_*", "switch.nas_*"],
        "entities": ["binary_sensor.nas_online"],
    }
    # What is already left out may be matched again
    boxes = ["sensor.box_1", "sensor.box_2", "sensor.box_3"]
    lines = compact(boxes, lambda e: e == "sensor.box_old", prefix_index([*boxes, "sensor.box_old"]))
    assert lines == {"entity_globs": ["sensor.box_*"], "entities": []}
    # A word too common or too short does not start a wildcard alone
    homes = ["switch.home_a", "switch.home_b", "switch.home_c", "sensor.tv_a", "sensor.tv_b", "sensor.tv_c"]
    assert compact(homes, lambda _e: False, prefix_index(homes))["entity_globs"] == []
    # Too few for a wildcard
    assert compact(["sensor.b_1", "sensor.b_2"], lambda _e: False, prefix_index(["sensor.b_1", "sensor.b_2"])) == {
        "entity_globs": [],
        "entities": ["sensor.b_1", "sensor.b_2"],
    }


async def test_advice(recorder_mock, hass: HomeAssistant, hass_ws_client) -> None:
    """An integration that writes much is advised in wildcards, its statistics and its lights kept apart."""
    await _setup(hass)
    entities = er.async_get(hass)
    for key in ("a", "b", "c", "d"):
        entities.async_get_or_create("sensor", "noisy", key, suggested_object_id=f"box_{key}")
    entities.async_get_or_create("sensor", "noisy", "temp", suggested_object_id="box_temp")
    entities.async_get_or_create("sensor", "other", "x", suggested_object_id="box_other")
    entities.async_get_or_create("update", "noisy", "u", suggested_object_id="box_update")
    for value in range(30):
        for key in ("a", "b", "c", "d"):
            hass.states.async_set(f"sensor.box_{key}", str(value))
        hass.states.async_set("sensor.box_temp", str(value), {"state_class": "measurement"})
    await async_wait_recording_done(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/database_advice"})
    result = (await client.receive_json())["result"]
    groups = {g["key"]: g for g in result["groups"]}
    assert groups["domain:update"]["lines"] == {"domains": ["update"]}
    noisy = groups["noisy"]
    assert (noisy["count"], noisy["count_all"], noisy["entities"], noisy["kept"]) == (120, 150, 4, 1)
    assert noisy["advised"] is True
    # sensor.box_* would reach the kept temperature and the other integration's sensor
    assert noisy["lines"] == {
        "entity_globs": [],
        "entities": ["sensor.box_a", "sensor.box_b", "sensor.box_c", "sensor.box_d"],
    }
    assert "sensor.box_temp" in noisy["lines_all"]["entities"]
    assert "other" not in groups
    # In memory for the tests: no configuration.yaml to read, or an empty one
    assert result["current"] is None or result["current"]["entity_globs"] == []


async def test_orphaned_statistics(recorder_mock, hass: HomeAssistant, hass_ws_client) -> None:
    """Statistics of a gone entity or of one no longer measured are listed; removed after a check, the others kept."""
    from datetime import timedelta  # noqa: PLC0415

    from homeassistant.components.recorder.models import StatisticMetaData  # noqa: PLC0415
    from homeassistant.components.recorder.statistics import async_import_statistics  # noqa: PLC0415
    from homeassistant.util import dt as dt_util  # noqa: PLC0415

    await _setup(hass)
    hass.states.async_set("sensor.kept", "1", {"state_class": "measurement"})
    hass.states.async_set("sensor.no_class", "1")
    start = dt_util.utcnow().replace(minute=0, second=0, microsecond=0) - timedelta(hours=5)
    for statistic_id, hours in (("sensor.gone_meter", 3), ("sensor.no_class", 2), ("sensor.kept", 1)):
        meta = {
            "has_mean": True,
            "mean_type": 1,
            "has_sum": False,
            "name": None,
            "source": "recorder",
            "statistic_id": statistic_id,
            "unit_class": None,
            "unit_of_measurement": "W",
        }
        # Only the fields this Home Assistant knows (mean_type and unit_class came later)
        meta = {k: v for k, v in meta.items() if k in StatisticMetaData.__annotations__}
        rows = [{"start": start + timedelta(hours=h), "mean": 1.0, "min": 1.0, "max": 1.0} for h in range(hours)]
        async_import_statistics(hass, meta, rows)
    await async_wait_recording_done(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/statistics"})
    result = (await client.receive_json())["result"]
    listed = {s["statistic_id"]: s for s in result["statistics"]}
    assert set(listed) == {"sensor.gone_meter", "sensor.no_class"}
    assert listed["sensor.gone_meter"]["reason"] == "gone"
    assert listed["sensor.gone_meter"]["rows"] == 3
    assert listed["sensor.no_class"]["reason"] == "not_measured"
    assert listed["sensor.gone_meter"]["energy"] is False
    # The biggest first
    assert [s["statistic_id"] for s in result["statistics"]] == ["sensor.gone_meter", "sensor.no_class"]
    assert result["rows"] == 5
    assert not listed["sensor.no_class"]["removable"]
    from custom_components.system_hub.database import statistics

    for protected in (None, {"sensor.gone_meter"}):
        with patch.object(statistics, "_energy_ids", return_value=protected):
            assert await statistics.async_clear_statistics(hass, ["sensor.gone_meter"]) == []
    for value in ("unavailable", "unknown"):
        hass.states.async_set("sensor.kept", value)
        assert statistics._reason(hass, er.async_get(hass), "sensor.kept") is None
    await client.send_json(
        {
            "id": 2,
            "type": "system_hub/statistics_clear",
            "statistic_ids": ["sensor.gone_meter", "sensor.kept", "external:import", "sensor.no_class"],
        }
    )
    assert (await client.receive_json())["result"] == {"removed": ["sensor.gone_meter"]}
    await async_wait_recording_done(hass)
    await client.send_json({"id": 3, "type": "system_hub/statistics"})
    left = {s["statistic_id"] for s in (await client.receive_json())["result"]["statistics"]}
    assert left == {"sensor.no_class"}
    # Every statistic, the heaviest first, orphaned ones saying why (Database → Statistics)
    await client.send_json({"id": 4, "type": "system_hub/statistics_all"})
    every = (await client.receive_json())["result"]
    assert [s["statistic_id"] for s in every["statistics"]] == ["sensor.no_class", "sensor.kept"]
    assert (every["count"], every["rows"], every["orphaned"]) == (2, 3, 1)
    assert every["statistics"][1]["reason"] is None

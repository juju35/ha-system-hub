"""Cleanup → Inventory: empty floors and areas, labels on nothing, customizations of entities gone, unused
blueprints, integrations without a device or an entity, areas without sensor — unused only on complete sources."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.orphans import inventory


def _house(hass):
    floors, areas, labels = fr.async_get(hass), ar.async_get(hass), lr.async_get(hass)
    attic = floors.async_create("Attic")
    ground = floors.async_create("Ground")
    lounge = areas.async_create("Lounge", floor_id=ground.floor_id)
    office = areas.async_create("Office", floor_id=ground.floor_id)
    cellar = areas.async_create("Cellar")
    store = areas.async_create("Store")
    test = labels.async_create("Test")
    winter = labels.async_create("Winter")
    kept = labels.async_create("Kept")
    entry = MockConfigEntry(domain="demo", title="Demo")
    entry.add_to_hass(hass)
    empty = MockConfigEntry(domain="spotify", title="Music")
    empty.add_to_hass(hass)
    devices = dr.async_get(hass)
    lamp = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("demo", "lamp")}, name="Lamp")
    devices.async_update_device(lamp.id, area_id=office.id, labels={winter.label_id})
    thermo = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("demo", "t")}, name="Thermo")
    devices.async_update_device(thermo.id, area_id=lounge.id)
    entities = er.async_get(hass)
    ids = {}
    for uid, device_class in (("temp", "temperature"), ("hum", "humidity"), ("pir", "motion")):
        domain = "binary_sensor" if uid == "pir" else "sensor"
        e = entities.async_get_or_create(domain, "demo", uid, device_id=thermo.id, original_device_class=device_class)
        hass.states.async_set(e.entity_id, "1", {"device_class": device_class})
        ids[uid] = e.entity_id
    # A name of its own (not its device's): required for an area of its own since 2026.10
    light = entities.async_get_or_create("light", "demo", "lamp", device_id=lamp.id, original_name="Spot")
    entities.async_update_entity(light.entity_id, area_id=store.id)
    return {
        "attic": attic,
        "ground": ground,
        "office": office,
        "cellar": cellar,
        "store": store,
        "test": test,
        "kept": kept,
        # Its entity id follows the device's name since 2026.10, so it is read, not assumed
        "temp": ids["temp"],
    }


async def _run(hass, yaml=None, dashboards=None, complete=True, blueprints=(), customized=()):
    hass.data.pop(inventory.CACHE_KEY, None)
    with (
        patch.object(inventory, "_read", return_value=(yaml or {}, complete, dashboards or {}, True)),
        patch.object(inventory, "_blueprints", return_value=list(blueprints)),
        patch.object(inventory, "_customized", return_value=list(customized)),
    ):
        return await inventory.async_inventory(hass, force=True)


def _by(result):
    return {(i["kind"], i["name"]): i for i in result["items"]}


async def test_items_and_their_evidence(hass: HomeAssistant):
    house = _house(hass)
    yaml = {"automations.yaml": f"- action: light.turn_on\n  target:\n    label_id: {house['kept'].label_id}\n"}
    dashboards = {"lovelace": f'{{"cards": [{{"area": "{house["cellar"].id}"}}]}}'}
    result = await _run(hass, yaml, dashboards, customized=["sensor.old_temp", house["temp"]])
    by = _by(result)
    assert by[("floor", "Attic")]["verdict"] == "unused"
    assert ("floor", "Ground") not in by
    # An area named in a dashboard is to check, with where
    assert by[("area", "Cellar")]["verdict"] == "review"
    assert by[("area", "Cellar")]["refs"] == [".storage/lovelace"]
    # The light's own area holds it, so Store is not empty
    assert ("area", "Store") not in by
    assert by[("label", "Test")]["verdict"] == "unused"
    assert by[("label", "Kept")]["refs"] == ["automations.yaml"]
    assert ("label", "Winter") not in by
    assert by[("customize", "sensor.old_temp")]["verdict"] == "obsolete"
    assert ("customize", house["temp"]) not in by
    assert by[("integration", "Music")]["verdict"] == "review"
    assert ("integration", "Demo") not in by
    # The office has a device but no sensor; the lounge senses everything
    assert by[("sensors", "Office")]["detail"]["missing"] == ["temperature", "humidity", "motion"]
    assert ("sensors", "Lounge") not in by
    assert result["items"][0]["verdict"] == "unused"
    labels = {u["name"]: u["uses"] for u in result["usages"]["label"]}
    assert labels == {"Test": 0, "Kept": 0, "Winter": 1}
    assert result["usages"]["integration"][0] == {"name": "Music", "uses": 0}


async def test_incomplete_sources_never_say_unused(hass: HomeAssistant):
    _house(hass)
    result = await _run(hass, complete=False)
    assert result["incomplete"] == ["yaml"]
    assert result["totals"]["unused"] == 0
    assert _by(result)[("floor", "Attic")]["verdict"] == "review"


async def test_blueprints(hass: HomeAssistant):
    hass.config.components.add("automation")
    yaml = {"packages/old.yaml": "use_blueprint:\n  path: homeassistant/notify_door.yaml\n"}
    found = [
        ("automation", "homeassistant/motion_light.yaml"),
        ("automation", "homeassistant/notify_door.yaml"),
        ("automation", "mine/used.yaml"),
    ]
    with (
        patch(
            "homeassistant.components.automation.automations_with_blueprint",
            side_effect=lambda hass, path: ["automation.hall"] if path == "mine/used.yaml" else [],
        ),
    ):
        result = await _run(hass, yaml, blueprints=found)
    by = {i["id"]: i for i in result["items"] if i["kind"] == "blueprint"}
    assert by["automation/homeassistant/motion_light.yaml"]["verdict"] == "unused"
    assert by["automation/homeassistant/motion_light.yaml"]["detail"] == {
        "domain": "automation",
        "path": "homeassistant/motion_light.yaml",
    }
    assert by["automation/homeassistant/notify_door.yaml"]["verdict"] == "review"
    assert "automation/mine/used.yaml" not in by
    assert {u["name"]: u["uses"] for u in result["usages"]["blueprint"]}["mine/used.yaml"] == 1


async def test_remove_checks_again(hass: HomeAssistant):
    house = _house(hass)
    with (
        patch.object(inventory, "_read", return_value=({}, True, {}, True)),
        patch.object(inventory, "_blueprints", return_value=[]),
        patch.object(inventory, "_customized", return_value=[]),
    ):
        result = await inventory.async_remove(hass, "floor", house["attic"].floor_id)
        assert fr.async_get(hass).async_get_floor(house["attic"].floor_id) is None
        assert ("floor", "Attic") not in _by(result)
        await inventory.async_remove(hass, "label", house["test"].label_id)
        assert lr.async_get(hass).async_get_label(house["test"].label_id) is None
        # Not unused any more: refused
        with pytest.raises(inventory.InventoryError, match="in_use"):
            await inventory.async_remove(hass, "area", house["office"].id)
        with pytest.raises(inventory.InventoryError, match="not_removable"):
            await inventory.async_remove(hass, "blueprint", "automation/x.yaml")
    with (
        patch.object(inventory, "_read", return_value=({"a.yaml": house["cellar"].id}, True, {}, True)),
        patch.object(inventory, "_blueprints", return_value=[]),
        patch.object(inventory, "_customized", return_value=[]),
        pytest.raises(inventory.InventoryError, match="in_use"),
    ):
        await inventory.async_remove(hass, "area", house["cellar"].id)
    assert ar.async_get(hass).async_get_area(house["cellar"].id) is not None


def test_read_bounds(tmp_path):
    (tmp_path / "configuration.yaml").write_text("homeassistant:\n")
    storage = tmp_path / ".storage"
    storage.mkdir()
    (storage / "lovelace").write_text('{"x": 1}')
    (storage / "core.entity_registry").write_text("{}")
    yaml, yaml_complete, dashboards, complete = inventory._read(tmp_path)
    assert (list(yaml), yaml_complete, list(dashboards), complete) == (["configuration.yaml"], True, ["lovelace"], True)
    bp = tmp_path / "blueprints" / "script" / "me"
    bp.mkdir(parents=True)
    (bp / "a.yaml").write_text("blueprint:\n")
    assert inventory._blueprints(tmp_path) == [("script", "me/a.yaml")]


async def test_automation_targets_are_evidence(hass: HomeAssistant):
    house = _house(hass)
    hass.states.async_set("automation.attic_light", "on")
    with (
        patch("homeassistant.components.automation.floors_in_automation", return_value=[house["attic"].floor_id]),
        patch("homeassistant.components.automation.areas_in_automation", return_value=[]),
        patch("homeassistant.components.automation.labels_in_automation", return_value=[]),
    ):
        result = await _run(hass)
    assert _by(result)[("floor", "Attic")]["refs"] == ["automation.attic_light"]
    assert _by(result)[("floor", "Attic")]["verdict"] == "review"
    with patch("homeassistant.components.automation.floors_in_automation", side_effect=KeyError):
        result = await _run(hass)
    assert result["incomplete"] == ["automation"]
    assert result["totals"]["unused"] == 0


async def test_a_label_the_batteries_module_watches_is_used(hass: HomeAssistant):
    label = lr.async_get(hass).async_create("Watch")
    MockConfigEntry(domain="system_hub", options={"batteries": {"included_labels": [label.label_id]}}).add_to_hass(hass)
    result = await _run(hass)
    assert ("label", "Watch") not in _by(result)
    assert {u["name"]: u["uses"] for u in result["usages"]["label"]}["Watch"] == 1


async def test_a_blueprint_whose_users_cannot_be_read_is_to_check(hass: HomeAssistant):
    hass.config.components.add("automation")
    with patch("homeassistant.components.automation.automations_with_blueprint", side_effect=RuntimeError):
        result = await _run(hass, blueprints=[("automation", "test/example.yaml")])
    assert _by(result)[("blueprint", "example")]["verdict"] == "review"

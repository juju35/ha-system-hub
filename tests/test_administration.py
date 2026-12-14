"""Administration actions on the registries: areas, floors, labels, categories, entities, devices."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import category_registry as cr
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, MockUser

from custom_components.system_hub.administration.registries import new_aliases
from custom_components.system_hub.const import CONF_MODULES, DOMAIN


@pytest.fixture
async def hub(hass: HomeAssistant) -> MockConfigEntry:
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: []}, minor_version=3)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _call(hass: HomeAssistant, action: str, data: dict, response: bool = False):
    return await hass.services.async_call(DOMAIN, action, data, blocking=True, return_response=response)


def test_new_aliases() -> None:
    assert new_aliases(["a", "b"], {"add": ["c", "a"], "remove": ["b"]}) == ["a", "c"]
    assert new_aliases(["a"], {"set": ["x", "x", "y"]}) == ["x", "y"]
    # A marker that is not a text (the entity's own name) is not an alias here
    assert new_aliases([object(), "a"], {}) == ["a"]


async def test_areas_and_floors(hass: HomeAssistant, hub) -> None:
    floor = (await _call(hass, "floor_create", {"name": "Upstairs", "level": 1, "aliases": ["first"]}, True))[
        "floor_id"
    ]
    assert fr.async_get(hass).async_get_floor(floor).level == 1
    area = (
        await _call(
            hass, "area_create", {"name": "Office", "floor_id": floor, "icon": "mdi:desk", "aliases": ["work"]}, True
        )
    )["area_id"]
    areas = ar.async_get(hass)
    assert areas.async_get_area(area).floor_id == floor
    await _call(hass, "area_aliases", {"area_id": area, "add": ["study"], "remove": ["work"]})
    assert areas.async_get_area(area).aliases == {"study"}
    await _call(hass, "area_update", {"area_id": area, "name": "Home office", "icon": ""})
    assert (areas.async_get_area(area).name, areas.async_get_area(area).icon) == ("Home office", None)
    await _call(hass, "area_floor", {"area_id": [area]})
    assert areas.async_get_area(area).floor_id is None
    await _call(hass, "floor_aliases", {"floor_id": floor, "set": ["top"]})
    assert fr.async_get(hass).async_get_floor(floor).aliases == {"top"}
    await _call(hass, "floor_update", {"floor_id": floor, "name": "First floor"})
    await _call(hass, "area_delete", {"area_id": [area]})
    await _call(hass, "floor_delete", {"floor_id": [floor]})
    assert areas.async_get_area(area) is None and fr.async_get(hass).async_get_floor(floor) is None


async def test_unknown_and_refused(hass: HomeAssistant, hub) -> None:
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "area_update", {"area_id": "nowhere", "name": "X"})
    assert err.value.translation_key == "admin_unknown_area"
    await _call(hass, "area_create", {"name": "Kitchen"})
    # Home Assistant refuses a second area of the same name
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "area_create", {"name": "Kitchen"})
    assert err.value.translation_key == "admin_refused"
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "label_add", {"label_id": []})
    assert err.value.translation_key in ("admin_no_target", "admin_unknown_label")


async def test_labels(hass: HomeAssistant, hub) -> None:
    label = (await _call(hass, "label_create", {"name": "Seasonal", "color": "orange"}, True))["label_id"]
    entities = er.async_get(hass)
    entities.async_get_or_create("light", "test", "a", suggested_object_id="garden")
    area = ar.async_get(hass).async_create("Garden").id
    await _call(hass, "label_add", {"label_id": [label], "entity_id": ["light.garden"], "area_id": [area]})
    assert label in entities.async_get("light.garden").labels
    assert label in ar.async_get(hass).async_get_area(area).labels
    await _call(hass, "label_remove", {"label_id": [label], "entity_id": "light.garden"})
    assert label not in entities.async_get("light.garden").labels
    await _call(hass, "label_update", {"label_id": label, "description": "Christmas lights"})
    assert lr.async_get(hass).async_get_label(label).description == "Christmas lights"
    await _call(hass, "label_delete", {"label_id": [label]})
    assert lr.async_get(hass).async_get_label(label) is None


async def test_categories(hass: HomeAssistant, hub) -> None:
    category = (await _call(hass, "category_create", {"scope": "automation", "name": "Lights"}, True))["category_id"]
    entities = er.async_get(hass)
    entities.async_get_or_create("automation", "automation", "1", suggested_object_id="evening")
    await _call(
        hass, "category_set", {"scope": "automation", "entity_id": "automation.evening", "category_id": category}
    )
    assert entities.async_get("automation.evening").categories == {"automation": category}
    await _call(hass, "category_set", {"scope": "automation", "entity_id": "automation.evening"})
    assert entities.async_get("automation.evening").categories == {}
    await _call(hass, "category_update", {"scope": "automation", "category_id": category, "icon": "mdi:lightbulb"})
    assert cr.async_get(hass).async_get_category(scope="automation", category_id=category).icon == "mdi:lightbulb"
    await _call(hass, "category_delete", {"scope": "automation", "category_id": category})
    assert cr.async_get(hass).async_get_category(scope="automation", category_id=category) is None


async def test_entities(hass: HomeAssistant, hub) -> None:
    entities = er.async_get(hass)
    entities.async_get_or_create("binary_sensor", "test", "door", suggested_object_id="door")
    hass.states.async_set("binary_sensor.door", "off", {"friendly_name": "Front door"})
    area = ar.async_get(hass).async_create("Hall").id
    result = await _call(
        hass,
        "entity_update",
        {
            "entity_id": "binary_sensor.door",
            "new_entity_id": "binary_sensor.front_door",
            "device_class": "door",
            "icon": "mdi:door",
            "area_id": area,
            "hidden": True,
        },
        True,
    )
    assert result == {"entity_id": "binary_sensor.front_door"}
    entry = entities.async_get("binary_sensor.front_door")
    assert (entry.device_class, entry.icon, entry.area_id) == ("door", "mdi:door", area)
    assert entry.hidden_by is er.RegistryEntryHider.USER
    await _call(hass, "entity_update", {"entity_id": "binary_sensor.front_door", "hidden": False, "enabled": False})
    entry = entities.async_get("binary_sensor.front_door")
    assert entry.hidden_by is None and entry.disabled_by is er.RegistryEntryDisabler.USER
    await _call(hass, "entity_aliases", {"entity_id": "binary_sensor.front_door", "add": ["entrance"]})
    got = await _call(hass, "entity_get", {"entity_id": "binary_sensor.front_door"}, True)
    assert got["entity"]["aliases"] == ["entrance"] and got["entity"]["area_id"] == area


async def test_expose_search_and_list(hass: HomeAssistant, hub) -> None:
    from homeassistant.components.homeassistant.exposed_entities import async_should_expose

    assert await async_setup_component(hass, "homeassistant", {})
    entities = er.async_get(hass)
    entities.async_get_or_create("light", "test", "k", suggested_object_id="kitchen_ceiling")
    hass.states.async_set("light.kitchen_ceiling", "on", {"friendly_name": "Kitchen ceiling"})
    hass.states.async_set("light.porch", "off", {"friendly_name": "Porch"})
    await _call(hass, "entity_expose", {"entity_id": "light.kitchen_ceiling", "expose": False})
    assert async_should_expose(hass, "conversation", "light.kitchen_ceiling") is False
    await _call(hass, "entity_expose", {"entity_id": "light.kitchen_ceiling", "assistants": ["conversation"]})
    assert async_should_expose(hass, "conversation", "light.kitchen_ceiling") is True
    # The selector writes the assistants without dots; both forms are taken
    schema = hass.services.async_services()["system_hub"]["entity_expose"].schema
    assert schema({"entity_id": "light.x", "assistants": ["cloud_alexa", "cloud.google_assistant"]})["assistants"] == [
        "cloud.alexa",
        "cloud.google_assistant",
    ]
    found = await _call(hass, "entity_search", {"query": "ceiling kitchen"}, True)
    assert [e["entity_id"] for e in found["entities"]] == ["light.kitchen_ceiling"]
    listed = await _call(hass, "registry_list", {"domain": "light"}, True)
    assert [e["entity_id"] for e in listed["entities"]] == ["light.kitchen_ceiling"]


async def test_devices(hass: HomeAssistant, hub) -> None:
    config = MockConfigEntry(domain="test")
    config.add_to_hass(hass)
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(config_entry_id=config.entry_id, identifiers={("test", "1")}, name="Plug")
    other = devices.async_get_or_create(config_entry_id=config.entry_id, identifiers={("test", "2")}, name="Lamp")
    area = ar.async_get(hass).async_create("Lounge").id
    await _call(hass, "device_update", {"device_id": [device.id, other.id], "area_id": area, "enabled": False})
    assert {devices.async_get(d).area_id for d in (device.id, other.id)} == {area}
    assert devices.async_get(device.id).disabled_by is dr.DeviceEntryDisabler.USER
    await _call(hass, "device_update", {"device_id": device.id, "name": "Lounge plug", "enabled": True})
    assert devices.async_get(device.id).name_by_user == "Lounge plug"
    assert devices.async_get(device.id).disabled_by is None
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "device_update", {"device_id": [device.id, other.id], "name": "Both"})
    assert err.value.translation_key == "admin_one_device"


async def test_administrators_only(hass: HomeAssistant, hub, hass_read_only_user: MockUser) -> None:
    from homeassistant.core import Context

    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN, "area_create", {"name": "Attic"}, blocking=True, context=Context(user_id=hass_read_only_user.id)
        )

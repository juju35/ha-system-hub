"""Devices → House: floors, rooms and devices with their status; a device's chain, users and dependants."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import house, house_rooms
from custom_components.system_hub.const import CONF_MODULES, DOMAIN, HOUSE_ROOM_KINDS
from custom_components.system_hub.house_rooms import room_kind


async def test_house(hass: HomeAssistant, hass_ws_client) -> None:
    floors = fr.async_get(hass)
    up = floors.async_create("Upstairs", level=1)
    ground = floors.async_create("Ground floor", level=0)
    areas = ar.async_get(hass)
    hall = areas.async_create("Hall", floor_id=up.floor_id)
    kitchen = areas.async_create("Kitchen", floor_id=ground.floor_id)
    areas.async_create("Garden")
    zig = MockConfigEntry(domain="zha", title="Zigbee")
    zig.add_to_hass(hass)
    # System Hub's settings: the Sentinel leaves the cloud plugs alone, Batteries don't follow the phones
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="System Hub",
        options={
            CONF_MODULES: [],
            "watchdog": {"ignored_integrations": ["tuya"]},
            "batteries": {"ignored_integrations": ["mobile_app"]},
        },
    )
    entry.add_to_hass(hass)
    cloud = MockConfigEntry(domain="tuya", title="Tuya")
    cloud.add_to_hass(hass)
    phones = MockConfigEntry(domain="mobile_app", title="Phone")
    phones.add_to_hass(hass)
    devices = dr.async_get(hass)
    entities = er.async_get(hass)

    made: dict[str, dr.DeviceEntry] = {}

    def device(name, area, via=None, ident=None):
        d = devices.async_get_or_create(config_entry_id=zig.entry_id, identifiers={("zha", ident or name)}, name=name)
        # via_device_id set by update: async_get_or_create's via_device is deprecated, via_device_id is newer
        changes = {"area_id": area.id} if area else {}
        if via:
            changes["via_device_id"] = made[via[1]].id
        made[name] = devices.async_update_device(d.id, **changes) if changes else d
        return made[name]

    coordinator = device("Coordinator", kitchen)
    router = device("Hall plug", hall, via=("zha", "Coordinator"))
    bulb = device("Hall bulb", hall, via=("zha", "Hall plug"))
    leak = device("Leak sensor", kitchen, via=("zha", "Coordinator"))
    loose = device("Phone", None)
    # No area of its own, its entity in the kitchen: drawn there, marked as deduced
    deduced = device("Kettle", None)

    def entity(dev, domain, uid, state, **attrs):
        e = entities.async_get_or_create(
            domain, "zha", uid, device_id=dev.id, original_device_class=attrs.pop("dc", None)
        )
        hass.states.async_set(e.entity_id, state, attrs)
        return e

    entity(router, "switch", "plug", "on")
    light = entity(bulb, "light", "bulb", "unavailable")
    entity(leak, "binary_sensor", "leak", "off", dc="moisture")
    entity(leak, "sensor", "leak_battery", "12", dc="battery")
    entity(loose, "device_tracker", "phone", "home")
    plug = devices.async_get_or_create(config_entry_id=cloud.entry_id, identifiers={("tuya", "p")}, name="Cloud plug")
    plug_switch = entities.async_get_or_create("switch", "tuya", "p", device_id=plug.id, config_entry=cloud)
    hass.states.async_set(plug_switch.entity_id, "unavailable")
    tablet = devices.async_get_or_create(
        config_entry_id=phones.entry_id, identifiers={("mobile_app", "t")}, name="Tablet"
    )
    tablet_battery = entities.async_get_or_create(
        "sensor", "mobile_app", "t_battery", device_id=tablet.id, original_device_class="battery", config_entry=phones
    )
    hass.states.async_set(tablet_battery.entity_id, "5", {"device_class": "battery"})
    kettle = entity(deduced, "switch", "kettle", "off")
    entities.async_update_entity(kettle.entity_id, name="Kettle", area_id=kitchen.id)
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {
                    "id": "night",
                    "alias": "Hall at night",
                    "triggers": [{"trigger": "event", "event_type": "x"}],
                    "actions": [{"action": "light.turn_on", "target": {"entity_id": light.entity_id}}],
                },
                {
                    "id": "leave",
                    "alias": "Leave",
                    "triggers": [{"trigger": "event", "event_type": "y"}],
                    "actions": [{"action": "light.turn_off", "target": {"area_id": hall.id}}],
                },
            ]
        },
    )
    await hass.async_block_till_done()

    result = house.async_house(hass)
    assert [f["name"] for f in result["floors"]] == ["Upstairs", "Ground floor"]
    hall_devices = {d["name"]: d for d in result["floors"][0]["areas"][0]["devices"]}
    assert hall_devices["Hall bulb"]["status"] == "unreachable"
    assert hall_devices["Hall plug"]["status"] == "hub"
    assert hall_devices["Hall plug"]["kind"] == "plug"
    assert hall_devices["Hall bulb"]["via"] == router.id
    assert hall_devices["Hall bulb"]["down_since"]
    assert hall_devices["Hall bulb"]["reported"] is None
    assert hall_devices["Hall plug"]["protocols"] == ["Zigbee"]
    kitchen_devices = {d["name"]: d for d in result["floors"][1]["areas"][0]["devices"]}
    assert kitchen_devices["Leak sensor"]["status"] == "battery"
    assert kitchen_devices["Leak sensor"]["kind"] == "leak"
    assert kitchen_devices["Leak sensor"]["battery"] == 12
    assert kitchen_devices["Kettle"]["area_inferred"] is True
    assert kitchen_devices["Leak sensor"]["area_inferred"] is False
    assert hall_devices["Hall bulb"]["entity"] == light.entity_id
    assert result["floors"][0]["areas"][0]["kind"] == "hall"
    assert result["floors"][1]["areas"][0]["kind"] == "kitchen"
    assert [a["name"] for a in result["loose"]] == ["Garden"]
    assert result["loose"][0]["kind"] == "garden"
    assert sorted(d["name"] for d in result["no_area"]) == ["Cloud plug", "Phone", "Tablet"]
    # Unreachable but its integration ignored: drawn apart, not counted; a battery not followed: not low
    statuses = {d["name"]: d["status"] for d in result["no_area"]}
    assert statuses == {"Cloud plug": "ignored", "Tablet": "ok", "Phone": "ok"}
    assert result["counts"] == {
        "floors": 2,
        "areas": 3,
        "devices": 8,
        "entities": 8,
        "hubs": 2,
        "unreachable": 1,
        "battery": 1,
        "ignored": 1,
        "no_area": 3,
    }

    detail = await house.async_device(hass, router.id)
    assert [c["name"] for c in detail["chain"]] == ["Coordinator"]
    assert [b["name"] for b in detail["below"]] == ["Hall bulb"]
    assert detail["depends"] == 1
    impact = {ref["name"]: ref for ref in detail["impact"]}
    assert impact["Hall at night"]["devices"] == [bulb.id]
    assert impact["Hall at night"]["path"] == "/config/automation/edit/night"
    assert impact["Leave"]["devices"] == []
    assert impact["Leave"]["areas"] == [bulb.id]
    assert detail["dashboards_incomplete"] is False
    root = await house.async_device(hass, coordinator.id)
    assert {item["id"] for item in root["below"]} == {router.id, bulb.id, leak.id}
    assert root["depends"] == 1
    assert root["impact"][0]["devices"] == [bulb.id]
    # An entity assigned to a room independently of its device also contributes area candidates.
    entities.async_update_entity(kettle.entity_id, area_id=hall.id)
    inferred = await house.async_device(hass, deduced.id)
    assert any(ref["name"] == "Leave" for ref in inferred["used_by"])
    entities.async_update_entity(kettle.entity_id, area_id=kitchen.id)
    assert {u["name"]: u["how"] for u in detail["used_by"]} == {"Leave": "area"}
    detail = await house.async_device(hass, bulb.id)
    assert [c["name"] for c in detail["chain"]] == ["Coordinator", "Hall plug"]
    assert {u["name"]: u["how"] for u in detail["used_by"]} == {"Hall at night": "entity", "Leave": "area"}
    assert detail["floor"] == "Upstairs"
    # Its entities with their state, the unavailable ones first: what the dialog shows as the problem
    assert [(e["entity_id"], e["state"]) for e in detail["entity_list"]] == [(light.entity_id, "unavailable")]
    assert detail["disabled_by"] is None
    assert coordinator.id in {c["id"] for c in detail["chain"]}

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/house"})
    msg = await client.receive_json()
    assert msg["success"] and msg["result"]["counts"]["devices"] == 8
    await client.send_json_auto_id({"type": "system_hub/dependencies"})
    msg = await client.receive_json()
    assert msg["success"] and f"device:{coordinator.id}" in msg["result"]["nodes"]
    await client.send_json_auto_id({"type": "system_hub/house_device", "device_id": "nope"})
    msg = await client.receive_json()
    assert not msg["success"] and msg["error"]["code"] == "not_found"


async def test_entity_down_dated_by_cleanup(hass: HomeAssistant) -> None:
    """An entity down is dated by Cleanup's record, restarts included, not by its last_changed (the start)."""
    from datetime import timedelta  # noqa: PLC0415

    from homeassistant.util import dt as dt_util  # noqa: PLC0415

    from custom_components.system_hub.unavailable import UnavailableTracker  # noqa: PLC0415

    hub = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: []})
    hub.add_to_hass(hass)
    zig = MockConfigEntry(domain="zha", title="Zigbee")
    zig.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=zig.entry_id, identifiers={("zha", "x")}, name="Lamp"
    )
    lamp = er.async_get(hass).async_get_or_create("light", "zha", "x", device_id=device.id, config_entry=zig)
    hass.states.async_set(lamp.entity_id, "unavailable")
    tracker = UnavailableTracker(hass)
    days_ago = dt_util.utcnow() - timedelta(days=3)
    tracker._seen[lamp.entity_id] = ("unavailable", days_ago)
    hub.runtime_data = SimpleNamespace(orphans=SimpleNamespace(tracker=tracker))
    detail = await house.async_device(hass, device.id)
    assert detail["entity_list"][0]["since"] == days_ago.isoformat()
    # Cleanup off: its own last_changed
    hub.runtime_data = SimpleNamespace(orphans=None)
    detail = await house.async_device(hass, device.id)
    assert detail["entity_list"][0]["since"] == hass.states.get(lamp.entity_id).last_changed.isoformat()


async def test_house_identifiers_of_any_length(hass: HomeAssistant) -> None:
    """ECHONET Lite identifies its devices with five elements (#361)."""
    entry = MockConfigEntry(domain="echonetlite")
    entry.add_to_hass(hass)
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("echonetlite", "0000fe00000ef00100c0", 1, 48, 1), ("mqtt", "zigbee2mqtt_0x00158d0001", 2)},
        name="Air conditioner",
    )
    [row] = house.async_house(hass)["no_area"]
    assert row["name"] == "Air conditioner"
    assert "Zigbee" in row["protocols"]


async def test_house_signal_provenance(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain="mqtt")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("mqtt", "sensor")})
    sensor = er.async_get(hass).async_get_or_create(
        "sensor", "mqtt", "quality", device_id=device.id, suggested_object_id="garden_lqi"
    )
    hass.states.async_set(sensor.entity_id, "32")
    row = house.async_house(hass)["no_area"][0]
    assert row["protocols"] == ["MQTT"]
    assert row["signal"] == {
        "source": sensor.entity_id,
        "reported": row["reported"],
        "kind": "lqi",
        "value": 32,
        "weak": True,
    }
    for value, attrs in [("nan", {}), ("32", {"restored": True}), ("unknown", {})]:
        hass.states.async_set(sensor.entity_id, value, attrs)
        assert house.async_house(hass)["no_area"][0]["signal"] is None


async def test_restored_children_and_signal_units(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain="zha")
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    hub = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("zha", "root")})
    registry = er.async_get(hass)
    strength = registry.async_get_or_create(
        "sensor", "zha", "strength", device_id=hub.id, original_device_class="signal_strength"
    )
    for idx in ("a", "b"):
        child = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("zha", idx)})
        devices.async_update_device(child.id, via_device_id=hub.id)
        entity = registry.async_get_or_create("sensor", "zha", idx, device_id=child.id)
        hass.states.async_set(entity.entity_id, "unavailable", {"restored": True})
    for value, unit in [("unknown", "dBm"), ("12", "dB"), ("12", None), ("-88", "dBm")]:
        hass.states.async_set(strength.entity_id, value, {"unit_of_measurement": unit})
        result = house.async_house(hass)
        assert result["counts"]["unreachable"] == 0
        for row in result["no_area"]:
            if row["via"]:
                assert row["status"] == "unknown" and row["down_since"] is None
            elif value == "-88":
                assert row["signal"]["weak"] and row["signal"]["value"] == -88
            else:
                assert row["signal"] is None
                assert row["status"] == ("unknown" if value == "unknown" else "hub")


async def test_gateway_dashboard_impact(hass: HomeAssistant) -> None:
    """One dashboard can use multiple entities and multiple descendants."""
    entry = MockConfigEntry(domain="zha")
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    hub = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("zha", "gateway")})
    children = []
    sensors = []
    for key in ("first", "second"):
        child = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("zha", key)})
        devices.async_update_device(child.id, via_device_id=hub.id)
        children.append(child.id)
        for suffix in ("temperature", "humidity"):
            sensor = er.async_get(hass).async_get_or_create("sensor", "zha", f"{key}_{suffix}", device_id=child.id)
            sensors.append(sensor.entity_id)

    async def dashboards(hass, *, errors):
        errors.append("unreadable")
        return [{"type": "dashboard", "id": "test", "name": "Room", "path": "/test", "text": " ".join(sensors)}]

    with patch.object(house, "async_dashboards", dashboards):
        detail = await house.async_device(hass, hub.id)
    assert detail["dashboards_incomplete"]
    assert detail["depends"] == 1
    [ref] = detail["impact"]
    assert ref["devices"] == sorted(children)
    assert ref["areas"] == []
    assert ref["path"] == "/test"


async def test_declared_access_by_integration(hass: HomeAssistant) -> None:
    """Only classify providers with an explicit access mode."""
    for domain in ("local_source", "remote_source", "other", "gone"):
        entry = MockConfigEntry(domain=domain)
        entry.add_to_hass(hass)
        dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={(domain, "shared")})
    modes = {"local_source": "local_push", "remote_source": "cloud_polling", "other": "calculated"}

    def loaded(hass, domain):
        return SimpleNamespace(iot_class=modes[domain])

    with patch.object(house, "async_get_loaded_integration", loaded):
        rows = house.async_house(hass)["no_area"]
    assert {row["integration"]: row["access"] for row in rows} == {
        "local_source": {"local_source": "local"},
        "remote_source": {"remote_source": "cloud"},
        "gone": {},
        "other": {},
    }
    assert not any(row["protocols"] for row in rows)


async def test_connectivity_enrichment_channels_and_yaml(hass: HomeAssistant) -> None:
    """Connectivity sensor off marks unreachable; IP/MAC/temp/switches/channels and YAML entities are exposed."""
    esp = MockConfigEntry(domain="esphome", data={"host": "192.168.10.42"})
    esp.add_to_hass(hass)
    dev_reg = dr.async_get(hass)
    ent_reg = er.async_get(hass)
    node = dev_reg.async_get_or_create(
        config_entry_id=esp.entry_id,
        identifiers={("esphome", "relay_box")},
        connections={(dr.CONNECTION_NETWORK_MAC, "aa-bb-cc-11-22-33")},
        name="Relay Box",
    )
    conn = ent_reg.async_get_or_create(
        "binary_sensor",
        "esphome",
        "relay_conn",
        device_id=node.id,
        original_device_class="connectivity",
    )
    hass.states.async_set(conn.entity_id, "off")
    temp = ent_reg.async_get_or_create(
        "sensor", "esphome", "relay_temp", device_id=node.id, original_device_class="temperature"
    )
    hass.states.async_set(temp.entity_id, "23.5", {"unit_of_measurement": "°C"})
    ch1 = ent_reg.async_get_or_create(
        "switch", "esphome", "relay_ch1", device_id=node.id, suggested_object_id="relay_ch1"
    )
    ch2 = ent_reg.async_get_or_create(
        "switch", "esphome", "relay_ch2", device_id=node.id, suggested_object_id="relay_ch2"
    )
    hass.states.async_set(ch1.entity_id, "on")
    hass.states.async_set(ch2.entity_id, "off")
    # Device-less Modbus entity from YAML
    mb = ent_reg.async_get_or_create("sensor", "modbus", "grid_meter", suggested_object_id="grid_meter")
    hass.states.async_set(mb.entity_id, "1200")

    snap = house.async_house(hass)
    assert snap["counts"]["devices"] == 1
    [row] = snap["no_area"]
    assert row["status"] == "unreachable"
    assert row["ip"] == "192.168.10.42"
    assert row["mac"] == "AA:BB:CC:11:22:33"
    assert row["temp"] == 23.5
    assert len(row["channels"]) == 2
    assert len(snap["yaml_entities"]) == 1
    assert snap["yaml_entities"][0]["integration"] == "modbus"


async def test_merge_weak_and_mac_twins(hass: HomeAssistant) -> None:
    """Router/tracker twin devices sharing a MAC merge cleanly without inflating device count."""
    mqtt_entry = MockConfigEntry(domain="mqtt")
    fritz_entry = MockConfigEntry(domain="fritz")
    mqtt_entry.add_to_hass(hass)
    fritz_entry.add_to_hass(hass)
    dev_reg = dr.async_get(hass)
    ent_reg = er.async_get(hass)
    primary = dev_reg.async_get_or_create(
        config_entry_id=mqtt_entry.entry_id,
        identifiers={("mqtt", "desk_plug")},
        connections={(dr.CONNECTION_NETWORK_MAC, "11:22:33:44:55:66")},
        name="Desk Plug",
    )
    twin = dev_reg.async_get_or_create(
        config_entry_id=fritz_entry.entry_id,
        identifiers={("fritz", "11:22:33:44:55:66")},
        connections={(dr.CONNECTION_NETWORK_MAC, "11:22:33:44:55:66")},
        name="Desk Plug Fritz",
    )
    p_ent = ent_reg.async_get_or_create("switch", "mqtt", "desk_plug", device_id=primary.id)
    inet = ent_reg.async_get_or_create(
        "switch", "fritz", "internet_access_desk_plug", device_id=twin.id, suggested_object_id="desk_internet_access"
    )
    tracker = ent_reg.async_get_or_create("device_tracker", "fritz", "desk_tracker", device_id=twin.id)
    hass.states.async_set(p_ent.entity_id, "on")
    hass.states.async_set(inet.entity_id, "on")
    hass.states.async_set(tracker.entity_id, "home", {"ip": "192.168.1.99", "mac": "11:22:33:44:55:66"})

    snap = house.async_house(hass)
    assert snap["counts"]["devices"] == 1
    [row] = snap["no_area"]
    assert row["id"] == primary.id
    assert row["ip"] == "192.168.1.99"
    assert row["internet_switch"] == inet.entity_id
    assert set(row["domains"]) == {"mqtt", "fritz"}


@pytest.mark.parametrize(
    ("name", "icon", "kind"),
    [
        ("Salon", None, "living"),
        ("Salle de bain", None, "bathroom"),
        ("Chambre", "mdi:teddy-bear", "kids"),
        ("Küche", None, "kitchen"),
        ("Salon et cuisine", None, "open_plan"),
        ("Pièce de vie", None, "open_plan"),
        ("Cozinha / sala de jantar", None, "kitchen"),
        ("Blue room", "mdi:bed-outline", "bedroom"),
        ("Emma's room", None, "bedroom"),
        ("Blue room", None, None),
        ("Salle à manger", None, "dining"),
        ("Chambre d'amis", None, "guest"),
        ("Guest bathroom", None, "bathroom"),
        ("Babyzimmer", None, "baby"),
        ("Spielzimmer", None, "games"),
        ("Buanderie", None, "laundry"),
        ("Práčovňa", None, "laundry"),
        ("Pracovňa", None, "office"),
        ("Hallway", None, "corridor"),
        ("Entrance hall", None, "hall"),
        ("Jardin d'hiver", None, "veranda"),
        ("Jardin", None, "garden"),
        ("Wohnzimmer", None, "living"),
        ("Ogród", None, "garden"),
        ("Чердак", None, "attic"),
        ("Μπαλκόνι", None, "balcony"),
        # What is done in the room before where it is
        ("Salle de bain ado", None, "bathroom"),
        ("Salle de bain combles", None, "bathroom"),
        ("Salle de bain / WC", None, "bathroom"),
        ("Basement bathroom", None, "bathroom"),
        ("Chambre rue", None, "bedroom"),
        ("Chambre cour", None, "bedroom"),
        ("Loft bedroom", None, "bedroom"),
        ("Bureau combles", None, "office"),
        ("Guest office", None, "office"),
        ("Salon de jardin", None, "garden"),
        ("Salle de baby-foot", None, "games"),
        ("Soveværelse", None, "bedroom"),
        ("Cloakroom", "mdi:hanger", "hall"),
        ("Shelter", "mdi:carport", "garage"),
        ("Relax", "mdi:hot-tub", "pool"),
    ],
)
def test_room_kind(name: str, icon: str | None, kind: str | None) -> None:
    """What a room is: its name in any language, else its area's icon."""
    assert room_kind(name, icon) == kind


ESPACE = {"model": "renault-espace", "paint": "aa3322"}


async def test_house_rooms_picked(hass: HomeAssistant, hass_ws_client) -> None:
    """An illustration picked in the settings is the one drawn; the areas deleted since are not kept."""
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: []})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    areas = ar.async_get(hass)
    suite = areas.async_create("Suite")
    kitchen = areas.async_create("Kitchen")
    client = await hass_ws_client(hass)

    async def drawn() -> dict[str, tuple[str, str | None]]:
        await client.send_json_auto_id({"type": "system_hub/house"})
        loose = (await client.receive_json())["result"]["loose"]
        return {a["id"]: (a["kind"], a["told"]) for a in loose}

    assert await drawn() == {suite.id: ("living", None), kitchen.id: ("kitchen", "kitchen")}
    save = {"type": "system_hub/update_settings", "house_rooms": {suite.id: "guest", "gone": "pool"}}
    await client.send_json_auto_id(save)
    assert (await client.receive_json())["result"]["house_rooms"] == {suite.id: "guest"}
    await hass.async_block_till_done()
    assert await drawn() == {suite.id: ("guest", None), kitchen.id: ("kitchen", "kitchen")}
    await client.send_json_auto_id({"type": "system_hub/update_settings", "house_rooms": {suite.id: "castle"}})
    assert not (await client.receive_json())["success"]
    # In the basement, ordered, left out: the areas deleted since go there too
    for key, sent, kept in (
        ("house_basement", {suite.id: True, "gone": False}, {suite.id: True}),
        ("house_basement", {suite.id: "outside"}, {suite.id: "outside"}),
        ("house_order", ["gone", suite.id], [suite.id]),
        ("house_hidden", ["gone", suite.id], [suite.id]),
        ("house_cars", {suite.id: ESPACE, "gone": ESPACE}, {suite.id: ESPACE}),
        ("house_cars", {}, {}),
    ):
        await client.send_json_auto_id({"type": "system_hub/update_settings", key: sent})
        assert (await client.receive_json())["result"][key] == kept
    for car in ({"model": "../x"}, {"model": "renault-espace", "paint": "red"}, {"paint": "aa3322"}, "renault-espace"):
        await client.send_json_auto_id({"type": "system_hub/update_settings", "house_cars": {suite.id: car}})
        assert not (await client.receive_json())["success"]
    await client.send_json_auto_id({"type": "system_hub/update_settings", "house_rooms": {}})
    assert (await client.receive_json())["result"]["house_rooms"] == {}
    await hass.async_block_till_done()


def test_room_names_of_the_panel() -> None:
    """The name the panel gives to an illustration, in each of its languages, is recognised as that illustration."""
    # The same word for two rooms in one language, or for a room of another language
    shared = {("lounge", "living")}
    wrong = []
    for file in (Path(house.__file__).parent / "translations").glob("*.json"):
        texts = json.loads(file.read_text(encoding="utf-8"))["selector"]["panel"]["options"]
        for kind in HOUSE_ROOM_KINDS:
            told = room_kind(texts[f"room_{kind}"], None, file.stem)
            if told != kind and (kind, told) not in shared:
                wrong.append((file.stem, kind, texts[f"room_{kind}"], told))
    assert wrong == []


def test_room_kinds_and_choices() -> None:
    """Every kind a name or an icon gives has an illustration; a broken option is left out."""
    assert {kind for kind, _ in (*house_rooms._ROOMS, *house_rooms._ICONS)} <= set(HOUSE_ROOM_KINDS)
    assert house_rooms.picked_rooms({"a": "pool", "b": "castle"}) == {"a": "pool"}
    assert house_rooms.picked_rooms(["pool"]) == {}
    cars = {
        "a": ESPACE,
        "b": {"model": "renault-espace", "paint": 3000},
        "c": {"model": "A b"},
        "d": {**ESPACE, "x": 1},
    }
    assert house_rooms.picked_cars(cars) == {"a": ESPACE, "b": {"model": "renault-espace", "paint": "003000"}}
    assert house_rooms.picked_cars(["renault-espace"]) == {}

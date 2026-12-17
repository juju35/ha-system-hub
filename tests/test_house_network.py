"""Router observations for House."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as Record

from homeassistant.config_entries import ConfigEntryState

from custom_components.system_hub.house_network import router_links


def test_router_reports() -> None:
    client = "02:00:00:00:00:01"
    parent = "02:00:00:00:00:02"
    devices = [
        Record(id=name, connections={("mac", address)}, disabled_by=None, entry_type=None)
        for name, address in (("desk", client), ("switch", parent))
    ]
    entries = []
    hass = Record(config_entries=Record(async_entries=lambda: entries))

    def load(domain, **data):
        runtime = Record(**data)
        entries.append(Record(domain=domain, state=ConfigEntryState.LOADED, runtime_data=runtime))
        return runtime

    lan = load("freebox", mac=parent, devices={client: {"active": True}, parent: {"active": True}})
    assert router_links(hass, devices) == {"desk": {"source": "Freebox", "protocol": "LAN"}}
    lan.devices[client]["active"] = False
    assert not router_links(hass, devices)
    station = Record(mac=client, ap_mac=parent.replace(":", "-"), is_active=True)
    coordinator = Record(last_update_success=True, data={1: station})
    load("tplink_omada", clients_coordinator=coordinator)
    assert router_links(hass, devices)["desk"] == {
        "source": "Omada",
        "protocol": "Wi-Fi",
        "parent": "switch",
        "port": None,
    }
    assert not router_links(hass, devices[:1])
    coordinator.last_update_success = False
    assert not router_links(hass, devices)
    wired = Record(mac=client, switch_mac=parent, switch_port=3, is_wired=True, last_seen=datetime.now(UTC).timestamp())
    hub = load(
        "unifi",
        available=True,
        config=Record(option_detection_time=timedelta(minutes=3), option_ignore_wired_bug=True, option_ssid_filter=[]),
        api=Record(clients={1: wired, 2: None}),
    )
    assert router_links(hass, devices)["desk"] == {
        "source": "UniFi",
        "protocol": "Ethernet",
        "parent": "switch",
        "port": 3,
    }
    coordinator.last_update_success = True
    assert not router_links(hass, devices)
    station.is_active = False
    wired.is_wired = False
    wired.access_point_mac = parent
    assert router_links(hass, devices)["desk"]["protocol"] == "Wi-Fi"
    assert router_links(hass, devices)["desk"]["port"] is None
    duplicate = Record(**{**vars(devices[0]), "id": "other"})
    assert not router_links(hass, [*devices, duplicate])
    hub.available = False
    assert not router_links(hass, devices)
    hub.available = True
    wired.last_seen = 0
    assert not router_links(hass, devices)

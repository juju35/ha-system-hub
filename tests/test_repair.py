"""4.19.0: guided repairs of broken references (Cleanup)."""

from __future__ import annotations

from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import dump, load_yaml
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.orphans.repair import STORAGE_KEY, Target, rewrite

AUTOMATIONS = [
    {
        "id": "sunset",
        "alias": "Living room at sunset",
        "triggers": [{"trigger": "state", "entity_id": "sun.sun"}],
        "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.salon"}}],
    },
    {
        "id": "kitchen",
        "alias": "Kitchen lights",
        "triggers": [{"trigger": "state", "entity_id": "sun.sun"}],
        "actions": [{"action": "light.turn_off", "target": {"entity_id": ["light.salon", "light.kitchen"]}}],
    },
]


def test_rewrite() -> None:
    config = {
        "alias": "x",
        "actions": [
            {"action": "light.turn_on", "target": {"entity_id": "light.salon"}},
            {"action": "light.turn_off", "target": {"entity_id": ["light.salon", "light.b"]}},
            {"action": "light.toggle", "data": {"entity_id": "light.a, light.salon"}},
            {"action": "notify.x", "data": {"message": "{{ states('light.salon') }}"}},
        ],
    }
    after, paths, removable = rewrite(config, "light.salon", "light.salon_ceiling", "entity")
    assert paths == ["actions[0].target.entity_id", "actions[1].target.entity_id[0]", "actions[2].data.entity_id"]
    assert after["actions"][0]["target"]["entity_id"] == "light.salon_ceiling"
    assert after["actions"][1]["target"]["entity_id"] == ["light.salon_ceiling", "light.b"]
    assert after["actions"][2]["data"]["entity_id"] == "light.a, light.salon_ceiling"
    assert after["actions"][3]["data"]["message"] == "{{ states('light.salon') }}"  # a template is never rewritten
    assert config["actions"][0]["target"]["entity_id"] == "light.salon"  # the original left alone
    assert removable is False  # actions[0] holds only it
    _, _, removable = rewrite(config["actions"][1], "light.salon", None, "entity")
    assert removable is True
    after, paths, _ = rewrite(
        {"actions": [{"action": "light.turn_onn"}, {"x": "light.turn_onn"}]},
        "light.turn_onn",
        "light.turn_on",
        "action",
    )
    assert paths == ["actions[0].action"]
    assert after["actions"][1]["x"] == "light.turn_onn"


async def _setup(hass: HomeAssistant, tmp_path: Path) -> MockConfigEntry:
    hass.config.config_dir = str(tmp_path)
    (tmp_path / "configuration.yaml").write_text("automation: !include automations.yaml\n", encoding="utf-8")
    (tmp_path / "automations.yaml").write_text(dump(AUTOMATIONS), encoding="utf-8")
    assert await async_setup_component(hass, "light", {})
    hass.states.async_set("light.salon_ceiling", "on")
    hass.states.async_set("light.kitchen", "on")
    hass.states.async_set("switch.salon", "on")
    assert await async_setup_component(
        hass, "automation", {"automation": load_yaml(str(tmp_path / "automations.yaml"))}
    )
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["orphans"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_repair_preview_apply_undo(hass: HomeAssistant, hass_ws_client, hass_storage, tmp_path: Path) -> None:
    await _setup(hass, tmp_path)
    client = await hass_ws_client(hass)

    async def ws(msg: dict) -> dict:
        await client.send_json_auto_id(msg)
        return await client.receive_json()

    refs = (await ws({"type": "system_hub/references", "force": True}))["result"]
    sunset = next(i for i in refs["items"] if i["id"] == "automation.living_room_at_sunset")
    assert sunset["fixable"] is True
    base = {"kind": "automation", "item": sunset["id"], "ref_type": "entity", "old": "light.salon"}

    # Another domain, or an entity that doesn't exist: refused
    bad = await ws({"type": "system_hub/repair_preview", **base, "new": "switch.salon"})
    assert bad["error"]["code"] == "bad_replacement"

    preview = (await ws({"type": "system_hub/repair_preview", **base, "new": "light.salon_ceiling"}))["result"]
    assert preview["others"] == 1
    [target] = preview["targets"]
    assert target["paths"] == ["actions[0].target.entity_id"]
    assert ["-", "    entity_id: light.salon"] in target["diff"]
    assert ["+", "    entity_id: light.salon_ceiling"] in target["diff"]
    # Removing: not where the field holds only it
    removing = (await ws({"type": "system_hub/repair_preview", **base, "new": None, "everywhere": True}))["result"]
    assert [t["id"] for t in removing["targets"]] == ["automation.kitchen_lights"]
    assert removing["blocked"] == [
        {"kind": "automation", "id": sunset["id"], "name": "Living room at sunset", "reason": "not_removable"}
    ]

    everywhere = (
        await ws({"type": "system_hub/repair_preview", **base, "new": "light.salon_ceiling", "everywhere": True})
    )["result"]
    targets = [{"kind": t["kind"], "id": t["id"], "hash": t["hash"]} for t in everywhere["targets"]]
    assert len(targets) == 2

    # Changed meanwhile (here: the kitchen one edited by hand): left alone, the other one written
    edited = load_yaml(str(tmp_path / "automations.yaml"))
    edited[1]["description"] = "edited"
    (tmp_path / "automations.yaml").write_text(dump(edited), encoding="utf-8")
    applied = (
        await ws(
            {
                "type": "system_hub/repair_apply",
                "ref_type": "entity",
                "old": "light.salon",
                "new": "light.salon_ceiling",
                "targets": targets,
            }
        )
    )["result"]
    assert [r["id"] for r in applied["done"]] == [sunset["id"]]
    assert [r["id"] for r in applied["changed"]] == ["automation.kitchen_lights"]
    assert applied["failed"] == []
    written = load_yaml(str(tmp_path / "automations.yaml"))
    assert written[0]["actions"][0]["target"]["entity_id"] == "light.salon_ceiling"
    assert written[1]["description"] == "edited"
    assert (
        hass_storage[STORAGE_KEY]["data"]["repairs"][0]["items"][0]["before"]["actions"][0]["target"]["entity_id"]
        == "light.salon"
    )
    # Reloaded and scanned again: the automation repaired no longer has it
    assert applied["left"] == 0
    refs = (await ws({"type": "system_hub/references"}))["result"]
    left = [r["id"] for i in refs["items"] if i["id"] == sunset["id"] for r in i["refs"]]
    assert "light.salon" not in left

    undone = (await ws({"type": "system_hub/repair_undo", "repair": applied["repair"]}))["result"]
    assert [r["id"] for r in undone["done"]] == [sunset["id"]]
    assert load_yaml(str(tmp_path / "automations.yaml"))[0]["actions"][0]["target"]["entity_id"] == "light.salon"
    again = await ws({"type": "system_hub/repair_undo", "repair": applied["repair"]})
    assert again["error"]["code"] == "unknown_repair"


async def test_repair_refused_outside_the_editors_files(hass: HomeAssistant, hass_ws_client, tmp_path: Path) -> None:
    await _setup(hass, tmp_path)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/references", "force": True})
    await client.receive_json()
    # An automation not in automations.yaml (a package): pointed at its editor, never written
    (tmp_path / "automations.yaml").write_text("[]\n", encoding="utf-8")
    msg = {
        "type": "system_hub/repair_preview",
        "kind": "automation",
        "item": "automation.living_room_at_sunset",
        "ref_type": "entity",
        "old": "light.salon",
        "new": "light.salon_ceiling",
    }
    await client.send_json_auto_id(msg)
    result = (await client.receive_json())["result"]
    assert result["targets"] == []
    assert result["blocked"][0]["reason"] == "not_in_file"
    await client.send_json_auto_id({**msg, "kind": "helper", "item": "x"})
    assert (await client.receive_json())["result"]["blocked"][0]["reason"] == "not_supported"
    await client.send_json_auto_id({**msg, "ref_type": "device"})
    assert (await client.receive_json())["success"] is False


async def test_repair_dashboard_in_storage_mode(
    hass: HomeAssistant, hass_ws_client, hass_storage, tmp_path: Path
) -> None:
    dashboard_id = "lovelace"
    hass_storage["lovelace"] = {
        "version": 1,
        "key": "lovelace",
        "data": {"config": {"views": [{"cards": [{"type": "tile", "entity": "light.salon"}]}]}},
    }
    assert await async_setup_component(hass, "lovelace", {})
    await _setup(hass, tmp_path)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "system_hub/references", "force": True})
    refs = (await client.receive_json())["result"]
    board = next(i for i in refs["items"] if i["kind"] == "dashboard")
    assert board["fixable"] is True
    msg = {
        "kind": "dashboard",
        "item": dashboard_id,
        "ref_type": "entity",
        "old": "light.salon",
        "new": "light.salon_ceiling",
    }
    await client.send_json_auto_id({"type": "system_hub/repair_preview", **msg})
    got = await client.receive_json()
    [target] = got["result"]["targets"]
    assert target["paths"] == ["views[0].cards[0].entity"]
    await client.send_json_auto_id(
        {
            "type": "system_hub/repair_apply",
            "ref_type": "entity",
            "old": "light.salon",
            "new": "light.salon_ceiling",
            "targets": [{"kind": "dashboard", "id": dashboard_id, "hash": target["hash"]}],
        }
    )
    applied = (await client.receive_json())["result"]
    assert [r["id"] for r in applied["done"]] == [dashboard_id]
    config = await Target(hass, "dashboard", dashboard_id).read()
    assert config["views"][0]["cards"][0]["entity"] == "light.salon_ceiling"

"""Settings → YAML: the options as one document, secrets hidden, checked before they are applied."""

from __future__ import annotations

import yaml
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import options_yaml
from custom_components.system_hub.const import CONF_MODULES, DOMAIN

TABS = ("status", "system", "logs", "watchdog", "git_sync")
OPTIONS = {
    CONF_MODULES: ["logs", "watchdog"],
    "watchdog": {"grace_minutes": 15, "notify": ["notify.phone"], "pause_entity": None},
    "git_sync": {"repo_path": "", "github_token": "ghp_secret", "author_name": "Me"},
}


def test_dump_hides_the_secrets_and_keeps_the_rest():
    text = options_yaml.dump(OPTIONS)
    assert "ghp_secret" not in text
    doc = yaml.safe_load(text)
    assert doc["git_sync"]["github_token"] == options_yaml.HIDDEN
    assert doc["watchdog"]["grace_minutes"] == 15
    # A hidden value left as it is comes back as saved
    new, errors = options_yaml.check(text, OPTIONS, TABS)
    assert errors == []
    assert new == OPTIONS
    assert options_yaml.changes(OPTIONS, new) == []


def test_changes_path_by_path():
    doc = yaml.safe_load(options_yaml.dump(OPTIONS))
    doc["watchdog"]["grace_minutes"] = 20
    doc["git_sync"]["github_token"] = "ghp_new"
    new, errors = options_yaml.check(yaml.safe_dump(doc), OPTIONS, TABS)
    assert errors == []
    assert new["git_sync"]["github_token"] == "ghp_new"
    assert options_yaml.changes(OPTIONS, new) == [
        {"path": "git_sync.github_token", "old": options_yaml.HIDDEN, "new": options_yaml.HIDDEN},
        {"path": "watchdog.grace_minutes", "old": 15, "new": 20},
    ]


def test_refusals():
    def codes(text):
        new, errors = options_yaml.check(text, OPTIONS, TABS)
        assert new is None
        return [(e["path"], e["code"]) for e in errors]

    assert codes("modules: [logs\n") == [("", "syntax")]
    assert codes("- a\n- b\n") == [("", "not_a_map")]
    assert codes("nonsense: 1\n") == [("nonsense", "unknown_key")]
    assert codes("watchdog:\n  grace_minutes: soon\n") == [("watchdog.grace_minutes", "bad_type")]
    assert codes("modules: [logs, teleport]\n") == [("modules", "unknown_value")]
    assert codes("tabs: [status, nowhere]\n") == [("tabs", "unknown_value")]
    assert codes("hide_header: sometimes\n") == [("hide_header", "unknown_value")]
    assert codes("phone_header: huge\n") == [("phone_header", "unknown_value")]
    assert options_yaml.check("phone_header: tall\n", OPTIONS, TABS)[1] == []
    assert codes("house_style: castle\n") == [("house_style", "unknown_value")]
    assert options_yaml.check("house_style: chalet\n", OPTIONS, TABS)[1] == []
    assert codes("house_rooms:\n  suite: castle\n") == [("house_rooms.suite", "unknown_value")]
    assert codes("house_rooms: [pool]\n") == [("house_rooms", "bad_type")]
    assert codes("house_cars:\n  suite: castle\n") == [("house_cars.suite", "unknown_value")]
    assert codes("house_cars: [renault-espace]\n") == [("house_cars", "bad_type")]
    assert codes("house_basement:\n  suite: deep\n") == [("house_basement.suite", "bad_type")]
    assert codes("house_basement: [suite]\n") == [("house_basement", "bad_type")]
    for key in ("house_order", "house_hidden"):
        assert codes(f"{key}: suite\n") == [(key, "bad_type")]
    # Already saved, its type is told once
    saved = {**OPTIONS, "house_basement": {"suite": True}, "house_order": ["suite"], "house_hidden": ["suite"]}
    for key in ("house_basement", "house_order", "house_hidden"):
        assert len(options_yaml.check(f"{key}: suite\n", saved, TABS)[1]) == 1
    good = "house_basement:\n  suite: true\n  garage: outside\nhouse_order: [suite]\nhouse_hidden: [suite]\n"
    assert options_yaml.check(good, OPTIONS, TABS)[1] == []
    assert options_yaml.check("house_rooms:\n  suite: guest\n", OPTIONS, TABS)[1] == []
    car = "house_cars:\n  garage:\n    model: renault-espace\n    paint: '#aa3322'\n"
    assert options_yaml.check(car, OPTIONS, TABS)[1] == []
    # Left empty, whether some were picked before or not: none
    for options in (OPTIONS, {**OPTIONS, "house_rooms": {"suite": "guest"}}):
        assert options_yaml.check("house_rooms:\n", options, TABS)[1] == []
    # Versioning turned on here needs its repository, set in its own settings first
    assert codes("modules: [logs, git_sync]\ngit_sync:\n  repo_path: ''\n") == [
        ("modules", "git_sync_needs_repository")
    ]
    # A value saved as none takes any kind
    new, errors = options_yaml.check("watchdog:\n  pause_entity: input_boolean.works\n", OPTIONS, TABS)
    assert errors == []
    assert new["watchdog"]["pause_entity"] == "input_boolean.works"


async def test_websocket(hass: HomeAssistant, hass_ws_client):
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: [], "logs": {"threshold": 10}})
    entry.add_to_hass(hass)
    options_yaml.async_register(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/options_yaml"})
    result = (await client.receive_json())["result"]
    text = result["yaml"]
    assert "threshold: 10" in text
    assert result["options"]["logs"] == {"threshold": 10}
    changed = text.replace("threshold: 10", "threshold: 12")
    # Checked first: nothing saved
    await client.send_json({"id": 2, "type": "system_hub/options_yaml_apply", "yaml": changed})
    reply = (await client.receive_json())["result"]
    assert reply == {
        "valid": True,
        "errors": [],
        "changes": [{"path": "logs.threshold", "old": 10, "new": 12}],
        "applied": False,
    }
    assert entry.options["logs"]["threshold"] == 10
    await client.send_json({"id": 3, "type": "system_hub/options_yaml_apply", "yaml": changed, "dry_run": False})
    assert (await client.receive_json())["result"]["applied"] is True
    assert entry.options["logs"]["threshold"] == 12
    await client.send_json({"id": 4, "type": "system_hub/options_yaml_apply", "yaml": "logs: [1]\n", "dry_run": False})
    reply = (await client.receive_json())["result"]
    assert reply["valid"] is False
    assert reply["errors"][0]["code"] == "bad_type"
    assert entry.options["logs"]["threshold"] == 12


async def test_websocket_with_the_file(hass: HomeAssistant, hass_ws_client, config_file_dir):
    from custom_components.system_hub import config_file as cf

    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: [], "logs": {"threshold": 10}})
    entry.add_to_hass(hass)
    file = cf.ConfigFile(hass, TABS)
    hass.data.setdefault(DOMAIN, {})["config_file"] = file
    path = config_file_dir / cf.FILE_NAME
    path.write_text("# mine\nmodules: []\nlogs:\n  threshold: 10  # kept\n", encoding="utf-8")
    await file.async_check(dict(entry.options), force=True)
    options_yaml.async_register(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "system_hub/options_yaml"})
    result = (await client.receive_json())["result"]
    assert result["file"]["name"] == cf.FILE_NAME
    assert result["yaml"].startswith("# mine")
    changed = result["yaml"].replace("threshold: 10", "threshold: 12")
    await client.send_json({"id": 2, "type": "system_hub/options_yaml_apply", "yaml": changed, "dry_run": False})
    reply = (await client.receive_json())["result"]
    assert reply["changes"] == [{"path": "logs.threshold", "old": 10, "new": 12}]
    assert path.read_text(encoding="utf-8") == changed
    assert (config_file_dir / f"{cf.FILE_NAME}.bak").exists()
    assert entry.options["logs"]["threshold"] == 12
    await client.send_json({"id": 3, "type": "system_hub/options_yaml_apply", "yaml": "logs: [1]\n", "dry_run": False})
    reply = (await client.receive_json())["result"]
    assert reply["valid"] is False
    assert path.read_text(encoding="utf-8") == changed


async def test_options_read_from_the_file_dump_as_plain_yaml() -> None:
    """Home Assistant's loader gives str and dict subclasses (with their lines): the YAML tab must still show them."""
    from homeassistant.util.yaml.objects import NodeDictClass, NodeStrClass

    from custom_components.system_hub import options_yaml

    inner = NodeDictClass({NodeStrClass("stale_days"): 60})
    options = {NodeStrClass("automations"): inner, "modules": [NodeStrClass("automations")]}
    text = options_yaml.dump(options)
    assert "automations:\n  stale_days: 60" in text
    assert all(type(k) is str for k in options_yaml.plain(options))

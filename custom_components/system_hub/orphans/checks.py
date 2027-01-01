"""Non-destructive checks on literal configuration values. No templates are rendered."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.template import TemplateEnvironment

from .broken import ACTION, HELPER_SOURCES, Checker, _raw_config, _walk
from .template_checks import inspect_template, template_inputs

BINARY = {"light", "switch", "binary_sensor", "input_boolean", "automation", "fan", "siren", "humidifier"}
TARGETS = {
    "alarm_control_panel",
    "button",
    "counter",
    "humidifier",
    "input_button",
    "input_number",
    "input_select",
    "input_text",
    "lawn_mower",
    "remote",
    "scene",
    "siren",
    "timer",
    "valve",
    "light",
    "cover",
    "switch",
    "fan",
    "climate",
    "lock",
    "vacuum",
    "media_player",
    "input_boolean",
    "number",
    "select",
    "water_heater",
}
UNCERTAIN = {
    "condition",
    "attribute",
    "variable",
    "function",
    "icon",
    "theme",
    "engine",
    "target",
    "state",
    "source",
    "action",
    "view",
    "user",
    "entry",
    "entity",
    "device",
    "area",
    "floor",
    "label",
    "zone",
    "notify",
}
VALID_NAME = re.compile(r"[a-zA-Z0-9_.:-]{1,128}")
# The conditions a dashboard understands (visibility of a card or a section, conditional cards)
CARD_CONDITIONS = {"state", "numeric_state", "screen", "user", "and", "or", "not", "time", "location"}
DEVICE_ID = re.compile(r"[a-f0-9]{32}")


def walk_paths(node: Any, path: str = ""):
    """Every dictionary in a configuration with where it is (`actions[2].target`), walked whole."""
    stack = [(path, node)]
    seen: set[int] = set()
    while stack:
        where, item = stack.pop()
        if id(item) in seen:
            continue
        seen.add(id(item))
        if isinstance(item, dict):
            yield where, item
            stack.extend(
                (f"{where}.{key}" if where else str(key), value)
                for key, value in reversed(item.items())
                if isinstance(value, (dict, list))
            )
        elif isinstance(item, list):
            stack.extend(
                (f"{where}[{i}]", value)
                for i, value in reversed(list(enumerate(item)))
                if isinstance(value, (dict, list))
            )


@lru_cache(maxsize=1)
def _icons() -> frozenset[str]:
    """Use the installed frontend catalogue when available, never a remote service."""
    try:
        from hass_frontend import where

        names = set()
        for file in (Path(where()) / "static" / "mdi").glob("*.json"):
            chunk = json.loads(file.read_text(encoding="utf-8"))
            if isinstance(chunk, dict):
                names.update(chunk)
        return frozenset(names) if {"home", "lightbulb", "account"} <= names else frozenset()
    except (ImportError, ValueError, OSError, TypeError):
        return frozenset()


def literals(value: Any) -> list[str]:
    return [
        v
        for v in (value if isinstance(value, (tuple, list)) else [value])
        if isinstance(v, str) and v and "{{" not in v and "{%" not in v
    ]


def variables(config: Any) -> set[str]:
    names = set()
    for node in _walk(config):
        for key in ("variables", "trigger_variables", "fields"):
            if isinstance(node.get(key), dict):
                names.update(node[key])
        names.update(literals(node.get("response_variable")))
    return names


class Audit:
    """Collect one finding per source, check and literal target."""

    def __init__(self, hass: HomeAssistant, checker: Checker, users: set[str] | None) -> None:
        self.hass = hass
        self.checker = checker
        self.users = users
        self.icons: frozenset[str] = frozenset()
        self.rows: dict[tuple[str, str, str], dict[str, Any]] = {}
        self.source = ""
        self.edit: str | None = None
        # Where in the source the node being checked is (`actions[2].target`), None when unknown
        self.path: str | None = None

    def add(self, code: str, target: str, suggestion: str | None = None, **more: Any) -> None:
        key = (self.source, code, target)
        self.rows[key] = {
            "id": target,
            "source": self.source,
            "code": code,
            "edit": self.edit,
            "path": self.path,
            "confidence": "incomplete" if code == "incomplete" else "review" if code in UNCERTAIN else "confirmed",
            "suggestion": suggestion,
            **more,
        }

    def entity(self, value: Any, code: str = "entity") -> None:
        for name in literals(value):
            if valid_entity_id(name) and self.checker.entity_gone(name):
                self.add(code, name, self.checker.suggestion(name))

    def compare(self, name: str, key: str, value: str) -> None:
        if (
            not valid_entity_id(name)
            or not (state := self.hass.states.get(name))
            or state.state in ("unavailable", "unknown")
            or state.attributes.get("restored")
        ):
            return
        if key == "attribute":
            if value not in state.attributes and VALID_NAME.fullmatch(value):
                self.add(key, f"{name} · {value}")
        elif (
            value not in {"on", "off", "unknown", "unavailable", state.state}
            and name.partition(".")[0] in BINARY
            and VALID_NAME.fullmatch(value)
        ):
            self.add(key, f"{name} · {value}")

    def node(self, node: dict[str, Any], dashboard: bool) -> None:
        for icon in literals(node.get("icon")):
            if (
                icon.startswith("mdi:")
                and len(icon) < 100
                and (
                    not re.fullmatch("mdi:[a-z0-9]+(?:-[a-z0-9]+)*", icon)
                    or (self.icons and icon[4:] not in self.icons)
                )
            ):
                self.add("icon", icon)
        if self.users is not None:
            for uid in literals(node.get("user_id")) + (literals(node.get("user")) if dashboard else []):
                if re.fullmatch("[0-9a-f]{32}", uid) and uid not in self.users:
                    self.add("user", uid)
        for ref in literals(node.get("config_entry_id")):
            if VALID_NAME.fullmatch(ref) and self.hass.config_entries.async_get_entry(ref) is None:
                self.add("entry", ref)
        entities = literals(node.get("entity" if dashboard else "entity_id"))
        for name in entities:
            for attr in literals(node.get("attribute")):
                self.compare(name, "attribute", attr)
            if not node.get("attribute"):
                for key in ("state", "from", "to"):
                    for value in literals(node.get(key)):
                        self.compare(name, "state", value)
        action = node.get("perform_action") or node.get("service") or node.get("action")
        if isinstance(action, str) and ACTION.fullmatch(action):
            if dashboard and self.checker.action_gone(action):
                self.add("action", action, self.checker.action_suggestion(action))
            domain = action.partition(".")[0]
            target = node.get("target")
            data = node.get("data")
            names = [
                *literals(target.get("entity_id") if isinstance(target, dict) else None),
                *literals(data.get("entity_id") if isinstance(data, dict) else None),
                *literals(node.get("entity_id")),
            ]
            if domain in TARGETS:
                for name in names:
                    if valid_entity_id(name) and name.partition(".")[0] not in {domain, "group"}:
                        self.add("target", f"{action} → {name}")

    def device_parts(self, node: dict[str, Any]) -> None:
        """A device trigger, condition or action whose entity belongs to another device (split reference), and an
        event trigger waiting for a device that is gone, or for the old ID of one that was split."""
        kind = node.get("trigger") or node.get("platform") or node.get("condition")
        devices = dr.async_get(self.hass)
        if kind == "device" or (not kind and "domain" in node and "type" in node and "device_id" in node):
            entities = er.async_get(self.hass)
            for device_id in literals(node.get("device_id")):
                if not DEVICE_ID.fullmatch(device_id) or devices.async_get(device_id) is None:
                    continue
                # The old ID of a split device stands for each device it became: Home Assistant finds the right one
                own = {device_id, *(d["id"] for d in self.checker.split_into(device_id))}
                for ref in literals(node.get("entity_id")):
                    entry = entities.async_get(ref)
                    if entry is not None and entry.device_id and entry.device_id not in own:
                        self.add("device_entity", entry.entity_id)
        if kind == "event" and isinstance(data := node.get("event_data"), dict):
            for device_id in literals(data.get("device_id")):
                if not DEVICE_ID.fullmatch(device_id):
                    continue
                if into := self.checker.split_into(device_id):
                    self.add("split_event", device_id, devices=into)
                elif devices.async_get(device_id) is None:
                    self.add("event_device", device_id)
            self.entity(data.get("entity_id"))

    def dashboard(self, config: Any) -> None:
        themes = self.hass.data.get("frontend_themes")
        views = config.get("views") if isinstance(config, dict) else None
        paths = {str(view.get("path") or i) for i, view in enumerate(views or []) if isinstance(view, dict)}
        paths.update(str(i) for i in range(len(views or [])))
        places: dict[str, set[str]] = {"area": set(), "floor": set(), "label": set()}
        devices: set[str] = set()
        for where, node in walk_paths(config):
            self.path = where or None
            self.node(node, True)
            for condition in literals(node.get("condition")):
                if condition not in CARD_CONDITIONS and VALID_NAME.fullmatch(condition):
                    self.add("condition", condition)
            for key, ids in places.items():
                ids.update(
                    v for v in literals(node.get(key + "_id")) if VALID_NAME.fullmatch(v) and v not in {"all", "none"}
                )
            devices.update(v for v in literals(node.get("device_id")) if re.fullmatch("[a-f0-9]{32}", v))
            for theme in literals(node.get("theme")):
                if (
                    isinstance(themes, dict)
                    and theme not in themes
                    and theme not in {"default", "backend-selected", "auto"}
                    and len(theme) < 100
                ):
                    self.add("theme", theme)
            for path in literals(node.get("navigation_path")):
                if not path.startswith("/") or path.startswith("//"):
                    continue
                route = urlsplit(path).path.strip("/").split("/")
                if (
                    paths
                    and len(route) == 2
                    and "/" + route[0] == self.edit
                    and route[1] not in paths
                    and VALID_NAME.fullmatch(route[1])
                ):
                    self.add("view", "/" + "/".join(route))
        self.path = None
        for ref in self.checker.refs(set(), devices, places):
            self.add(ref["type"], ref["id"])

    def integrations(self, yaml: dict[str, Any]) -> None:
        for entry in self.hass.config_entries.async_entries():
            if entry.disabled_by is not None:
                continue
            self.source = f"{entry.domain} · {entry.title}"
            self.edit = f"/config/integrations/integration/{entry.domain}"
            if entry.domain == "proximity":
                for key in ("zone", "ignored_zones", "tracked_entities"):
                    self.entity(entry.options.get(key, entry.data.get(key)), "source")
            if entry.domain == "homekit":
                filters = entry.options.get("filter", entry.data.get("filter"))
                if isinstance(filters, dict):
                    self.entity(filters.get("include_entities"), "source")
        for state in self.hass.states.async_all("person"):
            self.source = state.entity_id
            self.edit = "/config/person"
            self.entity(state.attributes.get("device_trackers"), "source")
        for domain in ("sensor", "binary_sensor", "group", "alert", "notify", "homekit", "person", "proximity"):
            self.edit = None
            for where, node in walk_paths(yaml.get(domain), domain):
                self.path = where
                platform = node.get("platform")
                self.source = f"configuration.yaml · {domain}"
                if isinstance(platform, str) and platform in HELPER_SOURCES:
                    for key in HELPER_SOURCES[platform]:
                        self.entity(node.get(key), "source")
                for key in {
                    "alert": ("entity_id",),
                    "person": ("device_trackers",),
                    "homekit": ("include_entities",),
                    "group": ("entities",),
                    "proximity": ("zone", "ignored_zones", "tracked_entities", "devices"),
                }.get(domain, ()):
                    self.entity(node.get(key), "source")
                if domain in ("alert", "notify"):
                    for service in literals(node.get("notifiers" if domain == "alert" else "service")):
                        name = service if service.startswith("notify.") else f"notify.{service}"
                        if ACTION.fullmatch(name) and self.checker.action_gone(name):
                            self.add("notify", name, self.checker.action_suggestion(name))

    async def async_optional(self) -> None:
        self.path = None
        if "energy" in self.hass.config.components:
            self.source = "Energy"
            self.edit = "/config/energy"
            try:
                from homeassistant.components.energy.data import async_get_manager

                manager = await async_get_manager(self.hass)
                for node in _walk(manager.data):
                    for key, value in node.items():
                        if key.startswith("stat_"):
                            self.entity(value, "source")
                        if key == "config_entry_solar_forecast":
                            for ref in literals(value):
                                if self.hass.config_entries.async_get_entry(ref) is None:
                                    self.add("entry", ref)
            except (ImportError, KeyError, AttributeError, RuntimeError, TimeoutError, HomeAssistantError, OSError):
                self.add("incomplete", "Energy")
        if "assist_pipeline" in self.hass.config.components:
            self.source = "Assist"
            self.edit = "/config/voice-assistants"
            try:
                from homeassistant.components.assist_pipeline.pipeline import async_get_pipelines

                for pipeline in async_get_pipelines(self.hass):
                    self.source = f"Assist · {pipeline.name}"
                    for field in ("conversation_engine", "stt_engine", "tts_engine", "wake_word_entity"):
                        self.entity(getattr(pipeline, field, None), "engine")
            except (ImportError, KeyError, AttributeError, RuntimeError, HomeAssistantError):
                self.add("incomplete", "Assist")


def _parse(
    env: TemplateEnvironment, inputs: list[tuple[str, str | None, Any]]
) -> list[tuple[str, str | None, str, str]]:
    results = []
    for source, edit, config in inputs:
        names = variables(config)
        for text, limited, condition in template_inputs(config):
            try:
                results.extend(
                    (source, edit, code, value)
                    for code, value in inspect_template(env, text, names, limited, condition)
                )
            except (RecursionError, ValueError, TypeError):
                results.append((source, edit, "incomplete", "Jinja"))
    return results


async def async_checks(hass: HomeAssistant, checker: Checker, dashboards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Inspect only the active configuration and local dashboard snapshots."""
    from homeassistant.config import async_hass_config_yaml

    try:
        users = {user.id for user in await hass.auth.async_get_users()}
    except (HomeAssistantError, RuntimeError):
        users = None
    audit = Audit(hass, checker, users)
    audit.icons = await hass.async_add_executor_job(_icons)
    if users is None:
        audit.source = "Home Assistant"
        audit.add("incomplete", "user_id")
    try:
        yaml = await async_hass_config_yaml(hass)
    except (HomeAssistantError, OSError, ValueError):
        audit.source = "configuration.yaml"
        audit.add("incomplete", "YAML")
        yaml = {}
    audit.integrations(yaml)
    await audit.async_optional()
    inputs = []
    for state in hass.states.async_all(("automation", "script")):
        raw = _raw_config(hass, state.domain, state.entity_id)
        if not raw:
            continue
        audit.source = state.entity_id
        uid = state.attributes.get("id") if state.domain == "automation" else state.entity_id.partition(".")[2]
        audit.edit = f"/config/{state.domain}/edit/{uid}" if uid else None
        for where, node in walk_paths(raw):
            audit.path = where or None
            audit.node(node, False)
            audit.device_parts(node)
        audit.path = None
        inputs.append((audit.source, audit.edit, raw))
    audit.path = None
    for dashboard in dashboards:
        audit.source = dashboard["name"]
        audit.edit = dashboard["path"]
        try:
            config = json.loads(dashboard["text"])
            audit.dashboard(config)
            inputs.append((audit.source, audit.edit, config))
        except (ValueError, TypeError, AttributeError):
            audit.add("incomplete", "Lovelace")
    inputs.extend(
        (f"configuration.yaml · {section}", None, yaml[section])
        for section in ("template", "sensor", "binary_sensor")
        if section in yaml
    )
    inputs.extend(
        (f"template · {entry.title}", "/config/integrations/integration/template", entry.options)
        for entry in hass.config_entries.async_entries("template")
        if entry.disabled_by is None
    )
    audit.path = None
    env = TemplateEnvironment(hass)
    for source, edit, code, value in await hass.async_add_executor_job(_parse, env, inputs):
        audit.source = source
        audit.edit = edit
        if code == "entity":
            audit.entity(value)
        elif code in {"attribute", "state"}:
            name, _, arg = value.partition(" · ")
            audit.compare(name, code, arg)
        else:
            audit.add(code, value)
    return list(audit.rows.values())

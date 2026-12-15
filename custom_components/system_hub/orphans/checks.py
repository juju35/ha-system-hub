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
from homeassistant.helpers.template import TemplateEnvironment

from .broken import ACTION, HELPER_SOURCES, Checker, _raw_config, _walk
from .template_checks import inspect_template, template_inputs

BINARY = {"light", "switch", "binary_sensor", "input_boolean", "automation", "fan", "siren", "humidifier"}
TARGETS = {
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

    def add(self, code: str, target: str, suggestion: str | None = None) -> None:
        key = (self.source, code, target)
        self.rows[key] = {
            "id": target,
            "source": self.source,
            "code": code,
            "edit": self.edit,
            "confidence": "incomplete" if code == "incomplete" else "review" if code in UNCERTAIN else "confirmed",
            "suggestion": suggestion,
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
            if domain in TARGETS and isinstance(target, dict):
                for name in literals(target.get("entity_id")):
                    if valid_entity_id(name) and name.partition(".")[0] not in {domain, "group"}:
                        self.add("target", f"{action} → {name}")

    def dashboard(self, config: Any) -> None:
        themes = self.hass.data.get("frontend_themes")
        views = config.get("views") if isinstance(config, dict) else None
        paths = {str(view.get("path") or i) for i, view in enumerate(views or []) if isinstance(view, dict)}
        paths.update(str(i) for i in range(len(views or [])))
        places: dict[str, set[str]] = {"area": set(), "floor": set(), "label": set()}
        devices: set[str] = set()
        for node in _walk(config):
            self.node(node, True)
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
            for node in _walk(yaml.get(domain)):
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
        for node in _walk(raw):
            audit.node(node, False)
        inputs.append((audit.source, audit.edit, raw))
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

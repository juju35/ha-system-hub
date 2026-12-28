"""The YAML tab: all of System Hub's options as one YAML document, checked before they are applied.

system_hub/options_yaml reads them; system_hub/options_yaml_apply checks a document (dry_run) or applies it. Secret
values (passwords, tokens, keys) are never sent: they read HIDDEN, and a HIDDEN value left as it is keeps the value
saved. A key System Hub doesn't know, a value of another type than the one saved, a module or a tab that doesn't
exist is refused, with the path of the line. Applying saves the options and System Hub reloads, as with Settings.
"""

from __future__ import annotations

from typing import Any, Final

import voluptuous as vol
import yaml
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

from .const import (
    BUTTONS,
    CONF_BUTTONS,
    CONF_HIDE_HEADER,
    CONF_HOUSE_BASEMENT,
    CONF_HOUSE_CARS,
    CONF_HOUSE_HIDDEN,
    CONF_HOUSE_ORDER,
    CONF_HOUSE_ROOMS,
    CONF_HOUSE_STYLE,
    CONF_MODULES,
    CONF_PHONE_HEADER,
    CONF_SHORTCUTS,
    CONF_TABS,
    DOMAIN,
    HIDE_HEADER_CHOICES,
    HOUSE_OUTSIDE,
    HOUSE_ROOM_KINDS,
    HOUSE_STYLES,
    MODULE_GIT_SYNC,
    MODULES,
    PHONE_HEADERS,
    SHORTCUTS,
)
from .house_rooms import picked_cars

HIDDEN: Final = "<hidden>"
Errors = list[dict[str, str]]
# The keys whose value is a secret, wherever they are
SECRET_KEYS: Final = frozenset(
    {"password", "token", "access_token", "refresh_token", "github_token", "api_key", "secret", "private_key"}
)
# The keys of the top level, besides the modules' own settings
# The alert channels and the quiet hours (5.1.0) are top-level keys too, even before anything is saved there
TOP_KEYS: Final = frozenset(
    {
        CONF_MODULES,
        CONF_TABS,
        CONF_HIDE_HEADER,
        CONF_PHONE_HEADER,
        CONF_HOUSE_BASEMENT,
        CONF_HOUSE_CARS,
        CONF_HOUSE_HIDDEN,
        CONF_HOUSE_ORDER,
        CONF_HOUSE_ROOMS,
        CONF_HOUSE_STYLE,
        CONF_SHORTCUTS,
        CONF_BUTTONS,
        "notifications",
        "quiet_hours",
    }
)
MAX_SIZE: Final = 200_000


def _entry(hass: HomeAssistant) -> Any | None:
    return next(iter(hass.config_entries.async_entries(DOMAIN)), None)


def plain(value: Any) -> Any:
    """The same data in plain types: Home Assistant's YAML loader gives str, dict and list subclasses (with their line
    numbers), that a YAML dumper refuses ("cannot represent an object") and that must not reach the options."""
    if isinstance(value, dict):
        return {plain(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, str):
        return str(value)
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return float(value)
    return value


def mask(value: Any, key: str | None = None) -> Any:
    """The options with every secret value replaced by HIDDEN."""
    if key in SECRET_KEYS and value not in (None, ""):
        return HIDDEN
    if isinstance(value, dict):
        return {k: mask(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [mask(v) for v in value]
    return value


def unmask(value: Any, saved: Any, key: str | None = None) -> Any:
    """The document with each HIDDEN value left as it is put back as it is saved, and each secret saved that it
    leaves out (system_hub.yaml never holds them) kept."""
    if value == HIDDEN and key in SECRET_KEYS:
        return saved
    if isinstance(value, dict):
        old = saved if isinstance(saved, dict) else {}
        out = {k: unmask(v, old.get(k), k) for k, v in value.items()}
        out.update({k: v for k, v in old.items() if k in SECRET_KEYS and k not in value and v not in (None, "")})
        return out
    return value


def strip_secrets(value: Any, key: str | None = None) -> Any:
    """The options without their secret values: what system_hub.yaml holds."""
    if isinstance(value, dict):
        return {k: strip_secrets(v, k) for k, v in value.items() if not (k in SECRET_KEYS and v not in (None, ""))}
    if isinstance(value, list):
        return [strip_secrets(v) for v in value]
    return value


def dump(options: dict[str, Any]) -> str:
    return yaml.safe_dump(mask(plain(dict(options))), allow_unicode=True, sort_keys=False, default_flow_style=False)


def _kind(value: Any) -> str:
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "text"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "map"
    return "other"


def _types(new: Any, old: Any, path: str, errors: list[dict[str, str]]) -> None:
    """A value of another kind than the one saved is refused (none fits any); maps are checked key by key."""
    a, b = _kind(new), _kind(old)
    if a == "other":
        errors.append({"path": path, "code": "bad_value", "detail": ""})
        return
    if "none" in (a, b) or a == b:
        if a == b == "map":
            for key, value in new.items():
                if not isinstance(key, str):
                    errors.append({"path": f"{path}.{key}", "code": "bad_key", "detail": ""})
                elif key in old:
                    _types(value, old[key], f"{path}.{key}", errors)
        return
    errors.append({"path": path, "code": "bad_type", "detail": b})


def _choices(doc: dict[str, Any], key: str, allowed: tuple[str, ...], errors: list[dict[str, str]]) -> None:
    value = doc.get(key)
    if value is None:
        return
    if not isinstance(value, list):
        errors.append({"path": key, "code": "bad_type", "detail": "list"})
        return
    errors.extend({"path": key, "code": "unknown_value", "detail": str(v)} for v in value if v not in allowed)


def check(text: str, options: dict[str, Any], tabs: tuple[str, ...]) -> tuple[dict[str, Any] | None, Errors]:
    """The options a document gives (secrets put back), or None and what is wrong in it."""
    if len(text) > MAX_SIZE:
        return None, [{"path": "", "code": "too_large", "detail": str(MAX_SIZE)}]
    try:
        doc = yaml.safe_load(text) if text.strip() else {}
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        line = str(mark.line + 1) if mark is not None else ""
        return None, [{"path": "", "code": "syntax", "detail": line}]
    return validate(doc, options, tabs)


def validate(doc: Any, options: dict[str, Any], tabs: tuple[str, ...]) -> tuple[dict[str, Any] | None, Errors]:
    """The options a document read gives (secrets put back), or None and what is wrong in it."""
    doc = plain(doc)
    if isinstance(doc, dict) and list(doc) == [DOMAIN] and isinstance(doc[DOMAIN], dict):
        doc = doc[DOMAIN]  # As in configuration.yaml: under system_hub:
    if not isinstance(doc, dict):
        return None, [{"path": "", "code": "not_a_map", "detail": ""}]
    errors: list[dict[str, str]] = []
    known = TOP_KEYS | set(MODULES) | set(options)
    errors.extend(
        {"path": str(key), "code": "unknown_key", "detail": ""}
        for key in doc
        if not isinstance(key, str) or key not in known
    )
    _types({k: v for k, v in doc.items() if k in known}, dict(options), "", errors)
    _choices(doc, CONF_MODULES, MODULES, errors)
    _choices(doc, CONF_TABS, tabs, errors)
    _choices(doc, CONF_SHORTCUTS, SHORTCUTS, errors)
    _choices(doc, CONF_BUTTONS, BUTTONS, errors)
    if CONF_HIDE_HEADER in doc and doc[CONF_HIDE_HEADER] not in HIDE_HEADER_CHOICES:
        errors.append({"path": CONF_HIDE_HEADER, "code": "unknown_value", "detail": str(doc[CONF_HIDE_HEADER])})
    if CONF_PHONE_HEADER in doc and doc[CONF_PHONE_HEADER] not in PHONE_HEADERS:
        errors.append({"path": CONF_PHONE_HEADER, "code": "unknown_value", "detail": str(doc[CONF_PHONE_HEADER])})
    if CONF_HOUSE_STYLE in doc and doc[CONF_HOUSE_STYLE] not in HOUSE_STYLES:
        errors.append({"path": CONF_HOUSE_STYLE, "code": "unknown_value", "detail": str(doc[CONF_HOUSE_STYLE])})
    if (rooms := doc.get(CONF_HOUSE_ROOMS)) is not None:  # Left empty: none picked
        if isinstance(rooms, dict):
            errors.extend(
                {"path": f"{CONF_HOUSE_ROOMS}.{area}", "code": "unknown_value", "detail": str(kind)}
                for area, kind in rooms.items()
                if kind not in HOUSE_ROOM_KINDS
            )
        elif CONF_HOUSE_ROOMS not in options:  # Else its type is already told
            errors.append({"path": CONF_HOUSE_ROOMS, "code": "bad_type", "detail": "map"})
    if (cars := doc.get(CONF_HOUSE_CARS)) is not None:
        if isinstance(cars, dict):
            errors.extend(
                {"path": f"{CONF_HOUSE_CARS}.{area}", "code": "unknown_value", "detail": str(car)}
                for area, car in cars.items()
                if not picked_cars({area: car})
            )
        elif CONF_HOUSE_CARS not in options:
            errors.append({"path": CONF_HOUSE_CARS, "code": "bad_type", "detail": "map"})
    if (basement := doc.get(CONF_HOUSE_BASEMENT)) is not None:
        if isinstance(basement, dict):
            errors.extend(
                {"path": f"{CONF_HOUSE_BASEMENT}.{area}", "code": "bad_type", "detail": "true, false, outside"}
                for area, under in basement.items()
                if not isinstance(under, bool) and under != HOUSE_OUTSIDE
            )
        elif CONF_HOUSE_BASEMENT not in options:
            errors.append({"path": CONF_HOUSE_BASEMENT, "code": "bad_type", "detail": "map"})
    errors.extend(
        {"path": key, "code": "bad_type", "detail": "list"}
        for key in (CONF_HOUSE_ORDER, CONF_HOUSE_HIDDEN)
        if key not in options and doc.get(key) is not None and not isinstance(doc[key], list)
    )
    new = unmask(doc, dict(options))
    git = new.get(MODULE_GIT_SYNC)
    turned_on = MODULE_GIT_SYNC in (new.get(CONF_MODULES) or []) and MODULE_GIT_SYNC not in (
        options.get(CONF_MODULES) or []
    )
    if turned_on and not (isinstance(git, dict) and git.get("repo_path")):
        errors.append({"path": CONF_MODULES, "code": "git_sync_needs_repository", "detail": ""})
    for error in errors:
        error["path"] = error["path"].lstrip(".")
    return (None, errors) if errors else (new, [])


def _flat(value: Any, path: str = "") -> dict[str, Any]:
    if isinstance(value, dict) and value:
        out: dict[str, Any] = {}
        for key, item in value.items():
            out.update(_flat(item, f"{path}.{key}" if path else str(key)))
        return out
    return {path: value}


def changes(old: dict[str, Any], new: dict[str, Any]) -> list[dict[str, Any]]:
    """What a document changes, path by path (secrets as HIDDEN)."""
    a, b = _flat(old), _flat(new)
    shown_a, shown_b = _flat(mask(old)), _flat(mask(new))
    paths = sorted(p for p in set(a) | set(b) if a.get(p) != b.get(p))
    return [{"path": p, "old": shown_a.get(p), "new": shown_b.get(p)} for p in paths]


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "system_hub/options_yaml"})
@websocket_api.async_response
async def ws_options_yaml(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """All of System Hub's options as YAML, and as data for the tabs' settings cards; their secrets hidden."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", "System Hub is not set up")
        return
    from . import get_config_file  # noqa: PLC0415 - avoids a circular import

    file = get_config_file(hass)
    info = file.info()
    text = dump(entry.options)
    if info is not None:
        try:
            text = await file.async_text()
        except OSError:
            info = None
    connection.send_result(
        msg["id"], {"yaml": text, "options": mask(dict(entry.options)), "hidden": HIDDEN, "file": info}
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "system_hub/options_yaml_apply",
        vol.Required("yaml"): str,
        vol.Optional("dry_run", default=True): bool,
    }
)
@websocket_api.async_response
async def ws_options_yaml_apply(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A document checked: what is wrong in it, or what it changes; applied (the entry reloads) unless dry_run."""
    from .panel import TABS  # noqa: PLC0415 - avoids a circular import

    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", "System Hub is not set up")
        return
    from . import _async_sync_file, get_config_file  # noqa: PLC0415 - avoids a circular import

    file = get_config_file(hass)
    if file.info() is not None:
        # system_hub.yaml in use: the text is that file's (comments, !secret, !include), checked as it would be read
        read = await file.async_check_text(msg["yaml"], dict(entry.options))
        if read.status != "ok":
            errors = [{"path": "", "code": "file", "detail": read.error or read.status}]
            connection.send_result(msg["id"], {"valid": False, "errors": errors, "changes": [], "applied": False})
            return
        diff = changes(dict(entry.options), read.options or {})
        if not msg["dry_run"]:
            await file.async_save_text(msg["yaml"])
            await _async_sync_file(hass, entry, force=True)
        result = {"valid": True, "errors": [], "changes": diff, "applied": bool(diff) and not msg["dry_run"]}
        connection.send_result(msg["id"], result)
        return
    new, errors = check(msg["yaml"], dict(entry.options), TABS)
    if new is None:
        connection.send_result(msg["id"], {"valid": False, "errors": errors, "changes": [], "applied": False})
        return
    diff = changes(dict(entry.options), new)
    applied = False
    if diff and not msg["dry_run"]:
        hass.config_entries.async_update_entry(entry, options=new)
        applied = True
    connection.send_result(msg["id"], {"valid": True, "errors": [], "changes": diff, "applied": applied})


COMMANDS: Final = (ws_options_yaml, ws_options_yaml_apply)


def async_register(hass: HomeAssistant) -> None:
    for command in COMMANDS:
        websocket_api.async_register_command(hass, command)

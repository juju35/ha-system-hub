"""Administration actions on integrations, users, dashboards and the system.

- Integrations: enable or disable entries, rename one or turn its polling off, list them, ignore every discovery
  waiting.
- Users: list them, change one (name, active, administrator), the language of their interface, sign them out of
  every session, list the sessions and end one.
- Dashboards: list, create, change and delete those made in the UI, read and save a dashboard's configuration, add and
  remove resources.
- System: the time zone, the log level of integrations, clearing retained MQTT messages, importing statistics,
  listing and deleting files (only in the folders Home Assistant allows) and local media, preview features, the
  preferred Assist pipeline.
"""

from __future__ import annotations

import asyncio
import os
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import voluptuous as vol
from homeassistant.auth.const import GROUP_ID_ADMIN, GROUP_ID_USER
from homeassistant.config_entries import SOURCE_IGNORE, ConfigEntryDisabler
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from . import Action
from .registries import TEXTS, refused, unknown

DISCOVERY_SOURCES: Final = frozenset(
    {
        "bluetooth",
        "dhcp",
        "discovery",
        "hassio",
        "homekit",
        "mqtt",
        "ssdp",
        "usb",
        "zeroconf",
        "integration_discovery",
    }
)
RESOURCE_TYPES: Final = ("module", "js", "css")
LOG_LEVELS: Final = ("debug", "info", "warning", "error", "critical")
MAX_FILES: Final = 1000


def unsupported(what: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key="admin_unsupported", translation_placeholders={"what": what}
    )


def path_refused(path: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key="admin_path_refused", translation_placeholders={"path": path}
    )


# ----- integrations -----


def _entry(hass: HomeAssistant, entry_id: str) -> Any:
    if (entry := hass.config_entries.async_get_entry(entry_id)) is None:
        raise unknown("entry", entry_id)
    return entry


async def integration_enable(hass: HomeAssistant, call: ServiceCall) -> None:
    entries = [_entry(hass, e) for e in call.data["entry_id"]]
    disabled_by = None if call.data["enabled"] else ConfigEntryDisabler.USER
    for entry in entries:
        if entry.domain == DOMAIN and disabled_by is not None:
            raise refused(ValueError("System Hub can't disable itself"))
    for entry in entries:
        await hass.config_entries.async_set_disabled_by(entry.entry_id, disabled_by)


async def integration_update(hass: HomeAssistant, call: ServiceCall) -> None:
    entry = _entry(hass, call.data["entry_id"])
    changes: dict[str, Any] = {}
    if "title" in call.data:
        changes["title"] = call.data["title"]
    if "polling" in call.data:
        changes["pref_disable_polling"] = not call.data["polling"]
    hass.config_entries.async_update_entry(entry, **changes)
    # Home Assistant reloads an entry for its polling to change, as its own page does
    if "polling" in call.data and entry.state.recoverable:
        await hass.config_entries.async_reload(entry.entry_id)


def _entry_dict(entry: Any) -> dict[str, Any]:
    return {
        "entry_id": entry.entry_id,
        "domain": entry.domain,
        "title": entry.title,
        "state": entry.state.value,
        "source": entry.source,
        "disabled_by": entry.disabled_by,
        "polling": not entry.pref_disable_polling,
    }


async def integration_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    entries = hass.config_entries.async_entries(call.data.get("domain"))
    return {"entries": [_entry_dict(e) for e in entries]}


async def discovery_ignore(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """Ignore every discovery waiting (of some integrations only, when given), as its Ignore button does."""
    wanted = set(call.data.get("domain", []))
    ignored = []
    for flow in hass.config_entries.flow.async_progress():
        context = flow.get("context") or {}
        if context.get("source") not in DISCOVERY_SOURCES or (wanted and flow["handler"] not in wanted):
            continue
        # Without a unique ID there is nothing to ignore it by (Home Assistant offers no Ignore button either)
        if not (unique_id := context.get("unique_id")):
            continue
        placeholders = context.get("title_placeholders") or {}
        title = str(placeholders.get("name") or flow["handler"])
        await hass.config_entries.flow.async_init(
            flow["handler"], context={"source": SOURCE_IGNORE}, data={"unique_id": unique_id, "title": title}
        )
        ignored.append({"domain": flow["handler"], "title": title})
    return {"ignored": ignored}


# ----- users -----


async def _user(hass: HomeAssistant, user_id: str) -> Any:
    user = await hass.auth.async_get_user(user_id)
    if user is None or user.system_generated:
        raise unknown("user", user_id)
    return user


async def user_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    users = await hass.auth.async_get_users()
    return {
        "users": [
            {
                "user_id": u.id,
                "name": u.name,
                "active": u.is_active,
                "administrator": u.is_admin,
                "owner": u.is_owner,
                "local_only": getattr(u, "local_only", False),
                "sessions": sum(1 for t in u.refresh_tokens.values() if t.token_type == "normal"),
            }
            for u in users
            if not u.system_generated
        ]
    }


async def user_update(hass: HomeAssistant, call: ServiceCall) -> None:
    user = await _user(hass, call.data["user_id"])
    changes: dict[str, Any] = {}
    if "name" in call.data:
        changes["name"] = call.data["name"]
    if "active" in call.data:
        if user.is_owner and not call.data["active"]:
            raise refused(ValueError("The owner can't be deactivated"))
        changes["is_active"] = call.data["active"]
    if "administrator" in call.data:
        if user.is_owner and not call.data["administrator"]:
            raise refused(ValueError("The owner stays an administrator"))
        if call.data["administrator"]:
            changes["group_ids"] = [GROUP_ID_ADMIN]
        elif GROUP_ID_ADMIN in {g.id for g in user.groups}:
            # Only an administrator changes group: a read-only user stays read-only
            changes["group_ids"] = [GROUP_ID_USER]
    await hass.auth.async_update_user(user, **changes)


async def user_language(hass: HomeAssistant, call: ServiceCall) -> None:
    """The language of the users' interface, where their profile keeps it (their number formats kept)."""
    from homeassistant.components.frontend.storage import async_user_store

    users = [await _user(hass, u) for u in call.data["user_id"]]
    for user in users:
        store = await async_user_store(hass, user.id)
        data = store[1] if isinstance(store, tuple) else store.data  # a (store, data) pair before 2025.1
        locale = data.get("language")
        locale = {**(locale if isinstance(locale, dict) else {}), "language": call.data["language"]}
        if isinstance(store, tuple):
            data["language"] = locale
            await store[0].async_save(data)
        else:
            await store.async_set_item("language", locale)


async def user_sign_out(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """End every session of users (their long-lived tokens kept unless asked)."""
    users = [await _user(hass, u) for u in call.data["user_id"]]
    kinds = {"normal", "long_lived_access_token"} if call.data.get("tokens_too") else {"normal"}
    ended = 0
    for user in users:
        for token in list(user.refresh_tokens.values()):
            if token.token_type in kinds:
                hass.auth.async_remove_refresh_token(token)
                ended += 1
    return {"ended": ended}


async def session_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    wanted = set(call.data.get("user_id", []))
    sessions = []
    for user in await hass.auth.async_get_users():
        if user.system_generated or (wanted and user.id not in wanted):
            continue
        for token in user.refresh_tokens.values():
            if token.token_type not in ("normal", "long_lived_access_token"):
                continue
            used = token.last_used_at
            sessions.append(
                {
                    "session_id": token.id,
                    "user_id": user.id,
                    "user": user.name,
                    "kind": "token" if token.token_type == "long_lived_access_token" else "session",
                    "client": token.client_name or token.client_id,
                    "created": token.created_at.isoformat() if token.created_at else None,
                    "last_used": used.isoformat() if used else None,
                    "last_ip": token.last_used_ip,
                }
            )
    return {"sessions": sessions}


async def session_end(hass: HomeAssistant, call: ServiceCall) -> None:
    tokens = []
    for session_id in call.data["session_id"]:
        token = hass.auth.async_get_refresh_token(session_id)
        if token is None or token.user.system_generated:
            raise unknown("session", session_id)
        tokens.append(token)
    for token in tokens:
        hass.auth.async_remove_refresh_token(token)


# ----- dashboards -----


def _stored(hass: HomeAssistant, command: str) -> Any:
    """A collection Home Assistant keeps for its UI, reached through the websocket command that lists it."""
    try:
        return hass.data["websocket_api"][command][0].__self__.storage_collection
    except (KeyError, IndexError, AttributeError) as err:
        raise unsupported(command) from err


def _lovelace(hass: HomeAssistant) -> Any:
    """What the dashboards keep: `dashboards` and `resources` (a plain dict before Home Assistant 2025.1)."""
    if (data := hass.data.get("lovelace")) is None:
        raise unsupported("lovelace")
    return SimpleNamespace(**data) if isinstance(data, dict) else data


def _dashboard_item(hass: HomeAssistant, url_path: str) -> dict[str, Any]:
    for item in _stored(hass, "lovelace/dashboards/list").async_items():
        if item.get("url_path") == url_path:
            return item
    raise unknown("dashboard", url_path)


def _dashboard(hass: HomeAssistant, url_path: str | None) -> Any:
    """A dashboard's configuration holder; the default one when no address is given."""
    dashboards = _lovelace(hass).dashboards
    key = url_path or None
    if key not in dashboards:
        raise unknown("dashboard", url_path or "lovelace")
    return dashboards[key]


async def dashboard_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    items = {i["url_path"]: i for i in _stored(hass, "lovelace/dashboards/list").async_items()}
    found = []
    for key, dashboard in _lovelace(hass).dashboards.items():
        item = items.get(key or "", {})
        found.append(
            {
                "url_path": key or "lovelace",
                "mode": getattr(dashboard, "mode", None),
                "title": item.get("title"),
                "icon": item.get("icon"),
                "show_in_sidebar": item.get("show_in_sidebar", True),
                "require_admin": item.get("require_admin", False),
            }
        )
    return {"dashboards": found}


async def dashboard_create(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    item = {
        "url_path": call.data["url_path"],
        "title": call.data["title"],
        "show_in_sidebar": call.data["show_in_sidebar"],
        "require_admin": call.data["require_admin"],
        "mode": "storage",
    }
    if call.data.get("icon"):
        item["icon"] = call.data["icon"]
    try:
        made = await _stored(hass, "lovelace/dashboards/list").async_create_item(item)
    except (HomeAssistantError, vol.Invalid, ValueError) as err:
        raise refused(err) from err
    if (config := call.data.get("config")) is not None:
        await _dashboard(hass, made["url_path"]).async_save(config)
    return {"url_path": made["url_path"], "id": made["id"]}


async def dashboard_update(hass: HomeAssistant, call: ServiceCall) -> None:
    item = _dashboard_item(hass, call.data["url_path"])
    changes = {k: call.data[k] for k in ("title", "show_in_sidebar", "require_admin") if k in call.data}
    if "icon" in call.data:
        changes["icon"] = call.data["icon"] or None
    try:
        await _stored(hass, "lovelace/dashboards/list").async_update_item(item["id"], changes)
    except (HomeAssistantError, vol.Invalid, ValueError) as err:
        raise refused(err) from err


async def dashboard_delete(hass: HomeAssistant, call: ServiceCall) -> None:
    items = [_dashboard_item(hass, url_path) for url_path in call.data["url_path"]]
    for item in items:
        await _stored(hass, "lovelace/dashboards/list").async_delete_item(item["id"])


async def dashboard_get(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    from homeassistant.components.lovelace.const import ConfigNotFound

    try:
        config = await _dashboard(hass, call.data.get("url_path")).async_load(False)
    except ConfigNotFound:
        config = None
    return {"config": config}


async def dashboard_save(hass: HomeAssistant, call: ServiceCall) -> None:
    dashboard = _dashboard(hass, call.data.get("url_path"))
    if getattr(dashboard, "mode", "storage") != "storage":
        raise refused(ValueError("A dashboard in YAML mode is changed in its file"))
    await dashboard.async_save(call.data["config"])


async def resource_add(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    resources = _lovelace(hass).resources
    if not hasattr(resources, "async_create_item"):
        raise refused(ValueError("The resources are in YAML mode"))
    await resources.async_get_info()  # loads the stored resources the first time
    for item in resources.async_items():
        if item.get("url") == call.data["url"]:
            return {"resource_id": item["id"], "created": False}
    made = await resources.async_create_item({"res_type": call.data["type"], "url": call.data["url"]})
    return {"resource_id": made["id"], "created": True}


async def resource_remove(hass: HomeAssistant, call: ServiceCall) -> None:
    resources = _lovelace(hass).resources
    if not hasattr(resources, "async_delete_item"):
        raise refused(ValueError("The resources are in YAML mode"))
    await resources.async_get_info()
    wanted = set(call.data["resource"])
    found = [i for i in resources.async_items() if i.get("id") in wanted or i.get("url") in wanted]
    if missing := wanted - {i["id"] for i in found} - {i["url"] for i in found}:
        raise unknown("resource", min(missing))
    for item in found:
        await resources.async_delete_item(item["id"])


# ----- system -----


async def time_zone_set(hass: HomeAssistant, call: ServiceCall) -> None:
    zone = call.data["time_zone"]
    if dt_util.get_time_zone(zone) is None:
        raise unknown("time_zone", zone)
    await hass.config.async_update(time_zone=zone)


async def log_level(hass: HomeAssistant, call: ServiceCall) -> None:
    """The log level of integrations: built-in and custom ones alike."""
    if not hass.services.has_service("logger", "set_level"):
        raise unsupported("logger")
    level = call.data["level"]
    logs = {}
    for domain in call.data["integration"]:
        logs[f"homeassistant.components.{domain}"] = level
        logs[f"custom_components.{domain}"] = level
    await hass.services.async_call("logger", "set_level", logs, blocking=True)


async def mqtt_clear_retained(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """Clear the retained messages under a topic (wildcards allowed): those the broker sends within the wait."""
    try:
        from homeassistant.components import mqtt
    except ImportError as err:  # pragma: no cover - MQTT is always shipped
        raise unsupported("mqtt") from err
    if not hass.config_entries.async_entries("mqtt"):
        raise unsupported("mqtt")
    found: set[str] = set()

    @callback
    def retained(message: Any) -> None:
        if message.retain and message.payload not in ("", b""):
            found.add(message.topic)

    unsubscribe = await mqtt.async_subscribe(hass, call.data["topic"], retained)
    try:
        await asyncio.sleep(call.data["wait"])
    finally:
        unsubscribe()
    for topic in sorted(found):
        await mqtt.async_publish(hass, topic, "", retain=True)
    return {"cleared": sorted(found)}


def _moment(value: Any, field: str) -> datetime:
    when = value if isinstance(value, datetime) else dt_util.parse_datetime(str(value))
    if when is None:
        raise refused(ValueError(f"{field} is no date: {value}"))
    # A date without a zone is in Home Assistant's own, as a template's now() would give it
    return dt_util.as_utc(when if when.tzinfo else when.replace(tzinfo=dt_util.get_default_time_zone()))


def _statistic(row: dict[str, Any]) -> dict[str, Any]:
    data: dict[str, Any] = {"start": _moment(row["start"], "start").replace(minute=0, second=0, microsecond=0)}
    for key in ("mean", "min", "max", "sum", "state"):
        if row.get(key) is not None:
            try:
                data[key] = float(row[key])
            except (TypeError, ValueError) as err:
                raise refused(ValueError(f"{key} is no number: {row[key]}")) from err
    if row.get("last_reset"):
        data["last_reset"] = _moment(row["last_reset"], "last_reset")
    return data


async def statistics_import(hass: HomeAssistant, call: ServiceCall) -> None:
    """Import hourly statistics: of an entity (statistic id `sensor.x`) or external (`domain:name`)."""
    from homeassistant.components.recorder import statistics as stats

    statistic_id = call.data["statistic_id"]
    external = ":" in statistic_id
    metadata: dict[str, Any] = {
        "statistic_id": statistic_id,
        "source": statistic_id.split(":", 1)[0] if external else "recorder",
        "name": call.data.get("name"),
        "unit_of_measurement": call.data.get("unit_of_measurement"),
        "has_sum": call.data["has_sum"],
    }
    try:
        from homeassistant.components.recorder.models import StatisticMeanType

        metadata["mean_type"] = StatisticMeanType.ARITHMETIC if call.data["has_mean"] else StatisticMeanType.NONE
        metadata["unit_class"] = None
    except ImportError:  # Home Assistant before 2025.4
        metadata["has_mean"] = call.data["has_mean"]
    rows = [_statistic(row) for row in call.data["statistics"]]
    try:
        if external:
            stats.async_add_external_statistics(hass, metadata, rows)
        else:
            stats.async_import_statistics(hass, metadata, rows)
    except HomeAssistantError as err:
        raise refused(err) from err


def _allowed(hass: HomeAssistant, pattern: str) -> tuple[Path, str]:
    """The folder to look in and the pattern of names, the folder allowed by Home Assistant."""
    path = Path(pattern if os.path.isabs(pattern) else hass.config.path(pattern))
    folder, glob = (path.parent, path.name) if any(c in path.name for c in "*?[") else (path, "*")
    folder = folder.resolve()
    if not hass.config.is_allowed_path(str(folder)):
        raise path_refused(str(folder))
    return folder, glob


def _list_files(folder: Path, glob: str, recursive: bool) -> list[dict[str, Any]]:
    found = []
    walker = folder.rglob(glob) if recursive else folder.glob(glob)
    for path in walker:
        if path.is_file():
            stat = path.stat()
            found.append(
                {
                    "path": str(path),
                    "size": stat.st_size,
                    "modified": dt_util.utc_from_timestamp(stat.st_mtime).isoformat(),
                }
            )
            if len(found) >= MAX_FILES:
                break
    return sorted(found, key=lambda f: f["path"])


async def file_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    folder, glob = _allowed(hass, call.data["path"])
    files = await hass.async_add_executor_job(_list_files, folder, glob, call.data["recursive"])
    return {"files": files}


def _delete(paths: list[Path]) -> list[str]:
    deleted = []
    for path in paths:
        if path.is_file():
            path.unlink()
            deleted.append(str(path))
    return deleted


async def file_delete(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    paths = []
    for name in call.data["path"]:
        path = Path(name if os.path.isabs(name) else hass.config.path(name)).resolve()
        if not hass.config.is_allowed_path(str(path)):
            raise path_refused(str(path))
        paths.append(path)
    return {"deleted": await hass.async_add_executor_job(_delete, paths)}


def _media(hass: HomeAssistant, name: str) -> Path:
    """A path in a media folder, written `<folder>/<path>` (`local/doorbell.jpg`); never outside it."""
    key, _, rest = name.strip("/").partition("/")
    if key not in hass.config.media_dirs:
        raise path_refused(name)
    root = Path(hass.config.media_dirs[key]).resolve()
    path = (root / rest).resolve()
    if path != root and root not in path.parents:
        raise path_refused(name)
    return path


async def media_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """The files of a media folder, each `path` written as media_delete takes it (`local/doorbell/1.jpg`)."""
    path = _media(hass, call.data["path"])
    folder, glob = (path.parent, path.name) if any(c in path.name for c in "*?[") else (path, "*")
    key = call.data["path"].strip("/").partition("/")[0]
    root = Path(hass.config.media_dirs[key]).resolve()
    files = await hass.async_add_executor_job(_list_files, folder, glob, call.data["recursive"])
    for item in files:
        item["path"] = f"{key}/{Path(item['path']).relative_to(root).as_posix()}"
    return {"files": files}


async def media_delete(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    paths = [_media(hass, name) for name in call.data["path"]]
    return {"deleted": await hass.async_add_executor_job(_delete, paths)}


async def labs_set(hass: HomeAssistant, call: ServiceCall) -> None:
    try:
        from homeassistant.components.labs.helpers import async_update_preview_feature
    except ImportError as err:
        raise unsupported("labs") from err
    domain, _, feature = call.data["preview_feature"].partition(".")
    try:
        await async_update_preview_feature(hass, domain, feature, call.data["enabled"])
    except (KeyError, ValueError) as err:
        raise unknown("preview_feature", call.data["preview_feature"]) from err


async def assist_preferred(hass: HomeAssistant, call: ServiceCall) -> None:
    # What Assist keeps under its domain (its pipelines), read without importing it
    if (data := hass.data.get("assist_pipeline")) is None or not hasattr(data, "pipeline_store"):
        raise unsupported("assist_pipeline")
    store = data.pipeline_store
    if call.data["pipeline_id"] not in store.data:
        raise unknown("pipeline", call.data["pipeline_id"])
    store.async_set_preferred_item(call.data["pipeline_id"])


ACTIONS: Final[dict[str, Action]] = {
    "integration_enable": Action(
        vol.Schema({vol.Required("entry_id"): TEXTS, vol.Required("enabled"): cv.boolean}), integration_enable
    ),
    "integration_update": Action(
        vol.Schema(
            {vol.Required("entry_id"): cv.string, vol.Optional("title"): cv.string, vol.Optional("polling"): cv.boolean}
        ),
        integration_update,
    ),
    "integration_list": Action(
        vol.Schema({vol.Optional("domain"): cv.string}), integration_list, SupportsResponse.ONLY
    ),
    "discovery_ignore": Action(
        vol.Schema({vol.Optional("domain"): TEXTS}), discovery_ignore, SupportsResponse.OPTIONAL
    ),
    "user_list": Action(vol.Schema({}), user_list, SupportsResponse.ONLY),
    "user_update": Action(
        vol.Schema(
            {
                vol.Required("user_id"): cv.string,
                vol.Optional("name"): cv.string,
                vol.Optional("active"): cv.boolean,
                vol.Optional("administrator"): cv.boolean,
            }
        ),
        user_update,
    ),
    "user_language": Action(
        vol.Schema({vol.Required("user_id"): TEXTS, vol.Required("language"): cv.string}), user_language
    ),
    "user_sign_out": Action(
        vol.Schema({vol.Required("user_id"): TEXTS, vol.Optional("tokens_too", default=False): cv.boolean}),
        user_sign_out,
        SupportsResponse.OPTIONAL,
    ),
    "session_list": Action(vol.Schema({vol.Optional("user_id"): TEXTS}), session_list, SupportsResponse.ONLY),
    "session_end": Action(vol.Schema({vol.Required("session_id"): TEXTS}), session_end),
    "dashboard_list": Action(vol.Schema({}), dashboard_list, SupportsResponse.ONLY),
    "dashboard_create": Action(
        vol.Schema(
            {
                vol.Required("url_path"): cv.string,
                vol.Required("title"): cv.string,
                vol.Optional("icon"): vol.Any(None, cv.string),
                vol.Optional("show_in_sidebar", default=True): cv.boolean,
                vol.Optional("require_admin", default=False): cv.boolean,
                vol.Optional("config"): dict,
            }
        ),
        dashboard_create,
        SupportsResponse.OPTIONAL,
    ),
    "dashboard_update": Action(
        vol.Schema(
            {
                vol.Required("url_path"): cv.string,
                vol.Optional("title"): cv.string,
                vol.Optional("icon"): vol.Any(None, cv.string),
                vol.Optional("show_in_sidebar"): cv.boolean,
                vol.Optional("require_admin"): cv.boolean,
            }
        ),
        dashboard_update,
    ),
    "dashboard_delete": Action(vol.Schema({vol.Required("url_path"): TEXTS}), dashboard_delete),
    "dashboard_get": Action(vol.Schema({vol.Optional("url_path"): cv.string}), dashboard_get, SupportsResponse.ONLY),
    "dashboard_save": Action(
        vol.Schema({vol.Optional("url_path"): cv.string, vol.Required("config"): dict}), dashboard_save
    ),
    "resource_add": Action(
        vol.Schema({vol.Required("url"): cv.string, vol.Optional("type", default="module"): vol.In(RESOURCE_TYPES)}),
        resource_add,
        SupportsResponse.OPTIONAL,
    ),
    "resource_remove": Action(vol.Schema({vol.Required("resource"): TEXTS}), resource_remove),
    "time_zone_set": Action(vol.Schema({vol.Required("time_zone"): cv.string}), time_zone_set),
    "log_level": Action(
        vol.Schema({vol.Required("integration"): TEXTS, vol.Required("level"): vol.In(LOG_LEVELS)}), log_level
    ),
    "mqtt_clear_retained": Action(
        vol.Schema(
            {
                vol.Required("topic"): cv.string,
                vol.Optional("wait", default=2): vol.All(vol.Coerce(float), vol.Range(min=0.2, max=30)),
            }
        ),
        mqtt_clear_retained,
        SupportsResponse.OPTIONAL,
    ),
    "statistics_import": Action(
        vol.Schema(
            {
                vol.Required("statistic_id"): cv.string,
                vol.Optional("name"): vol.Any(None, cv.string),
                vol.Optional("unit_of_measurement"): vol.Any(None, cv.string),
                vol.Optional("has_mean", default=False): cv.boolean,
                vol.Optional("has_sum", default=False): cv.boolean,
                vol.Required("statistics"): vol.All(
                    cv.ensure_list, [vol.Schema({vol.Required("start"): object}, extra=vol.ALLOW_EXTRA)]
                ),
            }
        ),
        statistics_import,
    ),
    "file_list": Action(
        vol.Schema({vol.Required("path"): cv.string, vol.Optional("recursive", default=False): cv.boolean}),
        file_list,
        SupportsResponse.ONLY,
    ),
    "file_delete": Action(vol.Schema({vol.Required("path"): TEXTS}), file_delete, SupportsResponse.OPTIONAL),
    "media_list": Action(
        vol.Schema({vol.Required("path"): cv.string, vol.Optional("recursive", default=False): cv.boolean}),
        media_list,
        SupportsResponse.ONLY,
    ),
    "media_delete": Action(vol.Schema({vol.Required("path"): TEXTS}), media_delete, SupportsResponse.OPTIONAL),
    "labs_set": Action(
        vol.Schema({vol.Required("preview_feature"): cv.string, vol.Required("enabled"): cv.boolean}), labs_set
    ),
    "assist_preferred": Action(vol.Schema({vol.Required("pipeline_id"): cv.string}), assist_preferred),
}

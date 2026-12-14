"""Administration actions to raise and handle Repairs issues, read what happened, and run Z-Wave and update chores.

- Repairs: raise an issue of your own (it shows in Settings → Repairs), remove it, ignore or show again any issue, list
  them.
- Reading: the runs of an automation or a script (their traces), the logbook, the persistent notifications, the system
  log.
- Z-Wave: rebuild the routes of the network or of some devices, interview devices again.
- Updates: the release notes of an update.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Final

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from . import Action
from .registries import TEXTS, refused, unknown
from .system import unsupported

USER_ISSUE: Final = "user_"  # the issues raised by these actions, apart from System Hub's own
SEVERITIES: Final = ("warning", "error", "critical")
LOG_LEVELS: Final = ("WARNING", "ERROR", "CRITICAL")
LOG_KEYS: Final = tuple(level.lower() for level in LOG_LEVELS)
MAX_EVENTS: Final = 2000


# ----- Repairs -----


def _issue_id(issue_id: str) -> str:
    return issue_id if issue_id.startswith(USER_ISSUE) else f"{USER_ISSUE}{issue_id}"


async def repair_create(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    issue_id = _issue_id(call.data.get("issue_id") or dt_util.utcnow().strftime("%Y%m%d%H%M%S%f"))
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=False,
        is_persistent=call.data["persistent"],
        severity=ir.IssueSeverity(call.data["severity"]),
        learn_more_url=call.data.get("learn_more_url"),
        translation_key="user_issue",
        translation_placeholders={"title": call.data["title"], "description": call.data.get("description", "")},
    )
    return {"issue_id": issue_id}


async def repair_remove(hass: HomeAssistant, call: ServiceCall) -> None:
    registry = ir.async_get(hass)
    ids = [_issue_id(i) for i in call.data["issue_id"]]
    for issue_id in ids:
        if registry.async_get_issue(DOMAIN, issue_id) is None:
            raise unknown("issue", issue_id)
    for issue_id in ids:
        ir.async_delete_issue(hass, DOMAIN, issue_id)


def _issues(hass: HomeAssistant, domain: str | None) -> list[ir.IssueEntry]:
    return [
        issue
        for issue in ir.async_get(hass).issues.values()
        if issue.active and (domain is None or issue.domain == domain)
    ]


async def repair_ignore(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """Ignore issues (or show them again): those given, written `domain.issue_id`, else every one (of a domain)."""
    registry = ir.async_get(hass)
    if wanted := call.data.get("issue"):
        targets = []
        for name in wanted:
            domain, _, issue_id = name.partition(".")
            if registry.async_get_issue(domain, issue_id) is None:
                raise unknown("issue", name)
            targets.append((domain, issue_id))
    else:
        targets = [(i.domain, i.issue_id) for i in _issues(hass, call.data.get("domain"))]
    for domain, issue_id in targets:
        ir.async_ignore_issue(hass, domain, issue_id, call.data["ignore"])
    return {"issues": [f"{d}.{i}" for d, i in targets]}


async def repair_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    ignored = call.data["include_ignored"]
    return {
        "issues": [
            {
                "issue": f"{i.domain}.{i.issue_id}",
                "domain": i.domain,
                "issue_id": i.issue_id,
                "severity": str(i.severity) if i.severity else None,
                "ignored": i.dismissed_version is not None,
                "created": i.created.isoformat() if i.created else None,
                "translation_key": i.translation_key,
                "placeholders": i.translation_placeholders,
            }
            for i in _issues(hass, call.data.get("domain"))
            if ignored or i.dismissed_version is None
        ]
    }


# ----- reading -----


def _trace_key(hass: HomeAssistant, entity_id: str) -> str:
    domain = entity_id.split(".", 1)[0]
    if domain not in ("automation", "script") or (entry := er.async_get(hass).async_get(entity_id)) is None:
        raise unknown("entity", entity_id)
    # A script's traces are kept under its object ID, an automation's under its ID
    return f"{domain}.{entry.unique_id}"


async def trace_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    from homeassistant.components.trace.util import async_list_traces

    key = _trace_key(hass, call.data["entity_id"])
    runs = await async_list_traces(hass, key.split(".", 1)[0], key)
    return {"runs": sorted(runs, key=lambda r: str(r.get("timestamp", {}).get("start")), reverse=True)}


async def trace_get(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """A run of an automation or a script, step by step; the latest when no run is given."""
    from homeassistant.components.trace.util import async_get_trace, async_list_traces

    key = _trace_key(hass, call.data["entity_id"])
    run_id = call.data.get("run_id")
    if run_id is None:
        runs = await async_list_traces(hass, key.split(".", 1)[0], key)
        if not runs:
            return {"trace": None}
        run_id = max(runs, key=lambda r: str(r.get("timestamp", {}).get("start")))["run_id"]
    try:
        trace = await async_get_trace(hass, key, run_id)
    except KeyError as err:
        raise unknown("run", run_id) from err
    return {"trace": _jsonable(trace)}


def _jsonable(value: Any) -> Any:
    """What a response can hold: the trace's dates, contexts and sets written out."""
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(v) for v in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "as_dict"):
        return _jsonable(value.as_dict())
    return str(value)


async def logbook_get(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """The logbook of entities or devices (everything when none is given) over the hours asked."""
    if "logbook" not in hass.config.components:
        raise unsupported("logbook")
    from homeassistant.components.logbook.helpers import async_determine_event_types
    from homeassistant.components.logbook.processor import EventProcessor
    from homeassistant.components.recorder import get_instance

    entity_ids = call.data.get("entity_id") or None
    device_ids = call.data.get("device_id") or None
    end = dt_util.utcnow()
    start = end - timedelta(hours=call.data["hours"])
    processor = EventProcessor(
        hass, async_determine_event_types(hass, entity_ids, device_ids), entity_ids, device_ids, timestamp=True
    )
    events = await get_instance(hass).async_add_executor_job(processor.get_events, start, end)
    return {"events": _jsonable(events[-MAX_EVENTS:])}


async def notification_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    notifications = hass.data.get("persistent_notification") or {}
    return {"notifications": _jsonable(list(notifications.values()))}


async def system_log_get(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """The warnings and errors of the system log, of a level and above, of some integrations if asked."""
    if (handler := hass.data.get("system_log")) is None:
        raise unsupported("system_log")
    floor = LOG_KEYS.index(call.data["level"])
    wanted = set(call.data.get("integration", []))

    def kept(entry: dict[str, Any]) -> bool:
        if entry.get("level") not in LOG_LEVELS[floor:]:
            return False
        name = str(entry.get("name", ""))
        return not wanted or any(
            name.startswith((f"homeassistant.components.{d}", f"custom_components.{d}")) for d in wanted
        )

    return {"entries": _jsonable([e for e in handler.records.to_list() if kept(e)])}


# ----- Z-Wave and updates -----


def _zwave_node(hass: HomeAssistant, device_id: str) -> Any:
    from homeassistant.components.zwave_js.helpers import async_get_node_from_device_id

    try:
        return async_get_node_from_device_id(hass, device_id)
    except ValueError as err:
        raise unknown("device", device_id) from err


def _zwave_controllers(hass: HomeAssistant, entry_ids: list[str]) -> list[Any]:
    entries = [e for e in hass.config_entries.async_entries("zwave_js") if not entry_ids or e.entry_id in entry_ids]
    controllers = []
    for entry in entries:
        data = getattr(entry, "runtime_data", None)
        client = data.get("client") if isinstance(data, dict) else getattr(data, "client", None)
        if client is not None and client.driver is not None:
            controllers.append(client.driver.controller)
    if not controllers:
        raise unsupported("zwave_js")
    return controllers


async def zwave_rebuild_routes(hass: HomeAssistant, call: ServiceCall) -> None:
    """Rebuild the routes of some devices, or of the whole network when no device is given."""
    try:
        if devices := call.data.get("device_id"):
            for node in [_zwave_node(hass, d) for d in devices]:
                await node.client.driver.controller.async_rebuild_node_routes(node)
        else:
            for controller in _zwave_controllers(hass, call.data.get("entry_id", [])):
                await controller.async_begin_rebuilding_routes()
    except HomeAssistantError:
        raise
    except Exception as err:  # the Z-Wave server's own errors
        raise refused(err) from err


async def zwave_reinterview(hass: HomeAssistant, call: ServiceCall) -> None:
    try:
        for node in [_zwave_node(hass, d) for d in call.data["device_id"]]:
            await node.async_refresh_info()
    except HomeAssistantError:
        raise
    except Exception as err:  # the Z-Wave server's own errors
        raise refused(err) from err


async def update_release_notes(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    component = hass.data.get("update")
    entity = component.get_entity(call.data["entity_id"]) if component is not None else None
    if entity is None:
        raise unknown("entity", call.data["entity_id"])
    from homeassistant.components.update import UpdateEntityFeature

    # An update that has no release notes of its own answers none, not an error
    if not entity.supported_features & UpdateEntityFeature.RELEASE_NOTES:
        return {"release_notes": None, "release_url": entity.release_url}
    try:
        notes = await entity.async_release_notes()
    except NotImplementedError:
        notes = None
    except HomeAssistantError:
        raise
    except Exception as err:  # the integration's own errors while fetching them
        raise refused(err) from err
    return {"release_notes": notes, "release_url": entity.release_url}


ACTIONS: Final[dict[str, Action]] = {
    "repair_create": Action(
        vol.Schema(
            {
                vol.Required("title"): cv.string,
                vol.Optional("description", default=""): cv.string,
                vol.Optional("issue_id"): cv.slug,
                vol.Optional("severity", default="warning"): vol.In(SEVERITIES),
                vol.Optional("persistent", default=False): cv.boolean,
                vol.Optional("learn_more_url"): cv.url,
            }
        ),
        repair_create,
        SupportsResponse.OPTIONAL,
    ),
    "repair_remove": Action(vol.Schema({vol.Required("issue_id"): TEXTS}), repair_remove),
    "repair_ignore": Action(
        vol.Schema(
            {
                vol.Optional("issue"): TEXTS,
                vol.Optional("domain"): cv.string,
                vol.Optional("ignore", default=True): cv.boolean,
            }
        ),
        repair_ignore,
        SupportsResponse.OPTIONAL,
    ),
    "repair_list": Action(
        vol.Schema({vol.Optional("domain"): cv.string, vol.Optional("include_ignored", default=False): cv.boolean}),
        repair_list,
        SupportsResponse.ONLY,
    ),
    "trace_list": Action(vol.Schema({vol.Required("entity_id"): cv.entity_id}), trace_list, SupportsResponse.ONLY),
    "trace_get": Action(
        vol.Schema({vol.Required("entity_id"): cv.entity_id, vol.Optional("run_id"): cv.string}),
        trace_get,
        SupportsResponse.ONLY,
    ),
    "logbook_get": Action(
        vol.Schema(
            {
                vol.Optional("entity_id"): cv.entity_ids,
                vol.Optional("device_id"): TEXTS,
                vol.Optional("hours", default=24): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=744)),
            }
        ),
        logbook_get,
        SupportsResponse.ONLY,
    ),
    "notification_list": Action(vol.Schema({}), notification_list, SupportsResponse.ONLY),
    "system_log_get": Action(
        vol.Schema(
            {
                vol.Optional("level", default="warning"): vol.All(vol.Lower, vol.In(LOG_KEYS)),
                vol.Optional("integration"): TEXTS,
            }
        ),
        system_log_get,
        SupportsResponse.ONLY,
    ),
    "zwave_rebuild_routes": Action(
        vol.Schema({vol.Optional("device_id"): TEXTS, vol.Optional("entry_id"): TEXTS}), zwave_rebuild_routes
    ),
    "zwave_reinterview": Action(vol.Schema({vol.Required("device_id"): TEXTS}), zwave_reinterview),
    "update_release_notes": Action(
        vol.Schema({vol.Required("entity_id"): cv.entity_id}), update_release_notes, SupportsResponse.ONLY
    ),
}

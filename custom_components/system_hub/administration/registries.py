"""Administration actions on the registries: areas, floors, labels, categories, entities and devices.

Creating, changing and deleting areas, floors, labels and categories; their aliases; putting labels and categories
on what can carry them; changing an entity (name, icon, class, entity id, area, hidden, enabled, labels, aliases,
assistants it is exposed to) or a device (name, area, enabled, labels); and reading them: one entity's registry
entry, the devices and entities filtered, a search by words.

A field left out changes nothing; a field given empty (or null) clears what can be cleared (an area's floor, an icon).
"""

from __future__ import annotations

from typing import Any, Final

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import category_registry as cr
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr

from ..const import DOMAIN
from ..registry_compat import all_devices
from . import Action

# The assistants an entity can be exposed to
ASSISTANTS: Final = ("conversation", "cloud.alexa", "cloud.google_assistant")
# The same, as the action's selector writes them (a selector option holds no dot)
ASSISTANT_KEYS: Final = {a.replace(".", "_"): a for a in ASSISTANTS}
# The scopes of the categories Home Assistant shows
SCOPES: Final = ("automation", "script", "scene", "helpers")
# At most this many items read in one answer
MAX_LIST: Final = 5000

TEXTS = vol.All(cv.ensure_list, [cv.string])
OPTIONAL_TEXT = vol.Any(None, cv.string)


def unknown(kind: str, ident: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key=f"admin_unknown_{kind}", translation_placeholders={"id": ident}
    )


def refused(err: Exception) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key="admin_refused", translation_placeholders={"error": str(err)}
    )


def _cleared(value: Any) -> Any:
    """A text given empty clears the value."""
    return None if value == "" else value


def given(call: ServiceCall, *fields: str) -> dict[str, Any]:
    """The fields given in the call (an empty text as None)."""
    return {field: _cleared(call.data[field]) for field in fields if field in call.data}


def new_aliases(current: Any, data: dict[str, Any]) -> list[str]:
    """The aliases once `set`, `add` and `remove` are applied (texts only, in their order)."""
    aliases = [a for a in (current or []) if isinstance(a, str)]
    if "set" in data:
        aliases = list(dict.fromkeys(data["set"]))
    aliases += [a for a in data.get("add", []) if a not in aliases]
    removed = set(data.get("remove", []))
    return [a for a in aliases if a not in removed]


def _labels_exist(hass: HomeAssistant, labels: Any) -> set[str]:
    registry = lr.async_get(hass)
    for label in labels or []:
        if registry.async_get_label(label) is None:
            raise unknown("label", label)
    return set(labels or [])


def _area_exists(hass: HomeAssistant, area_id: Any) -> None:
    if area_id is not None and ar.async_get(hass).async_get_area(area_id) is None:
        raise unknown("area", area_id)


def _floor_exists(hass: HomeAssistant, floor_id: Any) -> None:
    if floor_id is not None and fr.async_get(hass).async_get_floor(floor_id) is None:
        raise unknown("floor", floor_id)


# ----- areas -----


async def area_create(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    data = given(call, "floor_id", "icon", "picture")
    _floor_exists(hass, data.get("floor_id"))
    labels = _labels_exist(hass, call.data.get("labels"))
    try:
        area = ar.async_get(hass).async_create(
            call.data["name"], aliases=set(call.data.get("aliases", [])), labels=labels, **data
        )
    except ValueError as err:
        raise refused(err) from err
    return {"area_id": area.id}


async def area_update(hass: HomeAssistant, call: ServiceCall) -> None:
    area_id = call.data["area_id"]
    registry = ar.async_get(hass)
    if registry.async_get_area(area_id) is None:
        raise unknown("area", area_id)
    data = given(call, "name", "floor_id", "icon", "picture")
    _floor_exists(hass, data.get("floor_id"))
    if "labels" in call.data:
        data["labels"] = _labels_exist(hass, call.data["labels"])
    try:
        registry.async_update(area_id, **data)
    except ValueError as err:
        raise refused(err) from err


async def area_delete(hass: HomeAssistant, call: ServiceCall) -> None:
    registry = ar.async_get(hass)
    for area_id in call.data["area_id"]:
        if registry.async_get_area(area_id) is None:
            raise unknown("area", area_id)
    for area_id in call.data["area_id"]:
        registry.async_delete(area_id)


async def area_aliases(hass: HomeAssistant, call: ServiceCall) -> None:
    registry = ar.async_get(hass)
    area = registry.async_get_area(call.data["area_id"])
    if area is None:
        raise unknown("area", call.data["area_id"])
    registry.async_update(area.id, aliases=set(new_aliases(area.aliases, call.data)))


async def area_floor(hass: HomeAssistant, call: ServiceCall) -> None:
    """Put areas on a floor, or take them off (no floor given)."""
    floor_id = _cleared(call.data.get("floor_id"))
    _floor_exists(hass, floor_id)
    registry = ar.async_get(hass)
    for area_id in call.data["area_id"]:
        _area_exists(hass, area_id)
    for area_id in call.data["area_id"]:
        registry.async_update(area_id, floor_id=floor_id)


# ----- floors -----


async def floor_create(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    try:
        floor = fr.async_get(hass).async_create(
            call.data["name"],
            aliases=set(call.data.get("aliases", [])),
            icon=_cleared(call.data.get("icon")),
            level=call.data.get("level"),
        )
    except ValueError as err:
        raise refused(err) from err
    return {"floor_id": floor.floor_id}


async def floor_update(hass: HomeAssistant, call: ServiceCall) -> None:
    floor_id = call.data["floor_id"]
    _floor_exists(hass, floor_id)
    try:
        fr.async_get(hass).async_update(floor_id, **given(call, "name", "icon", "level"))
    except ValueError as err:
        raise refused(err) from err


async def floor_delete(hass: HomeAssistant, call: ServiceCall) -> None:
    for floor_id in call.data["floor_id"]:
        _floor_exists(hass, floor_id)
    for floor_id in call.data["floor_id"]:
        fr.async_get(hass).async_delete(floor_id)


async def floor_aliases(hass: HomeAssistant, call: ServiceCall) -> None:
    registry = fr.async_get(hass)
    floor = registry.async_get_floor(call.data["floor_id"])
    if floor is None:
        raise unknown("floor", call.data["floor_id"])
    registry.async_update(floor.floor_id, aliases=set(new_aliases(floor.aliases, call.data)))


# ----- labels -----


async def label_create(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    try:
        label = lr.async_get(hass).async_create(call.data["name"], **given(call, "color", "icon", "description"))
    except ValueError as err:
        raise refused(err) from err
    return {"label_id": label.label_id}


async def label_update(hass: HomeAssistant, call: ServiceCall) -> None:
    label_id = call.data["label_id"]
    _labels_exist(hass, [label_id])
    try:
        lr.async_get(hass).async_update(label_id, **given(call, "name", "color", "icon", "description"))
    except ValueError as err:
        raise refused(err) from err


async def label_delete(hass: HomeAssistant, call: ServiceCall) -> None:
    labels = _labels_exist(hass, call.data["label_id"])
    for label_id in labels:
        lr.async_get(hass).async_delete(label_id)


def _targets(hass: HomeAssistant, call: ServiceCall) -> tuple[list[str], list[str], list[str]]:
    """The entities, devices and areas a call targets, all known."""
    entities, devices, areas = (call.data.get(k, []) for k in ("entity_id", "device_id", "area_id"))
    if not (entities or devices or areas):
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="admin_no_target")
    entity_registry, device_registry = er.async_get(hass), dr.async_get(hass)
    for entity_id in entities:
        if entity_registry.async_get(entity_id) is None:
            raise unknown("entity", entity_id)
    for device_id in devices:
        if device_registry.async_get(device_id) is None:
            raise unknown("device", device_id)
    for area_id in areas:
        _area_exists(hass, area_id)
    return entities, devices, areas


def _relabel(hass: HomeAssistant, call: ServiceCall, add: bool) -> None:
    labels = _labels_exist(hass, call.data["label_id"])
    entities, devices, areas = _targets(hass, call)

    def change(current: set[str]) -> set[str]:
        return set(current) | labels if add else set(current) - labels

    entity_registry, device_registry, area_registry = er.async_get(hass), dr.async_get(hass), ar.async_get(hass)
    for entity_id in entities:
        entity_registry.async_update_entity(entity_id, labels=change(entity_registry.async_get(entity_id).labels))
    for device_id in devices:
        device_registry.async_update_device(device_id, labels=change(device_registry.async_get(device_id).labels))
    for area_id in areas:
        area_registry.async_update(area_id, labels=change(area_registry.async_get_area(area_id).labels))


async def label_add(hass: HomeAssistant, call: ServiceCall) -> None:
    _relabel(hass, call, add=True)


async def label_remove(hass: HomeAssistant, call: ServiceCall) -> None:
    _relabel(hass, call, add=False)


# ----- categories -----


def _category_exists(hass: HomeAssistant, scope: str, category_id: str) -> None:
    if cr.async_get(hass).async_get_category(scope=scope, category_id=category_id) is None:
        raise unknown("category", category_id)


async def category_create(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    try:
        category = cr.async_get(hass).async_create(
            scope=call.data["scope"], name=call.data["name"], icon=_cleared(call.data.get("icon"))
        )
    except ValueError as err:
        raise refused(err) from err
    return {"category_id": category.category_id}


async def category_update(hass: HomeAssistant, call: ServiceCall) -> None:
    scope, category_id = call.data["scope"], call.data["category_id"]
    _category_exists(hass, scope, category_id)
    try:
        cr.async_get(hass).async_update(scope=scope, category_id=category_id, **given(call, "name", "icon"))
    except ValueError as err:
        raise refused(err) from err


async def category_delete(hass: HomeAssistant, call: ServiceCall) -> None:
    scope, category_id = call.data["scope"], call.data["category_id"]
    _category_exists(hass, scope, category_id)
    cr.async_get(hass).async_delete(scope=scope, category_id=category_id)


async def category_set(hass: HomeAssistant, call: ServiceCall) -> None:
    """Put entities in a category of a scope, or take them out of it (no category given)."""
    scope, category_id = call.data["scope"], _cleared(call.data.get("category_id"))
    if category_id is not None:
        _category_exists(hass, scope, category_id)
    registry = er.async_get(hass)
    for entity_id in call.data["entity_id"]:
        if registry.async_get(entity_id) is None:
            raise unknown("entity", entity_id)
    for entity_id in call.data["entity_id"]:
        categories = dict(registry.async_get(entity_id).categories)
        if category_id is None:
            categories.pop(scope, None)
        else:
            categories[scope] = category_id
        registry.async_update_entity(entity_id, categories=categories)


# ----- entities -----


async def entity_update(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    registry = er.async_get(hass)
    entity_id = call.data["entity_id"]
    if registry.async_get(entity_id) is None:
        raise unknown("entity", entity_id)
    changes = given(call, "name", "icon", "device_class", "area_id")
    _area_exists(hass, changes.get("area_id"))
    if "new_entity_id" in call.data:
        changes["new_entity_id"] = call.data["new_entity_id"]
    if "labels" in call.data:
        changes["labels"] = _labels_exist(hass, call.data["labels"])
    if "hidden" in call.data:
        changes["hidden_by"] = er.RegistryEntryHider.USER if call.data["hidden"] else None
    if "enabled" in call.data:
        changes["disabled_by"] = None if call.data["enabled"] else er.RegistryEntryDisabler.USER
    try:
        entry = registry.async_update_entity(entity_id, **changes)
    except ValueError as err:
        raise refused(err) from err
    return {"entity_id": entry.entity_id}


async def entity_aliases(hass: HomeAssistant, call: ServiceCall) -> None:
    registry = er.async_get(hass)
    for entity_id in call.data["entity_id"]:
        if registry.async_get(entity_id) is None:
            raise unknown("entity", entity_id)
    for entity_id in call.data["entity_id"]:
        current = registry.async_get(entity_id).aliases
        texts = new_aliases(current, call.data)
        # Home Assistant 2026.x keeps a marker for the entity's own name among the aliases: kept first, as it was
        marker = [a for a in current if not isinstance(a, str)] if isinstance(current, list) else []
        registry.async_update_entity(entity_id, aliases=marker + texts if isinstance(current, list) else set(texts))


async def entity_expose(hass: HomeAssistant, call: ServiceCall) -> None:
    from homeassistant.components.homeassistant.exposed_entities import async_expose_entity

    for entity_id in call.data["entity_id"]:
        if hass.states.get(entity_id) is None and er.async_get(hass).async_get(entity_id) is None:
            raise unknown("entity", entity_id)
    for assistant in call.data.get("assistants", ["conversation"]):
        for entity_id in call.data["entity_id"]:
            async_expose_entity(hass, assistant, entity_id, call.data["expose"])


def _entity_dict(entry: er.RegistryEntry) -> dict[str, Any]:
    return {
        "entity_id": entry.entity_id,
        "unique_id": entry.unique_id,
        "platform": entry.platform,
        "config_entry_id": entry.config_entry_id,
        "device_id": entry.device_id,
        "area_id": entry.area_id,
        "name": entry.name,
        "original_name": entry.original_name,
        "icon": entry.icon,
        "device_class": entry.device_class,
        "original_device_class": entry.original_device_class,
        "disabled_by": entry.disabled_by,
        "hidden_by": entry.hidden_by,
        "entity_category": entry.entity_category,
        "labels": sorted(entry.labels),
        "categories": dict(entry.categories),
        "aliases": [a for a in entry.aliases if isinstance(a, str)],
        "translation_key": entry.translation_key,
    }


async def entity_get(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    entry = er.async_get(hass).async_get(call.data["entity_id"])
    if entry is None:
        raise unknown("entity", call.data["entity_id"])
    return {"entity": _entity_dict(entry)}


# ----- devices -----


async def device_update(hass: HomeAssistant, call: ServiceCall) -> None:
    registry = dr.async_get(hass)
    devices = call.data["device_id"]
    for device_id in devices:
        if registry.async_get(device_id) is None:
            raise unknown("device", device_id)
    changes: dict[str, Any] = {}
    if "name" in call.data:
        if len(devices) > 1:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="admin_one_device")
        changes["name_by_user"] = _cleared(call.data["name"])
    if "area_id" in call.data:
        changes["area_id"] = _cleared(call.data["area_id"])
        _area_exists(hass, changes["area_id"])
    if "labels" in call.data:
        changes["labels"] = _labels_exist(hass, call.data["labels"])
    if "enabled" in call.data:
        changes["disabled_by"] = None if call.data["enabled"] else dr.DeviceEntryDisabler.USER
    for device_id in devices:
        registry.async_update_device(device_id, **changes)


# ----- reading -----


def _device_dict(device: dr.DeviceEntry) -> dict[str, Any]:
    return {
        "device_id": device.id,
        "name": device.name_by_user or device.name,
        "manufacturer": device.manufacturer,
        "model": device.model,
        "area_id": device.area_id,
        "disabled_by": device.disabled_by,
        "labels": sorted(device.labels),
        "config_entries": sorted(device.config_entries),
    }


async def registry_list(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """The devices and the entities, filtered by domain, integration, area, label; disabled ones on demand."""
    domain, integration = call.data.get("domain"), call.data.get("integration")
    area_id, label_id = call.data.get("area_id"), call.data.get("label_id")
    disabled = call.data.get("include_disabled", False)
    entity_registry = er.async_get(hass)
    device_registry = dr.async_get(hass)

    def entity_area(entry: er.RegistryEntry) -> str | None:
        if entry.area_id:
            return entry.area_id
        device = device_registry.async_get(entry.device_id) if entry.device_id else None
        return device.area_id if device else None

    entities = [
        _entity_dict(e)
        for e in entity_registry.entities.values()
        if (disabled or e.disabled_by is None)
        and (not domain or e.domain == domain)
        and (not integration or e.platform == integration)
        and (not area_id or entity_area(e) == area_id)
        and (not label_id or label_id in e.labels)
    ][:MAX_LIST]
    entity_devices = {e["device_id"] for e in entities if e["device_id"]}
    devices = [
        _device_dict(d)
        for d in all_devices(device_registry)
        if (disabled or d.disabled_by is None)
        and (not area_id or d.area_id == area_id)
        and (not label_id or label_id in d.labels)
        and (not (domain or integration) or d.id in entity_devices)
    ][:MAX_LIST]
    return {"devices": devices, "entities": entities}


async def entity_search(hass: HomeAssistant, call: ServiceCall) -> dict[str, Any]:
    """The entities whose id, name or aliases hold every word of the query (case-insensitive)."""
    words = [w for w in str(call.data["query"]).casefold().split() if w]
    domain = call.data.get("domain")
    registry = er.async_get(hass)
    found = []
    for state in hass.states.async_all(domain) if domain else hass.states.async_all():
        entry = registry.async_get(state.entity_id)
        aliases = [a for a in (entry.aliases if entry else []) if isinstance(a, str)]
        text = " ".join([state.entity_id, state.name, *aliases]).casefold()
        if all(w in text for w in words):
            found.append({"entity_id": state.entity_id, "name": state.name, "state": state.state})
        if len(found) >= call.data.get("limit", 50):
            break
    return {"entities": found}


ALIASES_FIELDS: Final = {vol.Optional("set"): TEXTS, vol.Optional("add"): TEXTS, vol.Optional("remove"): TEXTS}
TARGETS: Final = {
    vol.Optional("entity_id"): cv.entity_ids,
    vol.Optional("device_id"): TEXTS,
    vol.Optional("area_id"): TEXTS,
}

ACTIONS: Final[dict[str, Action]] = {
    "area_create": Action(
        vol.Schema(
            {
                vol.Required("name"): cv.string,
                vol.Optional("floor_id"): OPTIONAL_TEXT,
                vol.Optional("icon"): OPTIONAL_TEXT,
                vol.Optional("picture"): OPTIONAL_TEXT,
                vol.Optional("aliases"): TEXTS,
                vol.Optional("labels"): TEXTS,
            }
        ),
        area_create,
        SupportsResponse.OPTIONAL,
    ),
    "area_update": Action(
        vol.Schema(
            {
                vol.Required("area_id"): cv.string,
                vol.Optional("name"): cv.string,
                vol.Optional("floor_id"): OPTIONAL_TEXT,
                vol.Optional("icon"): OPTIONAL_TEXT,
                vol.Optional("picture"): OPTIONAL_TEXT,
                vol.Optional("labels"): TEXTS,
            }
        ),
        area_update,
    ),
    "area_delete": Action(vol.Schema({vol.Required("area_id"): TEXTS}), area_delete),
    "area_aliases": Action(vol.Schema({vol.Required("area_id"): cv.string, **ALIASES_FIELDS}), area_aliases),
    "area_floor": Action(
        vol.Schema({vol.Required("area_id"): TEXTS, vol.Optional("floor_id"): OPTIONAL_TEXT}), area_floor
    ),
    "floor_create": Action(
        vol.Schema(
            {
                vol.Required("name"): cv.string,
                vol.Optional("level"): vol.Any(None, vol.Coerce(int)),
                vol.Optional("icon"): OPTIONAL_TEXT,
                vol.Optional("aliases"): TEXTS,
            }
        ),
        floor_create,
        SupportsResponse.OPTIONAL,
    ),
    "floor_update": Action(
        vol.Schema(
            {
                vol.Required("floor_id"): cv.string,
                vol.Optional("name"): cv.string,
                vol.Optional("level"): vol.Any(None, vol.Coerce(int)),
                vol.Optional("icon"): OPTIONAL_TEXT,
            }
        ),
        floor_update,
    ),
    "floor_delete": Action(vol.Schema({vol.Required("floor_id"): TEXTS}), floor_delete),
    "floor_aliases": Action(vol.Schema({vol.Required("floor_id"): cv.string, **ALIASES_FIELDS}), floor_aliases),
    "label_create": Action(
        vol.Schema(
            {
                vol.Required("name"): cv.string,
                vol.Optional("color"): OPTIONAL_TEXT,
                vol.Optional("icon"): OPTIONAL_TEXT,
                vol.Optional("description"): OPTIONAL_TEXT,
            }
        ),
        label_create,
        SupportsResponse.OPTIONAL,
    ),
    "label_update": Action(
        vol.Schema(
            {
                vol.Required("label_id"): cv.string,
                vol.Optional("name"): cv.string,
                vol.Optional("color"): OPTIONAL_TEXT,
                vol.Optional("icon"): OPTIONAL_TEXT,
                vol.Optional("description"): OPTIONAL_TEXT,
            }
        ),
        label_update,
    ),
    "label_delete": Action(vol.Schema({vol.Required("label_id"): TEXTS}), label_delete),
    "label_add": Action(vol.Schema({vol.Required("label_id"): TEXTS, **TARGETS}), label_add),
    "label_remove": Action(vol.Schema({vol.Required("label_id"): TEXTS, **TARGETS}), label_remove),
    "category_create": Action(
        vol.Schema(
            {
                vol.Required("scope"): vol.In(SCOPES),
                vol.Required("name"): cv.string,
                vol.Optional("icon"): OPTIONAL_TEXT,
            }
        ),
        category_create,
        SupportsResponse.OPTIONAL,
    ),
    "category_update": Action(
        vol.Schema(
            {
                vol.Required("scope"): vol.In(SCOPES),
                vol.Required("category_id"): cv.string,
                vol.Optional("name"): cv.string,
                vol.Optional("icon"): OPTIONAL_TEXT,
            }
        ),
        category_update,
    ),
    "category_delete": Action(
        vol.Schema({vol.Required("scope"): vol.In(SCOPES), vol.Required("category_id"): cv.string}), category_delete
    ),
    "category_set": Action(
        vol.Schema(
            {
                vol.Required("scope"): vol.In(SCOPES),
                vol.Required("entity_id"): cv.entity_ids,
                vol.Optional("category_id"): OPTIONAL_TEXT,
            }
        ),
        category_set,
    ),
    "entity_update": Action(
        vol.Schema(
            {
                vol.Required("entity_id"): cv.entity_id,
                vol.Optional("name"): OPTIONAL_TEXT,
                vol.Optional("icon"): OPTIONAL_TEXT,
                vol.Optional("device_class"): OPTIONAL_TEXT,
                vol.Optional("new_entity_id"): cv.entity_id,
                vol.Optional("area_id"): OPTIONAL_TEXT,
                vol.Optional("labels"): TEXTS,
                vol.Optional("hidden"): cv.boolean,
                vol.Optional("enabled"): cv.boolean,
            }
        ),
        entity_update,
        SupportsResponse.OPTIONAL,
    ),
    "entity_aliases": Action(vol.Schema({vol.Required("entity_id"): cv.entity_ids, **ALIASES_FIELDS}), entity_aliases),
    "entity_expose": Action(
        vol.Schema(
            {
                vol.Required("entity_id"): cv.entity_ids,
                vol.Optional("assistants"): vol.All(
                    cv.ensure_list, [vol.All(lambda a: ASSISTANT_KEYS.get(a, a), vol.In(ASSISTANTS))]
                ),
                vol.Optional("expose", default=True): cv.boolean,
            }
        ),
        entity_expose,
    ),
    "entity_get": Action(vol.Schema({vol.Required("entity_id"): cv.entity_id}), entity_get, SupportsResponse.ONLY),
    "device_update": Action(
        vol.Schema(
            {
                vol.Required("device_id"): TEXTS,
                vol.Optional("name"): OPTIONAL_TEXT,
                vol.Optional("area_id"): OPTIONAL_TEXT,
                vol.Optional("labels"): TEXTS,
                vol.Optional("enabled"): cv.boolean,
            }
        ),
        device_update,
    ),
    "registry_list": Action(
        vol.Schema(
            {
                vol.Optional("domain"): cv.string,
                vol.Optional("integration"): cv.string,
                vol.Optional("area_id"): cv.string,
                vol.Optional("label_id"): cv.string,
                vol.Optional("include_disabled", default=False): cv.boolean,
            }
        ),
        registry_list,
        SupportsResponse.ONLY,
    ),
    "entity_search": Action(
        vol.Schema(
            {
                vol.Required("query"): cv.string,
                vol.Optional("domain"): cv.string,
                vol.Optional("limit", default=50): vol.All(vol.Coerce(int), vol.Range(min=1, max=500)),
            }
        ),
        entity_search,
        SupportsResponse.ONLY,
    ),
}

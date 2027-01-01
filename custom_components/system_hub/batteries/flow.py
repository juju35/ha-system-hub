"""Settings of the Batteries module: threshold, duration, notification times and actions, batteries left out."""

from __future__ import annotations

from typing import Any, Final

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntityFilterSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    LabelSelector,
    LabelSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TimeSelector,
)
from homeassistant.loader import async_get_integrations

from ..notify import notify_choices
from ..registry_compat import device_attr
from .const import (
    BATTERY_TYPE_CHOICES,
    CONF_BATTERY_GROUPS,
    CONF_BATTERY_MODELS,
    CONF_BATTERY_TYPES,
    CONF_DURATION,
    CONF_EVENING,
    CONF_HIDE_OK,
    CONF_IGNORED_ENTITIES,
    CONF_IGNORED_INTEGRATIONS,
    CONF_INCLUDED_LABELS,
    CONF_MORNING,
    CONF_NOTIFY,
    CONF_READING,
    CONF_THRESHOLD,
    DEFAULT_DURATION,
    DEFAULT_EVENING,
    DEFAULT_IGNORED_INTEGRATIONS,
    DEFAULT_MORNING,
    DEFAULT_THRESHOLD,
    MAX_DURATION,
    MAX_QUANTITY,
    MAX_THRESHOLD,
    MIN_DURATION,
    MIN_THRESHOLD,
    READING_LOWEST,
)
from .monitor import battery_type, split_type, valid_groups


def _multi(options: list[Any]) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(options=options, multiple=True, custom_value=True, mode=SelectSelectorMode.DROPDOWN)
    )


async def settings_schema(hass: HomeAssistant, current: dict[str, Any]) -> vol.Schema:
    """Threshold, duration, notification times and actions, entities and integrations left out."""
    notify: list[str] = list(current.get(CONF_NOTIFY, []))
    notify_options = notify_choices(hass, notify)
    # The integrations that provide a battery, plus the ones already left out.
    ignored: list[str] = list(current.get(CONF_IGNORED_INTEGRATIONS, DEFAULT_IGNORED_INTEGRATIONS))
    registry = er.async_get(hass)
    domains = {
        entry.platform
        for state in hass.states.async_all(("sensor", "binary_sensor"))
        if state.attributes.get("device_class") == "battery" and (entry := registry.async_get(state.entity_id))
    } | set(ignored)
    integrations = await async_get_integrations(hass, domains)
    integration_options = sorted(
        (SelectOptionDict(value=d, label=f"{getattr(integrations.get(d), 'name', d)} ({d})") for d in domains),
        key=lambda o: o["label"].casefold(),
    )
    return vol.Schema(
        {
            vol.Required(CONF_THRESHOLD, default=current.get(CONF_THRESHOLD, DEFAULT_THRESHOLD)): NumberSelector(
                NumberSelectorConfig(
                    min=MIN_THRESHOLD,
                    max=MAX_THRESHOLD,
                    step=1,
                    mode=NumberSelectorMode.SLIDER,
                    unit_of_measurement="%",
                )
            ),
            vol.Required(CONF_DURATION, default=current.get(CONF_DURATION, DEFAULT_DURATION)): NumberSelector(
                NumberSelectorConfig(
                    min=MIN_DURATION, max=MAX_DURATION, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="h"
                )
            ),
            vol.Required(CONF_MORNING, default=current.get(CONF_MORNING, DEFAULT_MORNING)): TimeSelector(),
            vol.Required(CONF_EVENING, default=current.get(CONF_EVENING, DEFAULT_EVENING)): TimeSelector(),
            vol.Optional(CONF_NOTIFY, default=notify): _multi(notify_options),
            vol.Optional(CONF_INCLUDED_LABELS, default=list(current.get(CONF_INCLUDED_LABELS, []))): LabelSelector(
                LabelSelectorConfig(multiple=True)
            ),
            vol.Optional(CONF_IGNORED_ENTITIES, default=list(current.get(CONF_IGNORED_ENTITIES, []))): EntitySelector(
                EntitySelectorConfig(
                    multiple=True,
                    filter=[
                        EntityFilterSelectorConfig(domain="sensor", device_class="battery"),
                        EntityFilterSelectorConfig(domain="binary_sensor", device_class="battery"),
                    ],
                )
            ),
            vol.Optional(CONF_IGNORED_INTEGRATIONS, default=ignored): _multi(integration_options),
            vol.Optional(CONF_HIDE_OK, default=bool(current.get(CONF_HIDE_OK, False))): BooleanSelector(),
        }
    )


def _time(value: Any) -> str:
    """`HH:MM:SS`, as the time selector stores it (the panel sends `HH:MM`)."""
    text = str(value)
    return f"{text}:00" if len(text) == 5 else text


def settings_options(user_input: dict[str, Any]) -> dict[str, Any]:
    """The stored options: numbers as integers, times as `HH:MM:SS`, lists sorted and without duplicates."""
    return {
        CONF_THRESHOLD: int(user_input[CONF_THRESHOLD]),
        CONF_DURATION: int(user_input[CONF_DURATION]),
        CONF_MORNING: _time(user_input[CONF_MORNING]),
        CONF_EVENING: _time(user_input[CONF_EVENING]),
        CONF_NOTIFY: sorted(
            {f"notify.{n.strip().removeprefix('notify.')}" for n in user_input.get(CONF_NOTIFY, []) if n.strip()}
        ),
        CONF_INCLUDED_LABELS: sorted(set(user_input.get(CONF_INCLUDED_LABELS, []))),
        CONF_IGNORED_ENTITIES: sorted(set(user_input.get(CONF_IGNORED_ENTITIES, []))),
        CONF_IGNORED_INTEGRATIONS: sorted(
            {d.strip() for d in user_input.get(CONF_IGNORED_INTEGRATIONS, []) if d.strip()}
        ),
        CONF_HIDE_OK: bool(user_input.get(CONF_HIDE_OK, False)),
    }


# ── Battery types ───────────────────────────────────────────────────────────

CONF_SET: Final = "set"
CONF_BATTERY: Final = "battery"
CONF_TYPE: Final = "type"
CONF_QUANTITY: Final = "quantity"
CONF_WHOLE_MODEL: Final = "whole_model"


def _entity_name(hass: HomeAssistant, entity_id: str) -> str:
    entry = er.async_get(hass).async_get(entity_id)
    device = dr.async_get(hass).async_get(entry.device_id) if entry and entry.device_id else None
    if device:
        return device.name_by_user or device.name or entity_id
    state = hass.states.get(entity_id)
    return state.name if state else entity_id


def types_set(hass: HomeAssistant, current: dict[str, Any]) -> list[SelectOptionDict]:
    """The types already set, one choice each: "battery:<entity ID>" or "model:<model>"."""
    types = current.get(CONF_BATTERY_TYPES) or {}
    models = current.get(CONF_BATTERY_MODELS) or {}
    choices = [
        SelectOptionDict(value=f"model:{model}", label=f"{model} — {kind}") for model, kind in sorted(models.items())
    ]
    choices += [
        SelectOptionDict(value=f"battery:{entity_id}", label=f"{_entity_name(hass, entity_id)} — {kind}")
        for entity_id, kind in sorted(types.items(), key=lambda item: _entity_name(hass, item[0]).casefold())
    ]
    return choices


def _set_field(choices: list[SelectOptionDict]) -> dict[Any, Any]:
    """What is set already, all ticked (none: no field)."""
    if not choices:
        return {}
    return {
        vol.Optional(CONF_SET, default=[c["value"] for c in choices]): SelectSelector(
            SelectSelectorConfig(options=choices, multiple=True, mode=SelectSelectorMode.LIST)
        )
    }


def types_schema(hass: HomeAssistant, current: dict[str, Any]) -> vol.Schema:
    """The types set (unticked: removed), and one more to set for a battery or for every device of its model."""
    choices = types_set(hass, current)
    fields = _set_field(choices)
    fields[vol.Optional(CONF_BATTERY)] = EntitySelector(
        EntitySelectorConfig(
            filter=[
                EntityFilterSelectorConfig(domain="sensor", device_class="battery"),
                EntityFilterSelectorConfig(domain="binary_sensor", device_class="battery"),
            ]
        )
    )
    fields[vol.Optional(CONF_TYPE)] = SelectSelector(
        SelectSelectorConfig(
            options=BATTERY_TYPE_CHOICES,
            custom_value=True,
            mode=SelectSelectorMode.DROPDOWN,
            translation_key="battery_type",
        )
    )
    fields[vol.Optional(CONF_QUANTITY, default=1)] = NumberSelector(
        NumberSelectorConfig(min=1, max=MAX_QUANTITY, step=1, mode=NumberSelectorMode.BOX)
    )
    fields[vol.Optional(CONF_WHOLE_MODEL, default=False)] = BooleanSelector()
    return vol.Schema(fields)


def types_options(
    hass: HomeAssistant, current: dict[str, Any], user_input: dict[str, Any]
) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """The types kept and the one added: (per battery, per model, errors)."""
    kept = set(user_input.get(CONF_SET, []))
    types = {k: v for k, v in (current.get(CONF_BATTERY_TYPES) or {}).items() if f"battery:{k}" in kept}
    models = {k: v for k, v in (current.get(CONF_BATTERY_MODELS) or {}).items() if f"model:{k}" in kept}
    entity_id = user_input.get(CONF_BATTERY)
    kind = str(user_input.get(CONF_TYPE) or "").strip()
    if not entity_id and not kind:
        return types, models, {}
    if not entity_id:
        return types, models, {CONF_BATTERY: "battery_required"}
    if not kind:
        return types, models, {CONF_TYPE: "type_required"}
    # "2× AA" typed in the type wins over the quantity field; a built-in rechargeable battery has no count.
    parsed = split_type(kind)
    count, name = parsed if parsed and parsed[0] > 1 else (int(user_input.get(CONF_QUANTITY) or 1), kind)
    value = name if name == "rechargeable" else battery_type(name, count)
    if user_input.get(CONF_WHOLE_MODEL):
        entry = er.async_get(hass).async_get(entity_id)
        devices = dr.async_get(hass)
        device = devices.async_get(entry.device_id) if entry and entry.device_id else None
        model = str(device_attr(devices, device, "model") or "").strip()
        if not model:
            return types, models, {CONF_WHOLE_MODEL: "no_model"}
        models[model] = value
    else:
        types[entity_id] = value
    return types, models, {}


# ── Several sensors of one battery ──────────────────────────────────────────

CONF_SENSORS: Final = "sensors"
CONF_NAME: Final = "name"
# The groups set whose lowest recent reading counts, and the same for the one added
CONF_LOWEST_SET: Final = "lowest_set"
CONF_LOWEST: Final = "lowest"


def _groups(current: dict[str, Any]) -> list[dict[str, Any]]:
    return valid_groups(current.get(CONF_BATTERY_GROUPS))


def groups_schema(hass: HomeAssistant, current: dict[str, Any]) -> vol.Schema:
    """The groups set (unticked: removed), and one more: a name and the sensors of the same battery."""
    choices = [
        SelectOptionDict(
            value=group["entities"][0],
            label=f"{group.get('name') or _entity_name(hass, group['entities'][0])} — {', '.join(group['entities'])}",
        )
        for group in _groups(current)
    ]
    fields = _set_field(choices)
    if choices:
        lowest = [g["entities"][0] for g in _groups(current) if g.get(CONF_READING) == READING_LOWEST]
        fields[vol.Optional(CONF_LOWEST_SET, default=lowest)] = SelectSelector(
            SelectSelectorConfig(options=choices, multiple=True, mode=SelectSelectorMode.LIST)
        )
    fields[vol.Optional(CONF_SENSORS)] = EntitySelector(
        EntitySelectorConfig(
            multiple=True,
            filter=[
                EntityFilterSelectorConfig(domain="sensor", device_class="battery"),
                EntityFilterSelectorConfig(domain="binary_sensor", device_class="battery"),
            ],
        )
    )
    fields[vol.Optional(CONF_NAME)] = TextSelector()
    fields[vol.Optional(CONF_LOWEST, default=False)] = BooleanSelector()
    return vol.Schema(fields)


def _with_reading(group: dict[str, Any], lowest: bool) -> dict[str, Any]:
    """The group with the reading that counts (the most recent one is not written)."""
    kept = {k: v for k, v in group.items() if k != CONF_READING}
    return {**kept, CONF_READING: READING_LOWEST} if lowest else kept


def groups_options(current: dict[str, Any], user_input: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """The groups kept and the one added: (groups, errors). A sensor is in one group only: the last one it is put in."""
    kept = set(user_input.get(CONF_SET, []))
    lowest = user_input.get(CONF_LOWEST_SET, [])
    groups = [
        _with_reading(group, group["entities"][0] in lowest)
        for group in _groups(current)
        if group["entities"][0] in kept
    ]
    sensors = list(dict.fromkeys(user_input.get(CONF_SENSORS) or []))
    if not sensors:
        return groups, {}
    if len(sensors) < 2:
        return groups, {CONF_SENSORS: "two_sensors_required"}
    left = [{**group, "entities": [e for e in group["entities"] if e not in sensors]} for group in groups]
    name = str(user_input.get(CONF_NAME) or "").strip()
    added = _with_reading({**({"name": name} if name else {}), "entities": sensors}, bool(user_input.get(CONF_LOWEST)))
    return [*(group for group in left if len(group["entities"]) > 1), added], {}

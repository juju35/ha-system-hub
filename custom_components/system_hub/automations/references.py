"""The entities each automation, script and scene uses, those it reaches through a device or an area target included.

The direct references come from Home Assistant (entities_in_automation, entities_in_script, entities_in_scene). A
device or an area target is resolved here from the action that uses it, to the entities of that action's own domain
only: `light.turn_off` on an area reaches its lights, not its media players. Only the actions are walked (not the
triggers nor the conditions). A template can't be resolved without running it: skipped, never guessed (a template inside
a list of entity ids comes back as an object, not a text: dropped as well).
"""

from __future__ import annotations

import logging
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)

SOURCE_DOMAINS: Final = ("automation", "script", "scene")


def _texts(data: Any, key: str) -> list[str]:
    """A target field (area_id, device_id) as a list of texts; a template is left out."""
    if not isinstance(data, dict):
        return []
    value = data.get(key)
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [v for v in value if isinstance(v, str)]
    return []


def _nested(step: dict[str, Any], action: str) -> list[list[dict[str, Any]]]:
    """The sequences inside a choose, if, parallel, repeat or sequence step."""
    if action == cv.SCRIPT_ACTION_CHOOSE:
        found = [choice.get("sequence", []) for choice in step.get("choose", []) if isinstance(choice, dict)]
        return [*found, step["default"]] if "default" in step else found
    if action == cv.SCRIPT_ACTION_IF:
        return [step.get("then", []), *([step["else"]] if "else" in step else [])]
    if action == cv.SCRIPT_ACTION_PARALLEL:
        return [s.get("sequence", []) for s in step.get("parallel", []) if isinstance(s, dict)]
    if action == cv.SCRIPT_ACTION_SEQUENCE:
        return [step.get("sequence", [])]
    if action == cv.SCRIPT_ACTION_REPEAT:
        repeat = step.get("repeat")
        return [repeat.get("sequence", [])] if isinstance(repeat, dict) else []
    return []


def targets(sequence: list[dict[str, Any]]) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """(domain, area_id) and (domain, device_id) of the action and device steps of a validated sequence."""
    areas: list[tuple[str, str]] = []
    devices: list[tuple[str, str]] = []
    for step in sequence or []:
        try:
            action = cv.determine_script_action(step)
        except ValueError:
            continue
        if action == cv.SCRIPT_ACTION_CALL_SERVICE:
            service = step.get("action")
            if not isinstance(service, str) or "." not in service:
                continue
            domain = service.split(".", 1)[0]
            for data in (step.get("target"), step.get("data"), step.get("data_template")):
                areas += [(domain, a) for a in _texts(data, "area_id")]
                devices += [(domain, d) for d in _texts(data, "device_id")]
        elif action == cv.SCRIPT_ACTION_DEVICE_AUTOMATION:
            domain, device = step.get("domain"), step.get("device_id")
            if isinstance(domain, str) and isinstance(device, str):
                devices.append((domain, device))
        for inner in _nested(step, action):
            more_areas, more_devices = targets(inner)
            areas += more_areas
            devices += more_devices
    return areas, devices


def _sequence(hass: HomeAssistant, domain: str, entity_id: str) -> list[dict[str, Any]]:
    """The validated actions of an automation or a script; none for one Home Assistant could not load."""
    component = hass.data.get(domain)
    entity = component.get_entity(entity_id) if component is not None and hasattr(component, "get_entity") else None
    script = getattr(entity, "action_script" if domain == "automation" else "script", None)
    return list(getattr(script, "sequence", None) or [])


def _direct(hass: HomeAssistant, domain: str, entity_id: str) -> list[Any]:
    if domain == "automation":
        from homeassistant.components.automation import entities_in_automation

        return list(entities_in_automation(hass, entity_id))
    if domain == "script":
        from homeassistant.components.script import entities_in_script

        return list(entities_in_script(hass, entity_id))
    from homeassistant.components.homeassistant.scene import entities_in_scene

    return list(entities_in_scene(hass, entity_id))


def used_by(hass: HomeAssistant, entity_id: str) -> set[str]:
    """The entities one automation, script or scene uses."""
    domain = entity_id.split(".", 1)[0]
    found = {ref for ref in _direct(hass, domain, entity_id) if isinstance(ref, str)}
    if domain == "scene":
        return found
    areas, devices = targets(_sequence(hass, domain, entity_id))
    entities = er.async_get(hass)
    device_registry = dr.async_get(hass)
    for target_domain, device_id in devices:
        found |= {e.entity_id for e in er.async_entries_for_device(entities, device_id) if e.domain == target_domain}
    for target_domain, area_id in areas:
        found |= {e.entity_id for e in er.async_entries_for_area(entities, area_id) if e.domain == target_domain}
        # A device's entity is in its device's area unless it was put in an area of its own (as Home Assistant
        # resolves an area target)
        for device in dr.async_entries_for_area(device_registry, area_id):
            found |= {
                e.entity_id
                for e in er.async_entries_for_device(entities, device.id)
                if e.domain == target_domain and e.area_id in (None, area_id)
            }
    return found


def invert(sources: dict[str, set[str]], ignored: set[str] | None = None) -> dict[str, list[str]]:
    """{source: entities used} → {entity used: sources, sorted}; the ignored entities left out."""
    ignored = ignored or set()
    used: dict[str, set[str]] = {}
    for source, entities in sources.items():
        for entity_id in entities:
            if entity_id not in ignored:
                used.setdefault(entity_id, set()).add(source)
    return {entity_id: sorted(found) for entity_id, found in used.items()}


def safe_used_by(hass: HomeAssistant, entity_id: str) -> set[str] | None:
    """used_by, or None when this one source can't be read (it doesn't stop the others)."""
    try:
        return used_by(hass, entity_id)
    except Exception:  # noqa: BLE001 - one broken source must not empty the whole map
        _LOGGER.warning("Could not read the entities %s uses", entity_id, exc_info=True)
        return None

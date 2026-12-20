"""Inventory review (Cleanup tab, 5.0.0): what the house's own inventory holds for nothing, each with its evidence.

- **Floors** without an area, **areas** without a device or an entity, **labels** on nothing (entity, device, area,
  the Batteries module). These and the blueprints were listed in Leftovers before 5.0.0.
- **Customizations** (`homeassistant: customize:`) of an entity that no longer exists.
- **Blueprints** no automation or script uses (Home Assistant's own count, plus the YAML files read for one not
  loaded).
- **Integrations** with no device and no entity: only to check, an integration may offer actions alone.
- **Areas without sensor**: with devices, but no temperature, humidity or motion sensor. Information only.

The evidence of an item is where its id was looked for: the targets of the loaded automations and scripts (Home
Assistant's own reading), every YAML file of the configuration and the dashboards stored by Home Assistant.
**Unused** only when all were read in full and none names it; then, and only then, a floor, an area or a label can
be removed here (`async_remove` checks it again first). A blueprint is removed through
Home Assistant's own command, which refuses one in use. Nothing else is changed: a customization is fixed in its file,
an integration on its own page. Kept a few minutes; the files are read in the executor.
"""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr

from ..batteries.const import CONF_INCLUDED_LABELS
from ..const import DOMAIN, MODULE_BATTERIES
from ..registry_compat import all_devices, device_entry_ids
from .leftovers import _yaml_text_by_file
from .usage import async_cached

CACHE_KEY: Final = "system_hub_inventory"
# The dashboards stored by Home Assistant, read within bounds
MAX_DASHBOARD_BYTES: Final = 8 * 1024 * 1024
# What an area is expected to sense
SENSES: Final = ("temperature", "humidity", "motion")
MOTION: Final = frozenset({"motion", "occupancy", "presence"})
# Integrations that hold no device or entity by design
QUIET: Final = frozenset(
    {"system_hub", "backup", "cloud", "hassio", "homeassistant", "met", "radio_browser", "shopping_list", "sun"}
)
REMOVABLE: Final = ("floor", "area", "label")
ORDER: Final = ("unused", "review", "obsolete", "info")


def _named(value: str, text: str) -> bool:
    return re.search(rf"(?<![\w.\-/]){re.escape(value)}(?![\w\-])", text) is not None


def _read(config_dir: Path) -> tuple[dict[str, str], bool, dict[str, str], bool]:
    """The YAML files and the stored dashboards, each with whether it was read in full (executor)."""
    try:
        yaml, yaml_complete = _yaml_text_by_file(config_dir), True
    except OSError:
        yaml, yaml_complete = {}, False
    dashboards: dict[str, str] = {}
    complete = True
    total = 0
    storage = config_dir / ".storage"
    try:
        files = sorted(f for f in storage.iterdir() if f.is_file() and f.name.startswith("lovelace"))
    except OSError:
        files = []
    for file in files:
        try:
            size = file.stat().st_size
            if total + size > MAX_DASHBOARD_BYTES:
                complete = False
                break
            dashboards[file.name] = file.read_text(encoding="utf-8", errors="replace")
            total += size
        except OSError:
            complete = False
    return yaml, yaml_complete, dashboards, complete


def _blueprints(config_dir: Path) -> list[tuple[str, str]]:
    """Each blueprint file: its domain and its path in that domain's folder (executor)."""
    found = []
    for domain in ("automation", "script"):
        folder = config_dir / "blueprints" / domain
        if folder.is_dir():
            found.extend((domain, str(p.relative_to(folder))) for p in sorted(folder.rglob("*.y*ml")) if p.is_file())
    return found


def _customized(hass: HomeAssistant) -> list[str]:
    """The entity ids `customize:` names one by one."""
    from homeassistant.core_config import DATA_CUSTOMIZE  # noqa: PLC0415

    values = hass.data.get(DATA_CUSTOMIZE)
    return sorted(getattr(values, "_exact", None) or {})


def _targets(hass: HomeAssistant) -> dict[str, dict[str, list[str]]] | None:
    """The floors, areas and labels each loaded automation and script targets (Home Assistant's own reading), None
    when one cannot be read."""
    found: dict[str, dict[str, list[str]]] = {"floor": {}, "area": {}, "label": {}}
    for state in hass.states.async_all(("automation", "script")):
        try:
            if state.domain == "automation":
                from homeassistant.components import automation as owner  # noqa: PLC0415

                read = (owner.floors_in_automation, owner.areas_in_automation, owner.labels_in_automation)
            else:
                from homeassistant.components import script as owner  # noqa: PLC0415

                read = (owner.floors_in_script, owner.areas_in_script, owner.labels_in_script)
            for kind, ids in zip(("floor", "area", "label"), (r(hass, state.entity_id) for r in read), strict=True):
                for item_id in ids:
                    found[kind].setdefault(item_id, []).append(state.entity_id)
        except Exception:  # noqa: BLE001 - an automation that cannot be read leaves the evidence incomplete
            return None
    return found


def _evidence(value: str, yaml: dict[str, str], dashboards: dict[str, str], skip: str = "") -> list[str]:
    """The files that name a value, the YAML ones by path, the dashboards by store."""
    found = [name for name, text in sorted(yaml.items()) if not name.startswith(skip or "\x00") and _named(value, text)]
    found.extend(f".storage/{name}" for name, text in sorted(dashboards.items()) if _named(value, text))
    return found


def _item(kind: str, item_id: str, name: str, verdict: str, detail: dict[str, Any], refs: list[str]) -> dict[str, Any]:
    return {"kind": kind, "id": item_id, "name": name, "verdict": verdict, "detail": detail, "refs": refs}


async def _scan(hass: HomeAssistant) -> dict[str, Any]:
    config_dir = Path(hass.config.path())

    def _files() -> tuple[dict[str, str], bool, dict[str, str], bool, list[tuple[str, str]]]:
        return (*_read(config_dir), _blueprints(config_dir))

    yaml, yaml_complete, dashboards, dash_complete, blueprints = await hass.async_add_executor_job(_files)
    targets = _targets(hass)
    complete = yaml_complete and dash_complete and targets is not None
    targeted = targets or {"floor": {}, "area": {}, "label": {}}
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    areas = ar.async_get(hass)
    floors = fr.async_get(hass)
    labels = lr.async_get(hass)
    entity_list = list(entities.entities.values())
    device_list = all_devices(devices)

    def verdict(refs: list[str]) -> str:
        return "unused" if complete and not refs else "review"

    items: list[dict[str, Any]] = []
    # Floors and areas
    area_list = list(areas.async_list_areas())
    for floor in floors.async_list_floors():
        held = [a for a in area_list if a.floor_id == floor.floor_id]
        if not held:
            refs = targeted["floor"].get(floor.floor_id, []) + _evidence(floor.floor_id, yaml, dashboards)
            items.append(_item("floor", floor.floor_id, floor.name, verdict(refs), {}, refs))
    area_devices: dict[str, list[dr.DeviceEntry]] = {}
    for device in device_list:
        if device.area_id:
            area_devices.setdefault(device.area_id, []).append(device)
    area_entities: dict[str, list[er.RegistryEntry]] = {}
    device_area = {d.id: d.area_id for d in device_list}
    for entry in entity_list:
        area_id = entry.area_id or device_area.get(entry.device_id or "")
        if area_id:
            area_entities.setdefault(area_id, []).append(entry)
    for area in area_list:
        held_devices = area_devices.get(area.id, [])
        held_entities = area_entities.get(area.id, [])
        if not held_devices and not held_entities:
            refs = targeted["area"].get(area.id, []) + _evidence(area.id, yaml, dashboards)
            items.append(_item("area", area.id, area.name, verdict(refs), {}, refs))
            continue
        senses = set()
        for entry in held_entities:
            state = hass.states.get(entry.entity_id)
            device_class = (
                (state.attributes.get("device_class") if state else None)
                or entry.device_class
                or entry.original_device_class
            )
            if device_class in ("temperature", "humidity"):
                senses.add(device_class)
            elif device_class in MOTION:
                senses.add("motion")
        missing = [s for s in SENSES if s not in senses]
        if held_devices and missing:
            items.append(
                _item("sensors", area.id, area.name, "info", {"missing": missing, "devices": len(held_devices)}, [])
            )
    # Labels
    label_uses: dict[str, int] = {}
    # The labels the Batteries module watches are used by it
    for entry in hass.config_entries.async_entries(DOMAIN):
        options = entry.options.get(MODULE_BATTERIES)
        if isinstance(options, dict):
            for label_id in options.get(CONF_INCLUDED_LABELS, []):
                label_uses[label_id] = label_uses.get(label_id, 0) + 1
    for holder in (*entity_list, *device_list, *area_list):
        for label_id in getattr(holder, "labels", ()) or ():
            label_uses[label_id] = label_uses.get(label_id, 0) + 1
    usages: dict[str, list[dict[str, Any]]] = {"label": [], "blueprint": [], "integration": []}
    for label in labels.async_list_labels():
        uses = label_uses.get(label.label_id, 0)
        usages["label"].append({"name": label.name, "uses": uses})
        if not uses:
            refs = targeted["label"].get(label.label_id, []) + _evidence(label.label_id, yaml, dashboards)
            items.append(_item("label", label.label_id, label.name, verdict(refs), {}, refs))
    # Customizations of an entity gone
    for entity_id in _customized(hass):
        if hass.states.get(entity_id) is None and entities.async_get(entity_id) is None:
            refs = [name for name, text in sorted(yaml.items()) if _named(entity_id, text)]
            items.append(_item("customize", entity_id, entity_id, "obsolete", {}, refs))
    # Blueprints
    loaded = {"automation": "automation" in hass.config.components, "script": "script" in hass.config.components}
    for domain, path in blueprints:
        users: list[str] = []
        read = loaded[domain]
        if read:
            try:
                if domain == "automation":
                    from homeassistant.components.automation import automations_with_blueprint  # noqa: PLC0415

                    users = automations_with_blueprint(hass, path)
                else:
                    from homeassistant.components.script import scripts_with_blueprint  # noqa: PLC0415

                    users = scripts_with_blueprint(hass, path)
            except Exception:  # noqa: BLE001 - an unreadable list of users cannot prove disuse
                read = False
        refs = [] if users else _evidence(path, yaml, {}, skip="blueprints/")
        usages["blueprint"].append({"name": path, "uses": len(users)})
        if not users:
            name = Path(path).stem.replace("_", " ")
            sure = read and yaml_complete and not refs
            items.append(
                _item(
                    "blueprint",
                    f"{domain}/{path}",
                    name,
                    "unused" if sure else "review",
                    {"domain": domain, "path": path},
                    refs,
                )
            )
    # Integrations without a device or an entity
    entry_devices: dict[str, int] = {}
    for device in device_list:
        for entry_id in device_entry_ids(device):
            entry_devices[entry_id] = entry_devices.get(entry_id, 0) + 1
    entry_entities: dict[str, int] = {}
    for entry in entity_list:
        if entry.config_entry_id:
            entry_entities[entry.config_entry_id] = entry_entities.get(entry.config_entry_id, 0) + 1
    for config_entry in hass.config_entries.async_entries():
        if config_entry.disabled_by or config_entry.domain in QUIET or config_entry.source in ("system", "ignore"):
            continue
        held = entry_devices.get(config_entry.entry_id, 0) + entry_entities.get(config_entry.entry_id, 0)
        usages["integration"].append({"name": config_entry.title or config_entry.domain, "uses": held})
        if not held:
            actions = bool(hass.services.async_services_for_domain(config_entry.domain))
            items.append(
                _item(
                    "integration",
                    config_entry.entry_id,
                    config_entry.title or config_entry.domain,
                    "review",
                    {"domain": config_entry.domain, "actions": actions},
                    [],
                )
            )
    for group in usages.values():
        group.sort(key=lambda u: (u["uses"], u["name"].lower()))
    items.sort(key=lambda i: (ORDER.index(i["verdict"]), i["kind"], i["name"].lower()))
    incomplete = [
        k
        for k, done in (("yaml", yaml_complete), ("dashboard", dash_complete), ("automation", targets is not None))
        if not done
    ]
    totals = {v: sum(i["verdict"] == v for i in items) for v in ORDER}
    return {
        "items": items,
        "usages": usages,
        "totals": totals,
        "incomplete": incomplete,
        "counts": {"yaml": len(yaml), "dashboard": len(dashboards)},
        "checked": time.time(),
    }


async def async_inventory(hass: HomeAssistant, force: bool = False) -> dict[str, Any]:
    """The inventory review, kept a few minutes."""
    return await async_cached(hass, CACHE_KEY, _scan, force)


class InventoryError(Exception):
    """A removal refused: its code is sent as the websocket error code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


async def async_remove(hass: HomeAssistant, kind: str, item_id: str) -> dict[str, Any]:
    """Removes a floor, an area or a label after a fresh scan says it is still unused, then the new review."""
    if kind not in REMOVABLE:
        raise InventoryError("not_removable")
    found = await async_inventory(hass, force=True)
    item = next((i for i in found["items"] if i["kind"] == kind and i["id"] == item_id), None)
    if item is None or item["verdict"] != "unused":
        raise InventoryError("in_use")
    if kind == "floor":
        fr.async_get(hass).async_delete(item_id)
    elif kind == "area":
        ar.async_get(hass).async_delete(item_id)
    else:
        lr.async_get(hass).async_delete(item_id)
    return await async_inventory(hass, force=True)

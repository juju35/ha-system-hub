"""The recorder configuration advised by the Database module: what to leave out of the recorder, by integration, in as
few lines as can be — whole domains, wildcards (entity_globs), then entities one by one.

An integration is advised when its entities wrote enough states in the last 24 hours. Its entities are all those of the
registry (the ones that wrote nothing too, so that a wildcard holds), but for the ones kept: an entity with long-term
statistics (state_class), a door, window, motion, presence or safety sensor, a light, a lock, an alarm, a person…
Those are kept unless asked for. The update and calendar domains are advised as a whole.

A wildcard is only written when it matches no entity of Home Assistant (in the registry, disabled ones too, or in the
states) outside the integration's own choice — or already left out of the recorder. Matching per integration keeps a
wildcard from reaching another integration's entities, today or tomorrow.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from fnmatch import fnmatchcase
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

# Writes a day from which an integration is listed
MIN_DAY: Final = 100
# Integrations listed, the ones that wrote the most first
TOP_ADVICE: Final = 30
# A wildcard covers at least this many entities
MIN_GLOB: Final = 3
# Domains advised as a whole: their history serves nobody
WHOLE_DOMAINS: Final = ("update", "calendar")
# Kept: what history and the logbook are read for
KEEP_DOMAINS: Final = frozenset(
    {
        "alarm_control_panel",
        "automation",
        "climate",
        "cover",
        "device_tracker",
        "fan",
        "humidifier",
        "input_boolean",
        "input_number",
        "input_select",
        "lawn_mower",
        "light",
        "lock",
        "person",
        "script",
        "siren",
        "switch",
        "vacuum",
        "valve",
        "water_heater",
        "zone",
    }
)
KEEP_BINARY_CLASSES: Final = frozenset(
    {
        "carbon_monoxide",
        "door",
        "garage_door",
        "gas",
        "lock",
        "moisture",
        "motion",
        "occupancy",
        "opening",
        "presence",
        "safety",
        "smoke",
        "tamper",
        "window",
    }
)
# Helpers and integrations made by the user: never advised
SKIP_PLATFORMS: Final = frozenset(
    {
        "counter",
        "derivative",
        "filter",
        "group",
        "history_stats",
        "input_boolean",
        "input_datetime",
        "input_number",
        "input_select",
        "input_text",
        "integration",
        "min_max",
        "schedule",
        "statistics",
        "switch_as_x",
        "system_hub",
        "template",
        "threshold",
        "timer",
        "trend",
        "utility_meter",
    }
)


def _kept(hass: HomeAssistant, entry: er.RegistryEntry | None, entity_id: str) -> bool:
    """Kept in the recorder: its history or its statistics are read."""
    domain = entity_id.split(".", 1)[0]
    state = hass.states.get(entity_id)
    attributes = state.attributes if state else {}
    if domain in KEEP_DOMAINS:
        # A switch, a fan… of configuration (a container's, a setting's) is not a device's state
        return not (entry and entry.entity_category)
    if attributes.get("state_class") or (entry and (entry.capabilities or {}).get("state_class")):
        return True
    device_class = attributes.get("device_class") or (entry and (entry.device_class or entry.original_device_class))
    return domain == "binary_sensor" and device_class in KEEP_BINARY_CLASSES


# One word too common to start a wildcard alone: tomorrow another integration's entity could start with it
GENERIC_WORDS: Final = frozenset(
    {
        "bathroom", "bedroom", "bureau", "chambre", "cuisine", "entree", "exterieur", "garage", "garden", "hall",
        "home", "house", "indoor", "interieur", "jardin", "kitchen", "living", "maison", "my", "new", "office",
        "outdoor", "piece", "room", "salle", "salon", "sejour", "the", "toilettes", "wc",
    }
)  # fmt: skip


def _prefixes(entity_id: str) -> list[tuple[str, str]]:
    """The wildcards that could cover an entity: each start of its object id at a word ending, for its domain alone
    (sensor.nas_*) and for every domain ("*.nas_*"), the longest first; a single word shorter than 3 letters or too
    common (home_, maison_…) is not one."""
    domain, object_id = entity_id.split(".", 1)
    words = object_id.split("_")
    found = []
    for n in range(len(words) - 1, 0, -1):
        if n == 1 and (len(words[0]) < 3 or words[0] in GENERIC_WORDS):
            continue
        start = "_".join(words[:n]) + "_"
        found.append((domain, start))
        found.append(("*", start))
    return found


def _glob(key: tuple[str, str]) -> str:
    return f"{key[0]}.{key[1]}*"


def prefix_index(everything: Iterable[str]) -> dict[tuple[str, str], set[str]]:
    """Every entity under each wildcard that could cover it, built once for all the integrations."""
    index: dict[tuple[str, str], set[str]] = defaultdict(set)
    for entity_id in everything:
        for key in _prefixes(entity_id):
            index[key].add(entity_id)
    return index


def compact(
    chosen: Iterable[str],
    allowed: Callable[[str], bool],
    index: dict[tuple[str, str], set[str]],
) -> dict[str, list[str]]:
    """The fewest lines leaving out `chosen`: wildcards matching nothing outside `chosen` (or what `allowed` lets them
    match: what is already left out), each covering MIN_GLOB entities or more, the one that covers the most first;
    the rest one by one. `index` holds every entity of Home Assistant (prefix_index), `chosen` included."""
    chosen = set(chosen)
    keys = {key for entity_id in chosen for key in _prefixes(entity_id)}
    # The wildcards that stay within what may be left out
    candidates = {}
    for key in keys:
        matched = index.get(key, set())
        covered = matched & chosen
        if len(covered) >= MIN_GLOB and all(e in chosen or allowed(e) for e in matched):
            candidates[key] = covered
    left = set(chosen)
    globs: list[str] = []
    while candidates:
        # The most entities still to cover; then for a single domain (a narrower wildcard); then the shortest
        key, covered = max(
            candidates.items(), key=lambda item: (len(item[1] & left), item[0][0] != "*", -len(item[0][1]))
        )
        if len(covered & left) < MIN_GLOB:
            break
        globs.append(_glob(key))
        left -= covered
        del candidates[key]
    # A wildcard wholly covered by another one chosen after it is dropped
    kept = [g for g in globs if not any(o != g and _covers(o, g, chosen) for o in globs)]
    return {"entity_globs": sorted(kept), "entities": sorted(left)}


def _covers(outer: str, inner: str, chosen: set[str]) -> bool:
    """`outer` matches every chosen entity `inner` matches, and is the wider of the two."""
    inner_set = {e for e in chosen if fnmatchcase(e, inner)}
    return len(outer) < len(inner) and all(fnmatchcase(e, outer) for e in inner_set)


def _name(hass: HomeAssistant, platform: str) -> str:
    from homeassistant.loader import async_get_loaded_integration  # noqa: PLC0415

    try:
        return async_get_loaded_integration(hass, platform).name
    except Exception:  # noqa: BLE001 - an integration not loaded is named by its domain
        return platform


def advice(hass: HomeAssistant, counts: list[tuple[str, int]], recorded: Callable[[str], bool] | None) -> list[dict]:
    """The integrations to leave out of the recorder, the ones that wrote the most first: each with its states of the
    day, its entities left out and kept, and the lines for both (`lines`: without the kept ones, `lines_all`: with)."""
    registry = er.async_get(hass)
    written = dict(counts)
    excluded = (lambda e: not recorded(e)) if recorded else (lambda _e: False)
    everything = set(registry.entities) | set(hass.states.async_entity_ids()) | set(written)
    index = prefix_index(everything)
    by_platform: dict[str, list[str]] = defaultdict(list)
    for entry in registry.entities.values():
        by_platform[entry.platform].append(entry.entity_id)
    groups: list[dict[str, Any]] = []
    for domain in WHOLE_DOMAINS:
        ids = [e for e in everything if e.startswith(f"{domain}.")]
        if not ids or all(excluded(e) for e in ids):
            continue
        groups.append(
            {
                "key": f"domain:{domain}",
                "domain": domain,
                "name": _name(hass, domain),
                "whole_domain": True,
                "count": sum(written.get(e, 0) for e in ids),
                "entities": len(ids),
                "kept": 0,
                "advised": True,
                "lines": {"domains": [domain]},
                "lines_all": {"domains": [domain]},
            }
        )
    whole = tuple(f"{d}." for d in WHOLE_DOMAINS)
    for platform, registered in by_platform.items():
        if platform in SKIP_PLATFORMS:
            continue
        ids = [e for e in registered if not e.startswith(whole) and not excluded(e)]
        count = sum(written.get(e, 0) for e in ids)
        if count < MIN_DAY:
            continue
        kept = {e for e in ids if _kept(hass, registry.async_get(e), e)}
        noisy = [e for e in ids if e not in kept]
        noisy_count = sum(written.get(e, 0) for e in noisy)
        # Kept apart, an entity of another integration may never be matched; what is already left out may
        lines = compact(noisy, excluded, index) if noisy else {"entity_globs": [], "entities": []}
        lines_all = compact(ids, excluded, index) if kept else lines
        groups.append(
            {
                "key": platform,
                "domain": platform,
                "name": _name(hass, platform),
                "whole_domain": False,
                "count": noisy_count,
                "count_all": count,
                "entities": len(noisy),
                "kept": len(kept),
                # Advised when what it writes is mostly states nobody reads: no statistics, no door, no light…
                "advised": bool(noisy) and noisy_count >= 0.8 * count,
                "lines": lines,
                "lines_all": lines_all,
            }
        )
    groups.sort(key=lambda g: -max(g["count"], g.get("count_all", 0)))
    return groups[:TOP_ADVICE]


async def async_current(hass: HomeAssistant) -> dict[str, list[str]] | None:
    """What configuration.yaml leaves out of the recorder now (recorder: exclude:); None when it cannot be read."""
    from homeassistant import config as conf_util  # noqa: PLC0415

    try:
        config = await conf_util.async_hass_config_yaml(hass)
    except Exception:  # noqa: BLE001 - the advice is then given without the lines already there
        return None
    exclude = ((config.get("recorder") or {}).get("exclude")) or {}
    return {
        key: [str(v) for v in (exclude.get(key) or [])]
        for key in ("domains", "entity_globs", "entities", "event_types")
    }

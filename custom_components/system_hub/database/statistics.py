"""Orphaned statistics (Database tab): the long-term statistics the recorder keeps for nothing.

A statistic of the recorder (`source` "recorder", an entity's) is orphaned when its entity is gone — no state and not
in the entity registry — or when the entity no longer has a `state_class`, so nothing new is recorded (its old rows
are still kept). Statistics of other sources (an integration's imported ones, `sensor:…`) are never listed.

Each comes with its rows (hourly and 5-minute), its first and last hour, and the space they take: the tables' bytes
shared by rows, when the engine tells the tables' sizes (MariaDB / MySQL, PostgreSQL), else unknown. A statistic the
energy settings name is protected, as are statistics of entities still present without a state class.

Read on demand in the recorder's thread; removing goes through the recorder (`clear_statistics`), as Developer tools.
"""

from __future__ import annotations

from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import RECORDER_DOMAIN, _tables

LONG: Final = "statistics"
SHORT: Final = "statistics_short_term"


def _read(instance: Any) -> list[dict[str, Any]]:
    """Run in the recorder's thread: every recorder statistic with its rows and hours."""
    from homeassistant.components.recorder.util import session_scope  # noqa: PLC0415
    from sqlalchemy import text  # noqa: PLC0415

    with session_scope(session=instance.get_session(), read_only=True) as session:
        meta = session.execute(
            text("SELECT id, statistic_id, unit_of_measurement FROM statistics_meta WHERE source = 'recorder'")
        ).all()
        counts: dict[str, dict[int, tuple[int, float | None, float | None]]] = {}
        for table in (LONG, SHORT):
            rows = session.execute(
                text(f"SELECT metadata_id, COUNT(*), MIN(start_ts), MAX(start_ts) FROM {table} GROUP BY metadata_id")  # noqa: S608 - fixed names
            ).all()
            counts[table] = {int(m): (int(n), first, last) for m, n, first, last in rows}
    found = []
    for meta_id, statistic_id, unit in meta:
        long = counts[LONG].get(int(meta_id), (0, None, None))
        short = counts[SHORT].get(int(meta_id), (0, None, None))
        found.append(
            {
                "statistic_id": str(statistic_id),
                "unit": unit,
                "rows": long[0],
                "short_rows": short[0],
                "first": long[1] or short[1],
                "last": long[2] or short[2],
            }
        )
    return found


def _bytes_per_row(tables: list[dict[str, Any]]) -> dict[str, float]:
    """The bytes a row of each statistics table takes, when the engine tells the table's size."""
    per: dict[str, float] = {}
    for table in tables:
        if table["name"] in (LONG, SHORT) and table.get("size") and table.get("rows"):
            per[table["name"]] = table["size"] / table["rows"]
    return per


async def _energy_ids(hass: HomeAssistant) -> set[str] | None:
    """The statistics the energy settings name (their history is the Energy dashboard's)."""
    if "energy" not in hass.config.components:
        return set()
    try:
        from homeassistant.components.energy.data import async_get_manager  # noqa: PLC0415

        manager = await async_get_manager(hass)
    except Exception:  # noqa: BLE001 - no energy settings
        return None
    found: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key.startswith("stat_") and isinstance(value, str):
                    found.add(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(manager.data or {})
    return found


def _reason(hass: HomeAssistant, registry: er.EntityRegistry, statistic_id: str) -> str | None:
    state = hass.states.get(statistic_id)
    if state is None and registry.async_get(statistic_id) is None:
        return "gone"
    if (
        state is not None
        and state.state not in ("unknown", "unavailable")
        and not state.attributes.get("restored")
        and state.attributes.get("state_class") is None
    ):
        return "not_measured"
    return None


async def async_orphaned_statistics(hass: HomeAssistant) -> dict[str, Any]:
    """The recorder statistics kept for nothing, the biggest first."""
    if RECORDER_DOMAIN not in hass.config.components:
        return {"statistics": [], "rows": 0, "size": None}
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415

    instance = get_instance(hass)
    if getattr(instance, "migration_in_progress", False) is True:
        return {"statistics": [], "rows": 0, "size": None}
    stats = await instance.async_add_executor_job(_read, instance)
    tables = await instance.async_add_executor_job(_tables, instance)
    per = _bytes_per_row(tables["tables"])
    energy = await _energy_ids(hass)
    registry = er.async_get(hass)
    found = []
    for stat in stats:
        reason = _reason(hass, registry, stat["statistic_id"])
        if reason is None:
            continue
        size = None
        if per:
            size = round(stat["rows"] * per.get(LONG, 0) + stat["short_rows"] * per.get(SHORT, 0))
        protected = energy is None or stat["statistic_id"] in energy
        found.append(
            {
                **stat,
                "reason": reason,
                "size": size,
                "energy": energy is not None and protected,
                "removable": reason == "gone" and not protected,
            }
        )
    found.sort(key=lambda s: -(s["rows"] + s["short_rows"]))
    sized = [s["size"] for s in found if s["size"] is not None]
    return {
        "statistics": found,
        "rows": sum(s["rows"] + s["short_rows"] for s in found),
        "size": sum(sized) if sized else None,
    }


async def async_all_statistics(hass: HomeAssistant, limit: int = 200) -> dict[str, Any]:
    """Every recorder statistic with its rows and its space, the heaviest first (Database → Statistics, 4.42.0): those
    the Energy settings name are protected, those orphaned say why."""
    if RECORDER_DOMAIN not in hass.config.components:
        return {"statistics": [], "count": 0, "rows": 0, "size": None, "energy": []}
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415

    instance = get_instance(hass)
    if getattr(instance, "migration_in_progress", False) is True:
        return {"statistics": [], "count": 0, "rows": 0, "size": None, "energy": []}
    stats = await instance.async_add_executor_job(_read, instance)
    tables = await instance.async_add_executor_job(_tables, instance)
    per = _bytes_per_row(tables["tables"])
    energy = await _energy_ids(hass)
    registry = er.async_get(hass)
    found = []
    for stat in stats:
        size = round(stat["rows"] * per.get(LONG, 0) + stat["short_rows"] * per.get(SHORT, 0)) if per else None
        found.append(
            {
                **stat,
                "size": size,
                "energy": energy is None or stat["statistic_id"] in energy,
                "reason": _reason(hass, registry, stat["statistic_id"]),
            }
        )
    found.sort(key=lambda s: -(s["size"] if s["size"] is not None else s["rows"] + s["short_rows"]))
    sized = [s["size"] for s in found if s["size"] is not None]
    return {
        "statistics": found[:limit],
        "count": len(found),
        "rows": sum(s["rows"] + s["short_rows"] for s in found),
        "size": sum(sized) if sized else None,
        "orphaned": sum(s["reason"] is not None for s in found),
    }


async def async_clear_statistics(hass: HomeAssistant, statistic_ids: list[str]) -> list[str]:
    """Remove the statistics asked for that are still orphaned (checked again first); returns those removed."""
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415

    # Repeat the same source, energy and registry checks as the report, including for direct calls.
    report = await async_orphaned_statistics(hass)
    eligible = {row["statistic_id"] for row in report["statistics"] if row["removable"]}
    wanted = [s for s in dict.fromkeys(statistic_ids) if s in eligible]
    if not wanted:
        return []
    instance = get_instance(hass)
    instance.async_clear_statistics(wanted)
    await instance.async_block_till_done()
    return wanted

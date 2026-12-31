"""The failed automations and the unavailable linked entities, watched by System Hub itself.

Failed automations: at each `automation_triggered` event, the run's trace is read once it has ended (polled every
second, for a minute at most: a run still waiting after that is not classified) and classified (runs.py). The state is
kept per automation and per trigger. An automation is listed after the number of failures in a row set (the highest
count of the entities it uses wins); a success of the same trigger clears it.

Unavailable linked entities: the entities the automations, scripts and scenes use (references.py) are watched; one
that stays `unavailable` for the minutes set is listed, with what uses it. `unknown` doesn't count (often normal). The
map is built again when the automations are reloaded, when one is added or renamed, every 20 minutes (a script
changed has no event), and on demand. The entities of a device powered by a plug switched off on purpose (powered.py)
are left out while it is off; switched on again, they count their minutes from the end of the plug's grace period.

Both stay in memory: a restart starts from an empty list. Every change is told to the listeners (the sensors), raises
or clears the Repairs issues when they are turned on, and fires an event once per change (shown in the logbook).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from . import excluded_devices, runs
from . import references as refs
from .conditions import changes, entities, holding
from .conflicts import Conflicts
from .settings import Settings

_LOGGER = logging.getLogger(__name__)

EVENT_FAILED: Final = f"{DOMAIN}_automation_failed"
EVENT_RECOVERED: Final = f"{DOMAIN}_automation_recovered"
EVENT_UNAVAILABLE: Final = f"{DOMAIN}_linked_unavailable"
EVENT_AVAILABLE: Final = f"{DOMAIN}_linked_available"
ISSUE_FAILED: Final = "automation_failed"
ISSUE_LINKED: Final = "linked_unavailable"

POLL_SECONDS: Final = 1.0
POLL_TIMES: Final = 60
REBUILD_EVERY: Final = timedelta(minutes=20)
UNAVAILABLE: Final = "unavailable"


def _key(entity_id: str, trigger: str) -> str:
    # An entity id has no colon: the automation's part of a key is found by its prefix
    return f"{entity_id}::{trigger}"


def _local(when: datetime) -> str:
    return dt_util.as_local(when).strftime("%Y-%m-%d %H:%M")


class AutomationTracker:
    """Failed automations (`failures`, by automation and trigger) and unavailable linked entities (`linked`)."""

    def __init__(
        self,
        hass: HomeAssistant,
        settings: Settings,
        powered: Callable[[], dict[str, dict[str, Any]]] | None = None,
        plugs: list[dict[str, Any]] | None = None,
    ) -> None:
        self.hass = hass
        self.conflicts = Conflicts()
        self.settings = settings
        # The devices powered off on purpose now (their plug off), and the plugs (powered.py)
        self._powered = powered or dict
        self._plugs = {p["switch"]: p for p in plugs or []}
        self.failures: dict[str, dict[str, Any]] = {}
        self.linked: dict[str, dict[str, Any]] = {}
        self._streaks: dict[str, int] = {}
        # Label → when its condition became met again (the grace starts then; nothing after a restart)
        self._met_since: dict[str, datetime] = {}
        self._map: dict[str, list[str]] = {}
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._listeners: list[Callable[[], None]] = []
        self._unsubs: list[CALLBACK_TYPE] = []
        self._watch: CALLBACK_TYPE | None = None
        self._toggles: CALLBACK_TYPE | None = None
        self._tasks: set[asyncio.Task[Any]] = set()
        self._told_failed: dict[str, str] = {}
        self._told_linked: set[str] = set()
        self.started = False

    # ----- what is shown -----

    def failed_automations(self) -> dict[str, dict[str, Any]]:
        """The failed automations, one each: the latest failure among its triggers.

        The failures are followed per trigger (a success of one trigger doesn't clear another's), but the sensor, the
        tab, the Repairs issues and the events count automations.
        """
        found: dict[str, dict[str, Any]] = {}
        for info in self.failures.values():
            if not (entity_id := info.get("entity_id")):
                continue
            kept = found.get(entity_id)
            if kept is None or str(info.get("last_error_time") or "") > str(kept.get("last_error_time") or ""):
                found[entity_id] = info
        return found

    def listed_linked(self) -> dict[str, dict[str, Any]]:
        """The unavailable linked entities to act on: those ignored are followed too, but counted nowhere."""
        ignored = self.settings.ignored_linked
        return {entity_id: info for entity_id, info in self.linked.items() if entity_id not in ignored}

    # ----- listeners -----

    @callback
    def async_ignored_changed(self) -> None:
        """An entity was ignored, or is no longer: the sensor, the Repairs issues and the events follow at once."""
        self._changed()

    @callback
    def async_add_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update)

        @callback
        def remove() -> None:
            if update in self._listeners:
                self._listeners.remove(update)

        return remove

    @callback
    def _changed(self) -> None:
        self._sync_issues()
        self._fire_events()
        for update in list(self._listeners):
            update()

    # ----- start and stop -----

    async def async_start(self) -> None:
        self.started = True
        self._unsubs.append(self.hass.bus.async_listen("call_service", self._command))
        self._unsubs.append(self.hass.bus.async_listen("automation_triggered", self._triggered))
        if watched := entities(self.settings.conditional):
            self._unsubs.append(async_track_state_change_event(self.hass, watched, self._condition_changed))
        if self._plugs:
            self._unsubs.append(async_track_state_change_event(self.hass, list(self._plugs), self._plug_changed))
        self._unsubs.append(self.hass.bus.async_listen("automation_reloaded", self._rebuild_soon))
        self._unsubs.append(self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._registry_updated))
        self._unsubs.append(async_track_time_interval(self.hass, self._rebuild_soon, REBUILD_EVERY))
        self._unsubs.append(async_at_started(self.hass, self._at_started))
        # The issues of a previous run (before a restart): replaced by what is found now
        self._sync_issues()

    @callback
    def async_stop(self) -> None:
        """Stops watching. The Repairs issues stay: a reload gives them back as they were found again."""
        self.started = False
        for unsub in (*self._unsubs, self._watch, self._toggles):
            if unsub is not None:
                unsub()
        self._unsubs.clear()
        self._watch = self._toggles = None
        for cancel in self._timers.values():
            cancel()
        self._timers.clear()
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()

    def _task(self, coro: Any) -> None:
        task = self.hass.async_create_background_task(coro, f"{DOMAIN} automations")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _at_started(self, _hass: HomeAssistant) -> None:
        await self.async_rebuild()

    # ----- what is left out -----

    def _labels(self, entity_id: str) -> set[str]:
        """The labels of an entity and of its device."""
        entry = er.async_get(self.hass).async_get(entity_id)
        if entry is None:
            return set()
        labels = set(entry.labels)
        if entry.device_id and (device := dr.async_get(self.hass).async_get(entry.device_id)) is not None:
            labels |= set(device.labels)
        return labels

    def _condition_states(self) -> dict[str, str | None]:
        found: dict[str, str | None] = {}
        for entity_id in entities(self.settings.conditional):
            if (state := self.hass.states.get(entity_id)) is not None:
                found[entity_id] = state.state
        return found

    def _held(self, entity_id: str, states: dict[str, str | None] | None = None, grace: bool = True) -> bool:
        """Carries a conditional label whose condition holds the monitoring back now."""
        rules = self.settings.conditional
        labels = self._labels(entity_id) & set(rules) if rules else set()
        if not labels:
            return False
        return bool(
            holding(
                labels,
                rules,
                states if states is not None else self._condition_states(),
                dt_util.utcnow(),
                self.settings.grace if grace else 0,
                self._met_since,
            )
        )

    def _left_out(self, entity_id: str, devices: set[str] | None = None) -> bool:
        """Left out by the settings: an excluded label, an ignored device or entity (pattern)."""
        if self.settings.excluded_labels and self._labels(entity_id) & self.settings.excluded_labels:
            return True
        if (matcher := self.settings.entity_matcher()) is not None and matcher(entity_id):
            return True
        devices = devices if devices is not None else excluded_devices(self.hass, self.settings.excluded_devices)
        if devices:
            entry = er.async_get(self.hass).async_get(entity_id)
            if entry is not None and entry.device_id in devices:
                return True
        return False

    # ----- failed automations -----

    @callback
    def _command(self, event: Event) -> None:
        data = event.data.get("service_data") or {}
        self.conflicts.command(event.context.id, event.data.get("service"), data.get("entity_id"), event.time_fired)

    @callback
    def _triggered(self, event: Event) -> None:
        entity_id = event.data.get("entity_id")
        if not isinstance(entity_id, str):
            return
        if self._left_out(entity_id) or entity_id in self.settings.not_failures or self._held(entity_id):
            return
        self.conflicts.start(event.context.id, entity_id)
        self._task(self._classify(entity_id, event.context.id))

    async def _classify(self, entity_id: str, context_id: str | None = None) -> None:
        trace = await self._ended_trace(entity_id, context_id)
        # The condition may have stopped being met while it ran
        if trace is None or self._held(entity_id):
            return
        key = _key(entity_id, runs.trigger_of(trace))
        failed = runs.failure(trace)
        if failed is None:
            self._streaks.pop(key, None)
            if self.failures.pop(key, None) is not None:
                self._changed()
            return
        step, error = failed
        if any(text in error for text in self.settings.ignored_errors):
            return
        streak = self._streaks.get(key, 0) + 1
        self._streaks[key] = streak
        if streak < self._streak_needed(entity_id):
            return
        entry = er.async_get(self.hass).async_get(entity_id)
        state = self.hass.states.get(entity_id)
        self.failures[key] = {
            "entity_id": entity_id,
            "name": state.name if state else entity_id,
            "unique_id": entry.unique_id if entry else None,
            "last_error_time": dt_util.now().isoformat(),
            "error_message": error,
            "error_step": step or "unknown",
            "consecutive_failures": streak,
        }
        self._changed()

    def _streak_needed(self, entity_id: str) -> int:
        """The failures in a row needed: the highest count of the entities the automation uses directly."""
        overrides = self.settings.overrides
        if overrides:
            from homeassistant.components.automation import entities_in_automation

            found = [overrides[e] for e in entities_in_automation(self.hass, entity_id) if e in overrides]
            if found:
                return max(found)
        return self.settings.streak

    async def _ended_trace(self, entity_id: str, context_id: str | None = None) -> dict[str, Any] | None:
        for _ in range(POLL_TIMES):
            trace = self._last_trace(entity_id, context_id)
            if trace is not None and trace.get("state") == "stopped":
                return trace
            await asyncio.sleep(POLL_SECONDS)
        _LOGGER.debug("The run of %s did not end within %s s: not classified", entity_id, POLL_TIMES)
        return None

    def _last_trace(self, entity_id: str, context_id: str | None = None) -> dict[str, Any] | None:
        """The extended trace of the run started under `context_id` (the automation's last run when none is given).

        Home Assistant keeps its traces by the automation's id."""
        try:
            from homeassistant.components.trace.const import DATA_TRACE

            entry = er.async_get(self.hass).async_get(entity_id)
            if entry is None or entry.unique_id is None:
                return None
            stored = self.hass.data.get(DATA_TRACE, {}).get(f"automation.{entry.unique_id}")
            last = runs.run_of(stored, context_id) if context_id else runs.latest_run(stored)
            return last.as_extended_dict() if last is not None else None
        except Exception:  # noqa: BLE001 - a change in Home Assistant's traces must not break anything else
            _LOGGER.warning("Could not read the trace of %s: its run is not classified", entity_id, exc_info=True)
            return None

    @callback
    def reset(self, entity_id: str | None = None) -> None:
        """Clear the failures of an automation (all its triggers), or all of them, with their counts in a row."""
        if entity_id:
            prefix = _key(entity_id, "")
            for store in (self.failures, self._streaks):
                for key in [k for k in store if k.startswith(prefix)]:
                    store.pop(key, None)
        else:
            self.failures.clear()
            self._streaks.clear()
        self._changed()

    @callback
    def _condition_changed(self, event: Event) -> None:
        old, new = event.data.get("old_state"), event.data.get("new_state")
        now_met, now_unmet = changes(
            self.settings.conditional,
            event.data.get("entity_id", ""),
            getattr(old, "state", None),
            getattr(new, "state", None),
        )
        if not now_met and not now_unmet:
            return
        now = dt_util.utcnow()
        for label in now_met:
            self._met_since[label] = now
        for label in now_unmet:
            self._met_since.pop(label, None)
        # A failure caused by the condition changing (the plug turned off as everyone leaves) is not kept
        automations = {i["entity_id"] for i in self.failures.values()} | {k.split("::", 1)[0] for k in self._streaks}
        held = {entity_id for entity_id in automations if self._held(entity_id)}
        if held:
            prefixes = tuple(_key(e, "") for e in held)
            for key in [k for k in self._streaks if k.startswith(prefixes)]:
                self._streaks.pop(key, None)
            dropped = [k for k in self.failures if k.startswith(prefixes)]
            for key in dropped:
                self.failures.pop(key, None)
            if dropped:
                self._changed()
        # The linked entities: watched or not from now on
        self._task(self.async_rebuild(resumed_at=now if now_met else None))

    # ----- unavailable linked entities -----

    @callback
    def _rebuild_soon(self, _event: Any = None) -> None:
        self._task(self.async_rebuild())

    @callback
    def _registry_updated(self, event: Event) -> None:
        if str(event.data.get("entity_id", "")).startswith(tuple(f"{d}." for d in refs.SOURCE_DOMAINS)):
            self._rebuild_soon()

    def _sources(self, states: dict[str, str | None], devices: set[str]) -> dict[str, set[str]]:
        found: dict[str, set[str]] = {}
        for domain in refs.SOURCE_DOMAINS:
            for entity_id in self.hass.states.async_entity_ids(domain):
                if domain == "automation":
                    if entity_id in self.settings.not_sources:
                        continue
                    if (
                        self.settings.skip_off
                        and (s := self.hass.states.get(entity_id)) is not None
                        and s.state == "off"
                    ):
                        continue
                if self._left_out(entity_id, devices) or self._held(entity_id, states, grace=False):
                    continue
                if (used := refs.safe_used_by(self.hass, entity_id)) is not None:
                    found[entity_id] = used
        return found

    async def async_rebuild(self, resumed_at: datetime | None = None) -> None:
        """Build the map again, watch the entities in it, list those already unavailable long enough.

        `resumed_at`: a condition was met again; an entity back in the map counts its minutes from then, not from
        when it became unavailable (a device behind a plug turned off for hours needs its time to come back).
        """
        if not self.started:
            return
        states = self._condition_states()
        # The devices excluded in the settings, and those powered off on purpose now
        devices = excluded_devices(self.hass, self.settings.excluded_devices) | set(self._powered())
        sources = self._sources(states, devices)
        used = {entity_id for found in sources.values() for entity_id in found}
        ignored = {e for e in used if self._left_out(e, devices) or self._held(e, states, grace=False)}
        new_map = refs.invert(sources, ignored)
        before, after = set(self._map), set(new_map)
        self._map = new_map
        changed = False

        if self._toggles is not None:
            self._toggles()
            self._toggles = None
        if self.settings.skip_off and (automations := self.hass.states.async_entity_ids("automation")):
            self._toggles = async_track_state_change_event(self.hass, list(automations), self._toggled)

        for entity_id in before - after:
            self._cancel(entity_id)
            changed |= self.linked.pop(entity_id, None) is not None
        for entity_id in before & after:
            if entity_id in self.linked:
                self.linked[entity_id]["referenced_by"] = new_map[entity_id]
                self.linked[entity_id]["referenced_by_details"] = [self._source(s) for s in new_map[entity_id]]

        if self._watch is not None:
            self._watch()
            self._watch = None
        if after:
            self._watch = async_track_state_change_event(self.hass, list(after), self._state_changed)

        for entity_id in after - before:
            state = self.hass.states.get(entity_id)
            if state is not None and state.state == UNAVAILABLE:
                since = state.last_changed
                if resumed_at is not None and resumed_at > since:
                    since = resumed_at
                changed |= self._schedule(entity_id, since)
        if changed:
            self._changed()

    @callback
    def _plug_changed(self, event: Event) -> None:
        """A plug switched off: its devices' entities leave the map now. Switched on: they come back once its grace
        period is over, counting their minutes from then."""
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if getattr(old, "state", None) == getattr(new, "state", None):
            return
        plug = self._plugs.get(event.data.get("entity_id", ""))
        if getattr(new, "state", None) == "on" and plug and plug.get("grace"):

            @callback
            def _over(_now: datetime) -> None:
                self._task(self.async_rebuild(resumed_at=dt_util.utcnow()))

            self._unsubs.append(async_call_later(self.hass, timedelta(minutes=plug["grace"], seconds=1), _over))
            return
        self._task(self.async_rebuild(resumed_at=dt_util.utcnow() if getattr(new, "state", None) == "on" else None))

    @callback
    def _toggled(self, event: Event) -> None:
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if getattr(old, "state", None) != getattr(new, "state", None):
            self._rebuild_soon()

    @callback
    def _state_changed(self, event: Event) -> None:
        entity_id = event.data["entity_id"]
        old, new = (
            getattr(event.data.get("old_state"), "state", None),
            getattr(event.data.get("new_state"), "state", None),
        )
        # An attribute changing is no transition: the minutes are not counted again
        if old == new:
            return
        if new == UNAVAILABLE:
            if self._schedule(entity_id, event.data["new_state"].last_changed):
                self._changed()
        elif old == UNAVAILABLE:
            self._cancel(entity_id)
            if self.linked.pop(entity_id, None) is not None:
                self._changed()

    def _schedule(self, entity_id: str, since: datetime) -> bool:
        """List the entity now when its minutes are up (True), else when they are."""
        self._cancel(entity_id)
        left = timedelta(minutes=self.settings.unavailable_minutes) - (dt_util.utcnow() - since)
        if left.total_seconds() <= 0:
            self._list(entity_id, since)
            return True

        @callback
        def _due(_now: datetime) -> None:
            self._timers.pop(entity_id, None)
            self._list(entity_id, since)
            self._changed()

        self._timers[entity_id] = async_call_later(self.hass, left, _due)
        return False

    def _list(self, entity_id: str, since: datetime) -> None:
        state = self.hass.states.get(entity_id)
        entry = er.async_get(self.hass).async_get(entity_id)
        sources = self._map.get(entity_id, [])
        self.linked[entity_id] = {
            "entity_id": entity_id,
            "name": state.name if state else entity_id,
            "state": state.state if state else UNAVAILABLE,
            "device_id": entry.device_id if entry else None,
            "unavailable_since": since.isoformat(),
            "referenced_by": sources,
            "referenced_by_details": [self._source(s) for s in sources],
        }

    def _source(self, entity_id: str) -> dict[str, Any]:
        state = self.hass.states.get(entity_id)
        entry = er.async_get(self.hass).async_get(entity_id)
        return {
            "entity_id": entity_id,
            "name": state.name if state else entity_id,
            "unique_id": entry.unique_id if entry else None,
            "domain": entity_id.split(".", 1)[0],
        }

    def _cancel(self, entity_id: str) -> None:
        if (cancel := self._timers.pop(entity_id, None)) is not None:
            cancel()

    # ----- Repairs issues and events -----

    def _sync_issues(self) -> None:
        try:
            wanted: dict[str, tuple[str, dict[str, str]]] = {}
            if self.settings.repairs_failed:
                for entity_id, info in self.failed_automations().items():
                    wanted[f"{ISSUE_FAILED}:{entity_id}"] = (ISSUE_FAILED, self._failed_placeholders(info))
            if self.settings.repairs_linked:
                for entity_id, info in self.listed_linked().items():
                    wanted[f"{ISSUE_LINKED}:{entity_id}"] = (ISSUE_LINKED, self._linked_placeholders(info))
            registry = ir.async_get(self.hass)
            for domain, issue_id in list(registry.issues):
                if (
                    domain == DOMAIN
                    and issue_id.startswith((f"{ISSUE_FAILED}:", f"{ISSUE_LINKED}:"))
                    and issue_id not in wanted
                ):
                    ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            for issue_id, (key, placeholders) in wanted.items():
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    issue_id,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key=key,
                    translation_placeholders=placeholders,
                )
        except Exception:  # noqa: BLE001 - an issue that can't be written must not stop the monitoring
            _LOGGER.exception("Could not update the Repairs issues of the automations")

    @staticmethod
    def _failed_placeholders(info: dict[str, Any]) -> dict[str, str]:
        unique = info.get("unique_id")
        name = str(info.get("name") or info["entity_id"])
        link = f"[**{name}**](/config/automation/edit/{unique})" if unique else f"**{name}**"
        when = dt_util.parse_datetime(str(info.get("last_error_time") or ""))
        return {
            "editor_link": link,
            "name": name,
            "error_message": str(info.get("error_message") or ""),
            "error_step": str(info.get("error_step") or "unknown"),
            "last_error_time": _local(when) if when else str(info.get("last_error_time") or ""),
        }

    @staticmethod
    def _linked_placeholders(info: dict[str, Any]) -> dict[str, str]:
        name = str(info.get("name") or info["entity_id"])
        device = info.get("device_id")
        link = (
            f"[**{name}**](/config/devices/device/{device})"
            if device
            else f"[**{name}**](/config/entities/entity/{info['entity_id']})"
        )
        sources = []
        for source in info.get("referenced_by_details") or []:
            if source.get("domain") in refs.SOURCE_DOMAINS and source.get("unique_id"):
                sources.append(f"[{source['name']}](/config/{source['domain']}/edit/{source['unique_id']})")
            else:
                sources.append(str(source.get("name") or source.get("entity_id")))
        when = dt_util.parse_datetime(str(info.get("unavailable_since") or ""))
        return {
            "entity_link": link,
            "entity_id": info["entity_id"],
            "name": name,
            "unavailable_since": _local(when) if when else str(info.get("unavailable_since") or ""),
            "used_by": ", ".join(sources) or "-",
        }

    def _fire_events(self) -> None:
        """One event when an automation is listed or cleared, when an entity is listed or comes back."""
        failed = self.failed_automations()
        current = {entity_id: entity_id for entity_id in failed}
        for key in current.keys() - self._told_failed.keys():
            info = failed[key]
            self.hass.bus.async_fire(
                EVENT_FAILED,
                {
                    "entity_id": info["entity_id"],
                    "name": info["name"],
                    "error_message": info["error_message"],
                    "error_step": info["error_step"],
                },
            )
        for key in self._told_failed.keys() - current.keys():
            entity_id = self._told_failed[key]
            state = self.hass.states.get(entity_id)
            self.hass.bus.async_fire(
                EVENT_RECOVERED, {"entity_id": entity_id, "name": state.name if state else entity_id}
            )
        self._told_failed = current
        now = set(self.listed_linked())
        for entity_id in now - self._told_linked:
            self.hass.bus.async_fire(
                EVENT_UNAVAILABLE, {"entity_id": entity_id, "name": self.linked[entity_id]["name"]}
            )
        for entity_id in self._told_linked - now:
            if entity_id in self.linked:
                continue  # Ignored: still unavailable
            state = self.hass.states.get(entity_id)
            self.hass.bus.async_fire(
                EVENT_AVAILABLE, {"entity_id": entity_id, "name": state.name if state else entity_id}
            )
        self._told_linked = now


@callback
def async_clear_issues(hass: HomeAssistant) -> None:
    """The module is turned off or System Hub removed: its automations issues go."""
    registry = ir.async_get(hass)
    for domain, issue_id in list(registry.issues):
        if domain == DOMAIN and issue_id.startswith((f"{ISSUE_FAILED}:", f"{ISSUE_LINKED}:")):
            ir.async_delete_issue(hass, DOMAIN, issue_id)

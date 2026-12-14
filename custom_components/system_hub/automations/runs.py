"""How an automation run ended, read from its trace: a real failure or an end that was meant.

No Home Assistant import, so it can be tested on its own. Read from the extended trace of a run (as_extended_dict):

- "error" and "disallowed_recursion_detected": a failure.
- "aborted": a `condition` action not met (Home Assistant clears the step's error) or a `stop` with `error: true` and
  the other aborts (the step keeps its error): a failure only when the last step has an error.
- "finished": a success, unless a step with `continue_on_error: true` swallowed an error on its way (that step keeps
  its error).
- "cancelled", "failed_single", "failed_max_runs", "failed_conditions": the automation's mode or its conditions, not a
  failure. Any other value (a newer Home Assistant): not a failure, rather than a false alarm.

A run is also told apart by the trigger that started it, so that an automation with several triggers keeps one state
per trigger: a success on one doesn't clear the failure of another.
"""

from __future__ import annotations

from typing import Any, Final

FAILED: Final = frozenset({"error", "disallowed_recursion_detected"})
NOT_FAILED: Final = frozenset({"cancelled", "failed_single", "failed_max_runs", "failed_conditions"})
ABORTED: Final = "aborted"
FINISHED: Final = "finished"
# The runs not started by one of the automation's triggers (Run actions, automation.trigger…) share this slot.
MANUAL: Final = "manual"


def _steps(trace: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    steps = trace.get("trace")
    return steps if isinstance(steps, dict) else {}


def step_error(trace: dict[str, Any], path: str | None) -> Any:
    """The error kept on the last pass of a step, or None."""
    passes = _steps(trace).get(path or "") or []
    last = passes[-1] if passes and isinstance(passes[-1], dict) else {}
    return last.get("error")


def swallowed_step(trace: dict[str, Any]) -> str | None:
    """The first step (in the order they ran) that kept an error although the run went on."""
    for path, passes in _steps(trace).items():
        if passes and isinstance(passes[-1], dict) and passes[-1].get("error") is not None:
            return path
    return None


def failure(trace: dict[str, Any]) -> tuple[str | None, str] | None:
    """(failed step, error) when the run failed, None when it didn't."""
    execution = trace.get("script_execution")
    last = trace.get("last_step")
    if execution in NOT_FAILED:
        return None
    if execution in FAILED or (execution == ABORTED and step_error(trace, last) is not None):
        return last, error_text(trace, last)
    if execution == FINISHED and (path := swallowed_step(trace)) is not None:
        return path, error_text(trace, path)
    return None


def error_text(trace: dict[str, Any], path: str | None) -> str:
    """The error of the run, else the one of its step, else where it stopped."""
    if error := trace.get("error"):
        return str(error)
    if error := step_error(trace, path):
        return str(error)
    return f"Aborted at step: {path or 'unknown'}"


def trigger_of(trace: dict[str, Any]) -> str:
    """The trigger that started the run: its id (its position when it has none set), else MANUAL."""
    steps = _steps(trace)
    path = next((p for p in steps if p == "trigger" or p.startswith("trigger/")), None)
    for item in steps.get(path or "", []):
        variables = item.get("changed_variables") if isinstance(item, dict) else None
        trigger = variables.get("trigger") if isinstance(variables, dict) else None
        if isinstance(trigger, dict) and trigger.get("id") is not None:
            return str(trigger["id"])
    return MANUAL


def latest_run(stored: Any) -> Any | None:
    """The last trace of an actual run among an automation's stored traces (those never triggered left out).

    The storage changed over the versions: a dict of runs, newest last; then trace buckets whose all_traces() gives the
    runs, then those not triggered.
    """
    if stored is None:
        return None
    traces = stored.all_traces() if hasattr(stored, "all_traces") else stored.values()
    last = None
    for trace in traces:
        if not getattr(trace, "not_triggered", False):
            last = trace
    return last


def run_of(stored: Any, context_id: str | None) -> Any | None:
    """The trace of the run started under this context (the `automation_triggered` event's), else None.

    Several runs can be kept at once (a mode `parallel` or `queued`, an automation started again quickly): the run to
    classify is the one the event told of, not the latest.
    """
    if stored is None or not context_id:
        return None
    traces = stored.all_traces() if hasattr(stored, "all_traces") else stored.values()
    for trace in traces:
        context = getattr(trace, "context", None)
        if getattr(context, "id", None) == context_id:
            return trace
    return None

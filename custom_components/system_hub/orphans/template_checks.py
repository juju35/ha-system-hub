"""Static checks for literal Jinja references. Never render user templates."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from jinja2 import Environment, TemplateError, meta, nodes

CONTEXT = {
    "trigger",
    "this",
    "context",
    "repeat",
    "wait",
    "wait_template",
    "value",
    "value_json",
    "now",
    "event",
    "entity_id",
    "state",
    "attributes",
    "user",
    "result",
    "conversation_id",
}
LIMITED = {
    "states",
    "state_attr",
    "is_state",
    "is_state_attr",
    "has_value",
    "expand",
    "device_attr",
    "area_entities",
    "now",
    "utcnow",
    "today_at",
}


def _literal(value: nodes.Node) -> str | None:
    return value.value if isinstance(value, nodes.Const) and isinstance(value.value, str) else None


_ORDER = {"gt", "gteq", "lt", "lteq"}


def _state_of(node: nodes.Node) -> str | None:
    """`states('sensor.x')` or `states.sensor.x.state`, unfiltered: the state as text, by its entity."""
    if isinstance(node, nodes.Call) and isinstance(node.node, nodes.Name) and node.node.name == "states" and node.args:
        return _literal(node.args[0])
    if (
        isinstance(node, nodes.Getattr)
        and node.attr == "state"
        and isinstance(node.node, nodes.Getattr)
        and isinstance(node.node.node, nodes.Getattr)
        and isinstance(node.node.node.node, nodes.Name)
        and node.node.node.node.name == "states"
    ):
        return f"{node.node.node.attr}.{node.node.attr}"
    return None


def _number(node: nodes.Node) -> bool:
    return isinstance(node, nodes.Const) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool)


def _text_compares(tree: nodes.Node) -> Iterator[str]:
    """A state (text) ordered against a number with no float/int filter: Jinja stops on it, the template fails."""
    for compare in tree.find_all(nodes.Compare):
        left = compare.expr
        for op in compare.ops:
            if op.op in _ORDER:
                for side, other in ((left, op.expr), (op.expr, left)):
                    if (entity := _state_of(side)) and _number(other):
                        yield entity
            left = op.expr


def _show(node: nodes.Node) -> str:
    """A short reading of an expression for a finding (`states('light.a')`, `trigger.to_state.state | int`)."""
    if isinstance(node, nodes.Name):
        return node.name
    if isinstance(node, nodes.Const):
        return repr(node.value)
    if isinstance(node, nodes.Getattr):
        return f"{_show(node.node)}.{node.attr}"
    if isinstance(node, nodes.Filter):
        return f"{_show(node.node)} | {node.name}" if node.node is not None else node.name
    if isinstance(node, nodes.Call):
        return f"{_show(node.node)}({', '.join(_show(a) for a in node.args)})"
    return "…"


def _equals(node: nodes.Node) -> tuple[str, str, Any] | None:
    """`X == 'a'` or `is_state('x', 'a')`: what is tested (as parsed, and as shown) and the one value it must have."""
    if isinstance(node, nodes.Compare) and len(node.ops) == 1 and node.ops[0].op == "eq":
        for side, other in ((node.expr, node.ops[0].expr), (node.ops[0].expr, node.expr)):
            if isinstance(other, nodes.Const) and not isinstance(side, nodes.Const):
                if entity := _state_of(side):
                    return f"states({entity!r})", f"states({entity!r})", other.value
                return repr(side), _show(side), other.value
    if (
        isinstance(node, nodes.Call)
        and isinstance(node.node, nodes.Name)
        and node.node.name == "is_state"
        and len(node.args) == 2
        and (entity := _literal(node.args[0]))
        and isinstance(node.args[1], nodes.Const)
        and isinstance(node.args[1].value, str)
    ):
        return f"states({entity!r})", f"states({entity!r})", node.args[1].value
    return None


def _terms(node: nodes.Node) -> list[nodes.Node]:
    return [*_terms(node.left), *_terms(node.right)] if isinstance(node, nodes.And) else [node]


def _impossible(tree: nodes.Node) -> Iterator[str]:
    """`a == 1 and a == 2`, `is_state('x', 'on') and is_state('x', 'off')`: never true, whatever the states."""
    for node in tree.find_all(nodes.And):
        seen: dict[str, Any] = {}
        for term in _terms(node):
            if (found := _equals(term)) is None:
                continue
            key, label, value = found
            if key in seen and seen[key] != value:
                yield f"{label} = {seen[key]!r} and {value!r}"
                break
            seen.setdefault(key, value)


def inspect_template(
    env: Environment, text: str, variables: set[str], limited: bool, condition: bool
) -> Iterator[tuple[str, str]]:
    """Inspect syntax and static arguments, skipping computed targets and declared local names."""
    try:
        tree = env.parse(text)
    except TemplateError as err:
        yield "syntax", f"Jinja · L{err.lineno}"
        return
    for node in tree.find_all(nodes.Filter):
        if node.name not in env.filters:
            yield "function", node.name
    try:
        missing = meta.find_undeclared_variables(tree) - variables - CONTEXT - set(env.globals)
    except TemplateError:
        missing = set()
    for call in tree.find_all(nodes.Call):
        if not isinstance(call.node, nodes.Name):
            continue
        name = call.node.name
        if name in missing:
            yield "function", name
            missing.discard(name)
        if limited and name in LIMITED:
            yield "limited", name
        if not call.args or name not in {"states", "state_attr", "is_state", "is_state_attr", "has_value"}:
            continue
        entity = _literal(call.args[0])
        if entity:
            yield "entity", entity
            if len(call.args) > 1 and (arg := _literal(call.args[1])):
                if name in {"state_attr", "is_state_attr"}:
                    yield "attribute", f"{entity} · {arg}"
                elif name == "is_state":
                    yield "state", f"{entity} · {arg}"
    for node in tree.find_all(nodes.Getattr):
        if (
            isinstance(node.node, nodes.Getattr)
            and isinstance(node.node.node, nodes.Name)
            and node.node.node.name == "states"
        ):
            yield "entity", f"{node.node.attr}.{node.attr}"
    for name in sorted(missing):
        yield "variable", name
    for entity in dict.fromkeys(_text_compares(tree)):
        yield "text_compare", entity
    for what in dict.fromkeys(_impossible(tree)):
        yield "never", what
    # Only a single literal output can be proven false without evaluating user code.
    if condition and len(tree.body) == 1 and isinstance(tree.body[0], nodes.Output):
        expressions = [n for n in tree.body[0].nodes if not isinstance(n, nodes.TemplateData) or n.data.strip()]
        if len(expressions) == 1:
            expr = expressions[0]
            if isinstance(expr, nodes.Const) and expr.value in (False, None, "false", "False", ""):
                yield "never", "false"
            if isinstance(expr, nodes.Compare) and len(expr.ops) == 1:
                op = expr.ops[0]
                if (
                    isinstance(expr.expr, nodes.Const)
                    and isinstance(op.expr, nodes.Const)
                    and op.op in {"eq", "ne"}
                    and (expr.expr.value == op.expr.value) != (op.op == "eq")
                ):
                    yield "never", "false"


def template_inputs(config: Any) -> Iterator[tuple[str, bool, bool]]:
    """Carry the restricted context of trigger variables into their nested values."""
    stack = [(config, False, False)]
    seen: set[int] = set()
    while stack:
        node, limited, condition = stack.pop()
        if isinstance(node, (dict, list)):
            if id(node) in seen:
                continue
            seen.add(id(node))
        if isinstance(node, dict):
            for key, value in node.items():
                stack.append(
                    (
                        value,
                        limited
                        or key == "trigger_variables"
                        or (key in {"topic", "payload"} and node.get("trigger", node.get("platform")) == "mqtt"),
                        key in {"conditions", "condition"}
                        or (key == "value_template" and node.get("condition") == "template"),
                    )
                )
        elif isinstance(node, list):
            stack.extend((v, limited, condition) for v in node)
        elif isinstance(node, str) and ("{{" in node or "{%" in node):
            yield node, limited, condition

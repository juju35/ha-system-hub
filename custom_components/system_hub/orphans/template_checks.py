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

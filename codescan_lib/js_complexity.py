"""Count the paths through a JavaScript or TypeScript function, by the rules complexity.py follows for Python."""
from tree_sitter import Node

from .complexity import SET_COMPLEXITY
from .constants import (
    JS_BINARY,
    JS_BLOCKS,
    JS_BODY_FIELD,
    JS_BRANCHES,
    JS_ELSE,
    JS_IF,
    JS_LOGICAL_OPERATORS,
    JS_OPERATOR_FIELD,
    JS_PARAMETERS_FIELD,
)
from .graph_batch import LINKS, GraphBatch
from .js_syntax import is_definition, text


def branch_points(node: Node) -> int:
    """Number of extra paths this node adds to the function (0 for a node that is no branch)."""
    if node.type == JS_BINARY:
        return int(text(node.child_by_field_name(JS_OPERATOR_FIELD)) in JS_LOGICAL_OPERATORS)
    return int(node.type in JS_BRANCHES)


def measure(*parts: Node | None) -> tuple[int, int]:
    """(branch points, deepest block level) of parts of a function; anonymous functions in them count, named ones not."""
    branches = deepest = 0
    stack = [(part, 0) for part in parts if part is not None]
    while stack:
        node, depth = stack.pop()
        # An `else if` is the `if` of an `else`: same level as the first `if`, as Python's `elif`
        is_else_if = node.type == JS_IF and node.parent is not None and node.parent.type == JS_ELSE
        level = depth + 1 if node.type in JS_BLOCKS and not is_else_if else depth
        branches, deepest = branches + branch_points(node), max(deepest, level)
        stack += [(child, level) for child in node.named_children if not is_definition(child)]
    return branches, deepest


def mark_js_complexity(batch: GraphBatch, node: Node, name: str, line: int) -> None:
    """Queue `complexity` (1 + branch points) and `max_nesting` for a function's own parameters and body.

    The parameters count because JavaScript evaluates their defaults on every call, inside the function;
    Python evaluates them once, where the `def` runs, and complexity.py counts them there.
    """
    fields = (JS_PARAMETERS_FIELD, JS_BODY_FIELD)
    branches, deepest = measure(*(node.child_by_field_name(field) for field in fields))
    batch.add(LINKS, SET_COMPLEXITY, name=name, line=line, complexity=1 + branches, max_nesting=deepest)

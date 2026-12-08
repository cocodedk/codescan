"""Write what one JavaScript or TypeScript file defines: its named classes and functions, in Python's shapes."""
from typing import Any

from tree_sitter import Node

from .call_targets import NOT_NESTED
from .constants import JS_CLASS_DECLARATIONS, JS_FUNCTIONS
from .definition_writes import DefinitionWriter, Span
from .js_complexity import mark_js_complexity
from .js_syntax import class_name, function_name, parse
from .languages import grammar_of


def span(node: Node) -> Span:
    """(first line, last line, length in lines) of a node; tree-sitter counts rows from 0."""
    line, end_line = node.start_point.row + 1, node.end_point.row + 1
    return line, end_line, end_line - line + 1


def queue_definitions(root: Node, writer: DefinitionWriter) -> None:
    """Queue every named class and function under `root`, each function with the named one around it as parent.

    The walk keeps its own stack, so deeply nested code cannot exhaust Python's recursion limit.
    """
    stack: list[tuple[Node, int, bool]] = [(root, NOT_NESTED, False)]  # node, parent_line, inside a function/class
    while stack:
        node, parent_line, nested = stack.pop()
        where, inner_line = span(node), parent_line
        name, owner = function_name(node) if node.type in JS_FUNCTIONS else ("", "")
        if class_name(node):
            writer.add_class(class_name(node), where, where[0], nested=nested, plain=True)
        elif name:
            full_name = writer.add_function(name, owner, where, where[0], parent_line)
            mark_js_complexity(writer.batch, node, full_name, where[0])
            inner_line = where[0]
        inside = nested or node.type in (*JS_CLASS_DECLARATIONS, *JS_FUNCTIONS)
        stack += [(child, inner_line, inside) for child in node.named_children]


def analyze_js(file_path: str, session: Any, writer: DefinitionWriter) -> None:
    """Parse a JavaScript or TypeScript file and write its classes and functions to the graph."""
    with open(file_path, "rb") as source:
        tree = parse(source.read(), grammar_of(file_path))
    queue_definitions(tree.root_node, writer)
    writer.batch.flush(session)

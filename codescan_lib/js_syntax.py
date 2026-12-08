"""Read JavaScript and TypeScript with tree-sitter, and tell which classes and functions are definitions.

A definition is a node of its own in the graph: a named class declaration, or a function with a name. Every
other function (a callback, an IIFE, an object-literal method) belongs to the named function around it.
"""
from collections.abc import Callable
from functools import cache

import tree_sitter_javascript
import tree_sitter_typescript
from tree_sitter import Language, Node, Parser, Tree

from .constants import (
    GRAMMAR_JAVASCRIPT,
    GRAMMAR_TSX,
    GRAMMAR_TYPESCRIPT,
    JS_ARROW,
    JS_CLASS_BODY,
    JS_CLASS_DECLARATIONS,
    JS_CLASS_FIELDS,
    JS_DEFAULT_KEYWORD,
    JS_DEFAULT_NAME,
    JS_EXPORT,
    JS_FUNCTION_DECLARATIONS,
    JS_FUNCTIONS,
    JS_IDENTIFIER,
    JS_METHOD,
    JS_NAME_FIELD,
    JS_PROPERTY_FIELD,
    JS_VARIABLE,
)

GRAMMARS: dict[str, Callable[[], object]] = {
    GRAMMAR_JAVASCRIPT: tree_sitter_javascript.language,
    GRAMMAR_TYPESCRIPT: tree_sitter_typescript.language_typescript,
    GRAMMAR_TSX: tree_sitter_typescript.language_tsx,
}


@cache
def parser(grammar: str) -> Parser:
    """The parser for one grammar, built once."""
    return Parser(Language(GRAMMARS[grammar]()))


def parse(source: bytes, grammar: str) -> Tree:
    """The syntax tree of a source; a syntax error becomes an error node and the rest still parses."""
    return parser(grammar).parse(source)


def text(node: Node | None) -> str:
    """The source text of a node, "" for none."""
    return node.text.decode("utf-8", "replace") if node is not None and node.text else ""


def name_of(node: Node) -> str:
    """The text of a node's `name` field."""
    return text(node.child_by_field_name(JS_NAME_FIELD))


def class_name(node: Node | None) -> str:
    """The name of a class declaration, "" for any other node (a class expression included)."""
    return name_of(node) if node is not None and node.type in JS_CLASS_DECLARATIONS else ""


def member_name(member: Node, name: Node | None) -> tuple[str, str]:
    """(name, class) of a method or class field; both "" unless it is declared in a named class."""
    body = member.parent
    owner = class_name(body.parent) if body is not None and body.type == JS_CLASS_BODY else ""
    return (text(name), owner) if owner else ("", "")


def function_name(node: Node) -> tuple[str, str]:
    """(name, owning class) of a function node: "" as name for an anonymous function, "" as class for none."""
    if node.type in JS_FUNCTION_DECLARATIONS:
        return name_of(node), ""
    if node.type == JS_METHOD:
        return member_name(node, node.child_by_field_name(JS_NAME_FIELD))
    holder = node.parent or node  # a function value is named by what holds it
    if holder.type == JS_VARIABLE:  # `const a = () => {}`; a destructuring pattern names nothing
        target = holder.child_by_field_name(JS_NAME_FIELD)
        return (text(target) if target is not None and target.type == JS_IDENTIFIER else ""), ""
    if holder.type == JS_EXPORT:  # `export default () => {}`; TypeScript's `export = () => {}` names nothing
        is_default = any(child.type == JS_DEFAULT_KEYWORD for child in holder.children)
        return (JS_DEFAULT_NAME if is_default else ""), ""
    if holder.type in JS_CLASS_FIELDS and node.type == JS_ARROW:  # `handle = () => {}` in a class body
        field = holder.child_by_field_name(JS_PROPERTY_FIELD) or holder.child_by_field_name(JS_NAME_FIELD)
        return member_name(holder, field)
    return "", ""


def is_definition(node: Node) -> bool:
    """True for a named class declaration or a named function: a node of its own in the graph."""
    return bool(class_name(node)) or (node.type in JS_FUNCTIONS and bool(function_name(node)[0]))

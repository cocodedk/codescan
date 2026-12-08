"""
Blast radius MCP tool: what can reach changed lines through calls, and the tests that exercise it.

The walk runs here, one query per step back along the calls, so it stops at cycles and knows when
`max_depth` cut it short.
"""
from typing import Any

from ..constants import (
    BLAST_RADIUS_LIMIT,
    BLAST_RADIUS_MAX_DEPTH,
    FOUND_BY_CHANGED,
    INIT_METHOD,
    KIND_FUNCTION,
    KIND_MODULE,
    TEST_METHOD_CALL,
)
from .base import mcp, q

Row = dict[str, Any]

# The functions and classes defined in the changed files, each with the class that holds it, if any
DEFINITIONS = """
    MATCH (n:Function|Class) WHERE n.file IN $files AND coalesce(n.is_reference, false) = false
    OPTIONAL MATCH (owner:Class)-[:CONTAINS]->(n)
    RETURN elementId(n) AS id, elementId(owner) AS owner, n.name AS name, n.file AS file, n.line AS line,
           coalesce(n.start_line, n.line) AS start_line, n.end_line AS end_line,
           n:Class AS is_class, n:Test AS is_test, false AS is_module
"""
# The functions and files (module-level code) that call or build any of the given nodes
CALLERS = """
    MATCH (caller)-[:CALLS|INSTANTIATES]->(n)
    WHERE elementId(n) IN $ids AND (caller:File OR caller.is_reference = false)
    RETURN DISTINCT elementId(caller) AS id, coalesce(caller.name, caller.path) AS name,
           coalesce(caller.file, caller.path) AS file, coalesce(caller.line, 0) AS line,
           caller:File AS is_module, (caller:Test OR caller:TestFile) AS is_test, false AS is_class
"""
# The test functions a TESTS edge links to any of the given functions
TESTED_BY = """
    MATCH (t:TestFunction)-[e:TESTS]->(f) WHERE elementId(f) IN $ids
    RETURN elementId(t) AS id, elementId(f) AS target, e.method AS found_by,
           t.name AS name, t.file AS file, t.line AS line
"""
# How many unresolved calls use each simple name
POSSIBLE_CALLERS = """
    UNWIND $names AS name
    OPTIONAL MATCH ()-[r:CALLS]->(:ReferenceFunction {name: name})
    RETURN name, count(r) AS possible_callers
"""


def _simple(name: str) -> str:
    return name.rpartition(".")[2]


def _overlaps(row: Row, change: Row) -> bool:
    return (row["file"] == change["file"]
            and row["start_line"] <= change["end_line"] and row["end_line"] >= change["start_line"])


def _class_hit(cls: Row, functions: list[Row]) -> bool:
    """A range hits a class when it hits none of the class's methods, or hits its `__init__`."""
    methods = [_simple(f["name"]) for f in functions if f["owner"] == cls["id"]]
    return not methods or INIT_METHOD in methods


def _hits(change: Row, definitions: list[Row]) -> list[Row]:
    """The functions a range overlaps, and the classes it hits."""
    spans = [row for row in definitions if _overlaps(row, change)]
    functions = [row for row in spans if not row["is_class"]]
    return functions + [row for row in spans if row["is_class"] and _class_hit(row, functions)]


def _walk(start: dict[str, Row], max_depth: int) -> tuple[dict[str, Row], bool]:
    """Every caller of the start rows, each at its shortest distance; true when max_depth cut the walk short."""
    found, frontier, distance = dict(start), list(start), 0
    while frontier:
        callers = [row for row in q(CALLERS, ids=frontier) if row["id"] not in found]
        if callers and distance == max_depth:
            return found, True
        distance += 1
        found.update({row["id"]: {**row, "distance": distance} for row in callers})
        frontier = [row["id"] for row in callers if not row["is_module"]]  # module-level code is not walked
    return found, False


def _affected(rows: list[Row]) -> list[Row]:
    """Rows for the production functions and modules, each function with its possible callers."""
    names = sorted({_simple(row["name"]) for row in rows if not row["is_module"]})
    possible = {r["name"]: r["possible_callers"] for r in q(POSSIBLE_CALLERS, names=names)}
    return [{"name": row["name"], "file": row["file"], "line": row["line"],
             "kind": KIND_MODULE if row["is_module"] else KIND_FUNCTION, "distance": row["distance"],
             "possible_callers": 0 if row["is_module"] else possible[_simple(row["name"])]} for row in rows]


def _test(row: Row, found_by: str) -> Row:
    kind = KIND_MODULE if row.get("is_module") else KIND_FUNCTION  # a module row is a test file's top-level code
    return {"name": row["name"], "file": row["file"], "line": row["line"], "kind": kind,
            "distance": row["distance"], "found_by": found_by}


def _tests(rows: list[Row], found: dict[str, Row], function_ids: list[str]) -> list[Row]:
    """The tests a range hit or the walk reached, then those a TESTS edge links to one of the functions."""
    tests = {row["id"]: _test(row, FOUND_BY_CHANGED if row["distance"] == 0 else TEST_METHOD_CALL) for row in rows}
    links = [{**link, "distance": found[link["target"]]["distance"] + 1} for link in q(TESTED_BY, ids=function_ids)]
    for link in sorted(links, key=lambda link: (link["distance"], link["found_by"])):
        tests.setdefault(link["id"], _test(link, link["found_by"]))
    return list(tests.values())


def _nearest(rows: list[Row], limit: int) -> tuple[list[Row], bool]:
    """The rows nearest first, cut at the limit; true when the cut dropped any."""
    rows = sorted(rows, key=lambda row: (row["distance"], row["file"], row["line"]))
    return rows[:limit], len(rows) > limit


@mcp.tool()
def blast_radius(
    changes: list[dict[str, Any]], max_depth: int = BLAST_RADIUS_MAX_DEPTH, limit: int = BLAST_RADIUS_LIMIT
) -> dict[str, Any]:
    """
    List what a change can break: the functions that call the changed lines, directly or through other
    functions, and the tests that cover them.

    Each changed range is matched to the defined functions whose lines overlap it (a decorator counts as part
    of its function). A range inside a class but outside all of its methods, or inside its `__init__`, matches
    the class, so whatever creates the class is at distance 1.
    The tool then follows calls backwards, through test helpers too. Code at the top level of a file is listed,
    but its callers are not looked for. In a test file that code is usually setup every test shares, so the
    whole test file is listed in `tests`.
    The result is a minimum: CodeScan follows only calls it is sure of, so a row with `possible_callers`
    above 0 may have more callers. Line numbers come from the last scan, so rescan after editing.

    Args:
        changes: Changed line ranges, each `{file, start_line, end_line}` with `file` relative to the scanned root
        max_depth: Most steps back along the calls (default 10)
        limit: Most rows in `affected` and in `tests`, each counted separately, nearest first (default 200)

    Returns:
        `affected`: non-test functions and modules that reach the change (name, file, line, kind,
        possible_callers, distance: the number of calls between the row and the changed code, 0 for the changed
        function itself); `tests`: test functions, and test files whose top-level code reaches the change (name,
        file, line, kind, distance, found_by: changed, call or naming_pattern); `unmatched`: the ranges that match no function or class;
        `truncated`: true when max_depth or limit cut a list.
    """
    definitions = q(DEFINITIONS, files=sorted({change["file"] for change in changes}))
    hits = [_hits(change, definitions) for change in changes]
    found, walk_cut = _walk({row["id"]: {**row, "distance": 0} for rows in hits for row in rows}, max_depth)
    listed = [row for row in found.values() if not row["is_class"]]
    production = [row for row in listed if not row["is_test"]]
    function_ids = [row["id"] for row in production if not row["is_module"]]
    affected, affected_cut = _nearest(_affected(production), limit)
    tests, tests_cut = _nearest(_tests([row for row in listed if row["is_test"]], found, function_ids), limit)
    return {"affected": affected, "tests": tests, "unmatched": [c for c, rows in zip(changes, hits) if not rows],
            "truncated": walk_cut or affected_cut or tests_cut}

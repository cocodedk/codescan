---
gate: bash scripts/gate.sh tests/test_blast_radius.py
---
# 08: show what a change can break and which tests cover it

## What the owner wants

An agent reviewing a change needs its blast radius: every function that can reach the changed code
through calls, and the tests that exercise any of them. Today it can only ask for direct `callers(fn)`,
matched by name alone, and `transitive_calls` between two functions it must already know. Starts from
`main`.

## What changes

- **A new MCP tool `blast_radius(changes, max_depth, limit)`** in a new module
  `codescan_lib/mcp_tools/blast_radius.py`, registered by the server like the other tool modules.
  `changes` is a list of `{file, start_line, end_line}` line ranges, with `file` relative to the
  scanned root as stored on `File.path`. `max_depth` and `limit` default to new constants in
  `codescan_lib/constants.py` (`BLAST_RADIUS_MAX_DEPTH = 10`, `BLAST_RADIUS_LIMIT = 200`).
- **Decorators belong to what they decorate.** The scan stores `start_line` on every defined function
  and class: the line of its first decorator, else its `line`.
- **Ranges map to functions.** A range hits every defined function in that file whose
  `coalesce(start_line, line)`..`end_line` overlaps it (an outer and an inner function can both be hit). These are the
  changed functions, at distance 0. Example functions count as production code.
- **The walk follows callers backwards.** From the changed functions, reverse `CALLS` edges are
  followed node by node, never matched by name. The walk goes on through test functions, so a test
  reaching the change through a test helper is found. A range inside a class that hits none of its
  functions (class attributes, or `__init__` when the scan skipped dunder methods, its default) hits the
  class instead, and so does a range in `__init__`: every caller with an `INSTANTIATES` edge to that
  class is at distance 1; a test among them is in `tests` with `found_by` `call` at distance 1. A
  `File` caller (module-level code) is listed but not walked further; one in a test file is listed in
  `tests` with `kind` `module`, since every test in that file shares its setup.
- **The tool returns one object:**
  - `affected`: production functions and modules, each once at its shortest distance, with `name`,
    `file`, `line`, `kind` (`function` or `module`; a module's `name` is its path), `distance`, and
    `possible_callers`, the count of unresolved calls (`ReferenceFunction`) with the same simple name,
    as in `uncalled_functions`; a module row has `line` 0 and `possible_callers` 0. Ordered by distance,
    then file, then line.
  - `tests`: test functions and test-file modules, each once, with `name`, `file`, `line`, `kind`,
    `distance` and `found_by`, taken
    from the first of these ways that finds it: `changed` (a range hit it; distance 0), `call` (the walk
    reached it, helpers included; its walk distance), or the method of a `TESTS` edge to an affected
    function (one more than that function's distance, the nearest if several). Ordered by distance, then
    file, then line.
  - `unmatched`: the input ranges that hit no function or class (unknown file, or lines outside both).
  - `truncated`: true when `max_depth` stopped the walk while callers remained, or when `limit` cut
    `affected` or `tests`. `limit` applies to each list separately, nearest first.
- **Docs.** A `### 20. blast_radius` entry in `docs/mcp_tools_reference.md` in the format of entry 19,
  and a line in the README tool list. The tool's docstring says the result is a floor: only calls
  CodeScan is certain of are walked, so a row with `possible_callers` above 0 may have more callers.

## Edges

- Placeholders (`ReferenceFunction`) are never changed, affected or walked through.
- Recursion and call cycles end: a function already listed is not walked again.
- Two functions with the same name in different files are separate nodes; a change to one never lists
  the other or its callers.
- Line numbers refer to the scanned version of each file. The tool knows nothing of git; the caller
  rescans after editing and passes ranges from the diff against that scan.

## Done when

The suite passes, and a new `tests/test_blast_radius.py` proves (temporary projects, real Neo4j):

1. With `a` calling `b` calling `c`, a range inside `c` gives `affected` `c` (0), `b` (1), `a` (2).
2. With `c` defined in `x.py` and `y.py` and a caller of each, a range in `x.py`'s `c` lists neither
   `y.py`'s `c` nor its caller.
3. `f` and `g` calling each other, plus a self-recursive `h`, end with each listed once at its shortest
   distance.
4. A module-level call of `b` in `main.py` lists `main.py` with `kind` `module`.
5. A range inside `Foo.__init__` lists a function that does `Foo()` at distance 1, both with the
   default scan and with dunder methods kept.
6. A test calling `a` is in `tests` with `found_by` `call` and distance 3, and not in `affected`.
7. A test linked to `c` only by name (`test_c`, no call) has `found_by` `naming_pattern`.
8. A range inside a test function lists that test with `found_by` `changed`.
9. A range in an unscanned file and a range outside any function or class are both returned in `unmatched`.
10. `max_depth=1` lists only `c` and `b` and sets `truncated`; `limit=1` also sets `truncated`.
11. An affected function sharing its simple name with an unresolved call has `possible_callers` of 1.
12. A range on the decorator line of a decorated function hits that function, not its class.
13. A test doing `Foo()`, with a range in `Foo`'s class body, is in `tests` with `found_by` `call` at
    distance 1.
14. The server's tool list includes `blast_radius`.
15. Every earlier test still passes. The builder may change any earlier test that pins the exact list of
    server tools, and nothing else in them.

## Out of scope

Reading git or diffs, coverage from running the tests, inheritance and dynamic dispatch, module-level lines
outside any function or class, test classes linked only as a class, and languages
other than Python.

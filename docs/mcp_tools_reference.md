# CodeScan MCP Tools Reference

This document describes all MCP tools available in `codescan_mcp_server.py` for querying and analyzing the code graph.

---

## Tool List

### 1. `graph_summary`
**Description:**
Returns counts of functions, classes, and calls in the code graph.

**Parameters:** None

**Sample Output:**
```json
[
  {"funcs": 42, "classes": 10, "calls": 123}
]
```

---

### 2. `list_files`
**Description:**
Lists all unique file paths present in the code graph.

**Parameters:** None

**Sample Output:**
```json
[
  {"file": "src/module1.py"},
  {"file": "src/module2.py"}
]
```

---

### 3. `list_functions`
**Description:**
Lists all functions defined in a specific file.

**Parameters:**
- `file` (str): Path to the file

**Sample Output:**
```json
[
  {"name": "foo", "line": 10, "end_line": 20},
  {"name": "bar", "line": 22, "end_line": 30}
]
```

---

### 4. `list_classes`
**Description:**
Lists all classes defined in a specific file.

**Parameters:**
- `file` (str): Path to the file

**Sample Output:**
```json
[
  {"class": "MyClass", "line": 5, "end_line": 50}
]
```

---

### 5. `callees`
**Description:**
Finds functions called by a specific function.

**Parameters:**
- `fn` (str): Name of the function

**Sample Output:**
```json
[
  {"callee": "helper", "caller_file": "src/main.py"}
]
```

---

### 6. `callers`
**Description:**
Finds functions that call a specific function.

**Parameters:**
- `fn` (str): Name of the function

**Sample Output:**
```json
[
  {"caller": "main", "caller_file": "src/main.py"}
]
```

---

### 7. `unresolved_references`
**Description:**
Lists unresolved function references in the codebase.

**Parameters:** None

**Sample Output:**
```json
[
  {"name": "external_func", "first_seen_in": "src/foo.py"}
]
```

---

### 8. `uncalled_functions`
**Description:**
Lists all user-defined functions that are not called by any other function.

**Parameters:** None

**Sample Output:**
```json
[
  {"name": "unused_func", "file": "src/bar.py", "line": 42, "end_line": 45}
]
```

---

### 9. `most_called_functions`
**Description:**
Lists functions with the most callers (fan-in).

**Parameters:**
- `limit` (int, optional): Max results (default 10)

**Sample Output:**
```json
[
  {"name": "foo", "file": "src/a.py", "num_callers": 5}
]
```

---

### 10. `most_calling_functions`
**Description:**
Lists functions that call the most other functions (fan-out).

**Parameters:**
- `limit` (int, optional): Max results (default 10)

**Sample Output:**
```json
[
  {"name": "main", "file": "src/main.py", "num_callees": 8}
]
```

---

### 11. `recursive_functions`
**Description:**
Lists functions that call themselves (direct recursion).

**Parameters:** None

**Sample Output:**
```json
[
  {"name": "factorial", "file": "src/math.py", "line": 12}
]
```

---

### 12. `classes_with_no_methods`
**Description:**
Lists classes that do not contain any methods.

**Parameters:** None

**Sample Output:**
```json
[
  {"class": "EmptyClass", "file": "src/empty.py", "line": 3}
]
```

---

### 13. `functions_calling_references`
**Description:**
Lists functions that call at least one reference function (potential missing dependencies).

**Parameters:** None

**Sample Output:**
```json
[
  {"name": "foo", "file": "src/a.py", "num_reference_calls": 2}
]
```

---

### 14. `classes_with_most_methods`
**Description:**
Lists classes with the most methods.

**Parameters:**
- `limit` (int, optional): Max results (default 10)

**Sample Output:**
```json
[
  {"class": "BigClass", "file": "src/big.py", "num_methods": 12}
]
```

---

### 15. `function_call_arguments`
**Description:**
Lists all argument lists used in calls to a given function.

**Parameters:**
- `fn` (str): Name of the function
- `file` (str, optional): File path to disambiguate

**Sample Output:**
```json
[
  {"args": "x, y", "caller": "main", "caller_file": "src/main.py", "line": 42}
]
```

---

### 16. `rescan_codebase`
**Description:**
Runs `scanner.py` to re-analyze the codebase and repopulate the Neo4j database.

**Parameters:** None

**Sample Output:**
```json
{
  "success": true,
  "output": "...scanner output...",
  "error": null
}
```

---

### 17. `pass_through_functions`
**Description:**
Lists functions whose whole body is one call to another defined function (a layer that can usually be cut). Forwarders whose call stayed unresolved are not listed. `same_arguments` is true when the call passes exactly the forwarder's own parameters, in order, by name.

**Parameters:** None

**Sample Output:**
```json
[
  {"name": "a", "file": "src/foo.py", "line": 3, "target": "b", "target_file": "src/foo.py", "callers": 2, "same_arguments": true}
]
```

---

### 18. `most_complex_functions`
**Description:**
Lists the defined, non-test functions with the most branching. `complexity` is 1 plus one for each if/elif, for, while, except handler, match case, conditional expression, comprehension `if`, and extra operand of `and`/`or`, counted in the function's own body (nested functions and classes count for themselves). `max_nesting` is the deepest level of nested if/for/while/try/with/match blocks (0 for a flat body). Ordered by complexity, then nesting, highest first.

**Parameters:** `limit` (int, default 20)

**Sample Output:**
```json
[
  {"name": "parse", "file": "src/foo.py", "line": 10, "length": 42, "complexity": 14, "max_nesting": 4}
]
```

---

### 19. `import_cycles`
**Description:**
Lists cycles of project files that import each other. The scan records `(:File)-[:IMPORTS_MODULE {line}]->(:File)` for each `import` / `from ... import` that resolves to a file in the scanned project (absolute or relative; a package means its `__init__.py`). Standard-library and third-party imports add nothing, nor do imports under `if TYPE_CHECKING:`; imports inside functions count. A file importing itself is not a cycle. Each cycle is reported once, starting at its alphabetically smallest file, shortest first. Cycles longer than 8 files are not searched.

**Parameters:** `limit` (int, default 20)

**Sample Output:**
```json
[
  {"files": ["src/a.py", "src/b.py"], "length": 2}
]
```

---

### 20. `blast_radius`
**Description:**
Lists what a change can break: the functions that call the changed code, directly or through other functions, and the tests that cover them. You give the changed line ranges in `changes`. Each range is matched to the defined functions whose lines overlap it. A decorator counts as part of the function it decorates, and an outer function and an inner one can both match. A range inside a class but outside all of its methods, or inside its `__init__`, matches the class, so whatever creates that class is at distance 1.

From the matched code, the tool follows calls backwards, one caller at a time, using the calls CodeScan recorded and never the name alone. It passes through test helpers too. Code at the top level of a file (outside any function) is listed, but the tool does not look for its callers. In a test file, top-level code is usually setup that every test in the file uses, such as `app = create_app()`, so the tool lists the whole test file in `tests`.

The result has four parts:
- `affected`: the non-test functions and modules that reach the change, each listed once. `distance` is the number of calls between the row and the changed code (0 is the changed function itself), and each row shows its shortest distance. `possible_callers` counts calls to a function of the same name that CodeScan could not link to a definition.
- `tests`: the test functions that reach the change, and any test file whose top-level setup reaches it. `kind` is `function` for a test function and `module` for a whole test file. `found_by` says why a test is listed: `changed` (a changed range is inside the test), `call` (the walk reached it through calls), or the way CodeScan linked the test to an affected function, such as `naming_pattern` (the test's name matches the function's). A linked test is one step further than the function it covers.
- `unmatched`: the ranges that match no function or class.
- `truncated`: true when `max_depth` stopped the search while callers remained, or when `limit` shortened a list.

The result is a minimum. CodeScan follows only calls it is sure of, so a row with `possible_callers` above 0 may have more callers. Line numbers come from the last scan, so rescan after editing.

**Parameters:** `changes` (list of `{file, start_line, end_line}`, with `file` relative to the scanned root), `max_depth` (int, default 10: the most steps back along the calls), `limit` (int, default 200: the most rows in `affected` and in `tests`, each counted separately, nearest first)

**Sample Output:**
```json
{
  "affected": [
    {"name": "c", "file": "src/m.py", "line": 1, "kind": "function", "distance": 0, "possible_callers": 0},
    {"name": "b", "file": "src/m.py", "line": 4, "kind": "function", "distance": 1, "possible_callers": 0},
    {"name": "main.py", "file": "main.py", "line": 0, "kind": "module", "distance": 2, "possible_callers": 0}
  ],
  "tests": [
    {"name": "test_c", "file": "tests/test_m.py", "line": 3, "kind": "function", "distance": 1, "found_by": "naming_pattern"}
  ],
  "unmatched": [],
  "truncated": false
}
```

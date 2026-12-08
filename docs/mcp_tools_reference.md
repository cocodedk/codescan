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
Lists what a change can break: every function that can reach the changed lines through calls, and the tests that exercise any of them. Each range hits the defined functions whose lines overlap it (a decorator counts as part of what it decorates; an outer and an inner function can both be hit). A range inside a class but in none of its methods, or in its `__init__`, hits the class: whatever builds the class is at distance 1. From there the walk follows callers back node by node (never by name), through test helpers too; module-level code is not walked further, and is listed as a `module` row only outside test files. `affected` holds the production functions and modules, each once at its shortest distance, with `possible_callers` counting the unresolved calls of the same name (as in `uncalled_functions`). `tests` holds the test functions, with `found_by` `changed` (a range hit it), `call` (the walk reached it) or the method of a `TESTS` edge to an affected function (one step further). `unmatched` returns the ranges that hit no function or class; `truncated` is true when `max_depth` stopped the walk while callers remained, or `limit` cut a list. The result is a floor: only calls CodeScan is certain of are walked, so a row with `possible_callers` above 0 may have more callers. Line numbers are those of the last scan: rescan after editing.

**Parameters:** `changes` (list of `{file, start_line, end_line}`, `file` relative to the scanned root), `max_depth` (int, default 10), `limit` (int, default 200, applied to `affected` and `tests` separately, nearest first)

**Sample Output:**
```json
{
  "affected": [
    {"name": "c", "file": "src/m.py", "line": 1, "kind": "function", "distance": 0, "possible_callers": 0},
    {"name": "b", "file": "src/m.py", "line": 4, "kind": "function", "distance": 1, "possible_callers": 0},
    {"name": "main.py", "file": "main.py", "line": 0, "kind": "module", "distance": 2, "possible_callers": 0}
  ],
  "tests": [
    {"name": "test_c", "file": "tests/test_m.py", "line": 3, "distance": 1, "found_by": "naming_pattern"}
  ],
  "unmatched": [],
  "truncated": false
}
```

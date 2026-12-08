---
gate: bash scripts/gate.sh tests/test_js_definitions.py
---
# 09: JavaScript and TypeScript files reach the graph

## What the owner wants

CodeScan reads only Python, so a React or Node project is invisible to every tool. This spec is the first
of a chain (09–15) that adds JavaScript, TypeScript and React; it records what each file defines, and later
specs add imports, calls, React and tests. Starts from `main`.

## What changes

- **A parser for JavaScript and TypeScript.** New dependencies `tree-sitter`, `tree-sitter-javascript` and
  `tree-sitter-typescript` (prebuilt wheels, no Node needed), in `pyproject.toml` and `uv.lock`. The scan
  reads `.js`, `.mjs`, `.cjs` and `.jsx` with the JavaScript grammar, `.ts`, `.mts` and `.cts` with the
  TypeScript grammar, and `.tsx` with the TSX grammar. `.d.ts` files and minified files (`*.min.js`,
  `*.min.mjs`, `*.min.cjs`) are skipped. `.next` and `coverage` join `IGNORE_DIRS`. The extensions,
  grammars and skip patterns are constants.
- **Files know their language.** Every `File` node gets `language`: `python`, `javascript` or
  `typescript` (constants), Python files included.
- **Functions and classes become nodes, in the shapes Python uses**: every property and label the Python
  analyzer writes and later passes match on (`name`, `file`, `line`, `end_line`, `length`, `parent_line`,
  `is_reference: false` on functions, `nested` and `plain` on classes with their Python meaning, the
  test and example labels by the existing file rules):
  - function declarations (`async` and generators included), `export default function`; an anonymous
    `export default function () {}` or `export default () => …` is named `default`;
  - an arrow function or function expression assigned directly to a `const`, `let` or `var`, named by the
    variable;
  - class declarations as `Class`; their methods (getters, setters, `static` and `constructor` included)
    and class fields holding an arrow function as `Class.method` with `(:Class)-[:CONTAINS]->(:Function)`;
  - a named function inside another gets that function's `line` as `parent_line`, as in Python.
- **Anonymous functions are not nodes.** Callbacks, IIFEs and object-literal methods belong to the nearest
  enclosing named function, else the file.
- **Python resolution ignores the new nodes.** Every Python lookup (call resolution with its "unique
  name anywhere" fallbacks, the module and export indexes, and name-based test links) considers only
  Python files and definitions.
- **Complexity is filled.** `complexity` and `max_nesting` follow spec 04's rules with JavaScript's branch
  points (`if`, each loop, each `case` but not `default`, `catch`, `?:`, `&&`, `||`, `??`) and blocks
  (`if`, loops, `try`, `switch`). Anonymous function bodies count toward the function they belong to.

## Edges

- A file with syntax errors is scanned for what parses; tree-sitter does not stop at the first error.
- Python files scan exactly as before, apart from `language`.

## Done when

The suite passes, and a new `tests/test_js_definitions.py` proves (temporary projects, real Neo4j):

1. A `.js`, a `.jsx`, a `.ts` and a `.tsx` file each become a `File` with the right `language`; a `.py`
   file gets `python`; a `.d.ts` file and a file under `node_modules` are not scanned.
2. `function f() {}`, `async function g() {}` and `export default function h() {}` are `Function` nodes
   with correct `line` and `end_line`.
3. `const a = () => {}` and `const b = function () {}` are functions named `a` and `b`.
4. `class Store { constructor() {} load() {} handle = () => {} }` gives `Class` `Store` containing
   `Store.constructor`, `Store.load` and `Store.handle`.
5. A callback in `items.map(x => x * 2)` is not a node.
6. `function outer() { function inner() {} }` gives `inner` a `parent_line` equal to `outer`'s `line`.
7. A function with one `if`, one `&&` and one `case` has the same `complexity` as the Python function with
   the same branches.
8. A file in a test directory gets the test labels on its functions.
9. A `.ts` file with a syntax error still yields the functions before the error.
10. `static/js/jquery.min.js` is not scanned, and `static/js/app.js` is.
11. A Python `run()` and a Python `test_compute` link to nothing when `run` and `compute` are defined only
    in a `.js` file.
12. `export default () => {}` is a function named `default`.
13. Every earlier test still passes. The builder may change any earlier test that pins the exact default
    `IGNORE_DIRS`, and nothing else in them.

## Out of scope

Choosing languages (spec 09b), imports and calls (spec 10), path aliases (11), React (12, 13), JavaScript tests (14), CommonJS
`module.exports` shapes, Vue and Svelte files, decorators, and `pass_through_functions` for JavaScript
(its forwarder properties stay Python only).

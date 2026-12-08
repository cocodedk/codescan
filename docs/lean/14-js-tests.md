---
gate: bash scripts/gate.sh tests/test_js_tests.py
---
# 14: Jest and Vitest tests link to the code they test

## What the owner wants

JavaScript tests are calls (`it('adds', () => {...})`), not named functions, so after spec 13 the coverage
tools and `blast_radius` find no JavaScript tests. Starts from `main` after spec 13 is merged.

## What changes

- **JavaScript test files are recognised.** The default test file patterns gain `*.test.*` and `*.spec.*`,
  and the default test directories gain `__tests__/`; the environment variables still override them.
- **Each test case is a test function.** In a test file, a call of `it` or `test` (with `.only`, `.skip`,
  `.concurrent`, or `.each(...)` before the call) whose first argument is a string or template literal and
  which has a function argument becomes a `TestFunction`. Its `name` is the titles of its enclosing
  `describe` calls and its own, joined by ` > ` (a constant); its `line` and `end_line` are the call's;
  its callback's calls, JSX and references are its own.
- **Setup and teardown are test functions too.** `beforeEach`, `beforeAll`, `afterEach` and `afterAll`
  become `TestFunction`s named by the enclosing `describe` titles and the hook name (`cart > beforeEach`;
  at top level, `beforeEach`).
- **Links come from what the tests use.** `TESTS` edges follow from calls, JSX and references as today.
  Name-based links stay Python only: a JavaScript test never links by its title, and a Python test never
  links to JavaScript by name.

## Edges

- `describe` blocks are not nodes; code directly in a `describe` callback, outside tests and hooks,
  belongs to the file.
- `it.todo('x')` and a test with no function argument record nothing.
- Two tests with the same name in one file are separate nodes, told apart by `line`.
- A helper function declared in a test file is a `TestFunction`, as in Python.

## Done when

The suite passes, and a new `tests/test_js_tests.py` proves (temporary projects, real Neo4j):

1. `cart.test.ts`, `cart.spec.tsx` and `__tests__/cart.ts` are test files; `cart.ts` is not.
2. `describe('cart', () => { it('adds', () => { add() }) })` gives a `TestFunction` `cart > adds` with a
   `TESTS` edge to `add`.
3. `test.each([[1], [2]])('doubles %i', (n) => double(n))` gives `doubles %i` linked to `double`.
4. `render(<Cart />)` inside a test links it to `Cart`.
5. `beforeEach(() => seed())` inside `describe('cart')` gives `cart > beforeEach` linked to `seed`.
6. `it.todo('later')` adds no node.
7. A JavaScript test titled `test_compute` does not link to a Python `compute`, and a Python
   `test_compute` does not link to a JavaScript `compute`.
8. `untested_functions` no longer lists a JavaScript function a test calls.
9. Every earlier test still passes. The builder may change any earlier test that pins the exact default
   test file or directory patterns, and nothing else in them.

## Out of scope

Mocha's `context`, Playwright and Cypress end-to-end tests, snapshot files, and mocks
(`jest.mock('./a')`) as tested code.

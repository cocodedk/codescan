---
gate: bash scripts/gate.sh tests/test_js_blast_radius.py
---
# 15: blast radius across a React app, and the docs say what CodeScan reads

## What the owner wants

Specs 09–14 bring JavaScript, TypeScript and React into the graph. This spec proves that a reviewer gets
a React change's blast radius end to end, closes the constructor gap from spec 08, and changes every
claim that CodeScan reads only Python. Starts from `main` after specs 08 and 14 are merged.

## What changes

- **A JavaScript constructor counts like `__init__`.** In `blast_radius`, a range inside a JavaScript or
  TypeScript class's `constructor`, or inside the class outside its methods (fields), hits the class,
  and every caller with an `INSTANTIATES` edge to it (`new`, a class component in JSX, a class passed
  by name) is at distance 1.
- **The docs say what is read.** Every claim that the scanner reads Python only now says it reads Python,
  JavaScript and TypeScript, React included: `README.md` (with a short list of what is not linked, from
  the "Out of scope" sections of specs 09–14), the `pyproject.toml` description, `llms.txt`,
  `docs/index.html`, `docs/fa/index.html` (in Persian), `docs/product-description.md`,
  `docs/mcp_tools_reference.md`, `docs/test_coverage_detection.md` (the JavaScript test patterns), the
  `scanner.py` docstring and `--help` text, the project `CLAUDE.md` opening line, and the social card:
  `docs/og-image.html` (its stack line and subtitle) and `docs/og.png` re-rendered from it at 1200×630
  with headless Chromium, as in commit `3ddb540`. The builder greps
  every file type for `Python` and changes only claims about what the scanner reads. New wording is
  written for a first-time user.

## Edges

- Python behaviour of `blast_radius` is unchanged.
- A changed range in a JavaScript class method other than `constructor` follows that method's callers
  only, as for Python.

## Done when

The suite passes, and a new `tests/test_js_blast_radius.py` proves (temporary projects, real Neo4j), with
a project of `hooks/useCount.ts`, `Counter.tsx` calling `useCount`, `App.tsx` rendering `<Counter />`,
`routes.tsx` holding `{ path: '/', component: App }`, and `Counter.test.tsx` rendering `<Counter />`:

1. A range in `useCount` gives `affected` `useCount` (0), `Counter` (1), `App` (2) and `routes.tsx` as a
   module (3).
2. The same call lists the `Counter.test.tsx` test with `found_by` `call`.
3. With `@/hooks/useCount` imported through a tsconfig alias, the result is the same.
4. A range in `class Store`'s `constructor` lists a function doing `new Store()` at distance 1.
5. A range in a Python function of the same project lists no JavaScript code.
6. The server's `blast_radius` docstring and `docs/mcp_tools_reference.md` mention JavaScript and
   TypeScript.
7. Every earlier test still passes.

## Out of scope

New tools and languages beyond JavaScript and TypeScript.

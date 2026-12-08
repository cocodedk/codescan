---
gate: bash scripts/gate.sh tests/test_js_calls.py
---
# 10: JavaScript and TypeScript imports and calls are linked

## What the owner wants

Spec 09 records what JavaScript and TypeScript files define; without calls, the call graph, the coverage
tools and `blast_radius` see nothing between them. Starts from `main` after spec 09b is merged.

## What changes

- **ES imports are read.** Default (`import A from './a'`), named (`import { f, g as h } from './a'`),
  namespace (`import * as ns from './a'`), re-exports (`export { f } from './a'`,
  `export * from './a'`) and a file's own exports (named and `default`). `import type` and
  `export type` add nothing.
- **Each file gets an export map.** The existing Python `Exporters` cannot express aliases, defaults or
  re-exports, so JavaScript and TypeScript files get their own map from each exported name to either a
  definition in the file (`export { g as h }` maps `h` to `g`; `export default Button` and
  `export default function Button` map `default` to `Button`; an anonymous default maps to `default`),
  or a name in another file (`export { f } from './a'`), plus the files re-exported whole
  (`export * from './a'`). An import looks up its imported name (`g` in `import { g as h }`) in that map.
- **Relative specifiers resolve to project files.** A specifier starting with `./` or `../` resolves from
  the importing file: the exact path, then each extension of spec 09 in its order, then `index` with each
  extension in that directory. A `.js` specifier with no such file tries `.ts` and `.tsx`. Bare specifiers
  (`react`, `lodash`) are packages and resolve to nothing.
- **Module edges.** Each resolved import, re-export included, adds `(:File)-[:IMPORTS_MODULE {line}]->(:File)`,
  so `import_cycles` covers JavaScript and TypeScript. `resolve_imports` deletes and rebuilds every
  `IMPORTS_MODULE` edge at the end of a scan, so JavaScript imports are queued on the file and rebuilt
  there too, never written only once. Module resolution and the export maps are ready inside
  `finalize_graph` before `resolve_calls` runs.
- **Calls resolve, with the existing `CALLS` and `INSTANTIATES` edges and `kind` values:**
  - `f()`: a function in scope in the same file (nested first, as in Python), else the imported binding,
    followed through re-exports and barrel `index` files to its definition;
  - `ns.f()` with `ns` a namespace import: that module's export `f`;
  - `this.m()` in a method: the method `m` of the same class;
  - `new Foo()`: `INSTANTIATES` the class, in the same file or imported.
  Anything else (`obj.m()`, a global, a package) stays a `ReferenceFunction` placeholder and so counts in
  `possible_callers`. A call at module level has the file as caller, as in spec 06.
- **Languages never mix.** Resolution links a JavaScript or TypeScript caller only to JavaScript or
  TypeScript definitions (spec 09 already keeps Python callers to Python). For JavaScript and
  TypeScript there is no "unique name anywhere in the project" fallback: a name neither defined in the
  file nor imported does not resolve.

## Edges

- JavaScript and TypeScript files import each other freely; they are one language for resolution.
- A re-export loop (`a` re-exports `b`, `b` re-exports `a`) ends without resolving.
- An import of a name the target file does not export resolves to nothing.
- A parameter, a destructured parameter or a local variable that shares its name with a same-file or
  imported function shadows it: a call of that name inside its scope stays unresolved, as `bindings.py`
  does for Python.

## Done when

The suite passes, and a new `tests/test_js_calls.py` proves (temporary projects, real Neo4j):

1. `import { f } from './a'` then `f()` links to `f` in `a.ts`.
2. `import A from './a'` links `A()` to `a.ts`'s default export.
3. `import * as ns from './a'` then `ns.f()` links to `f` in `a.ts`.
4. `import { f } from './lib'` with `lib/index.ts` doing `export { f } from './f'` links to `f` in
   `lib/f.ts`; the same through `export * from './f'`.
5. `import { f } from './a.js'` with only `a.ts` present links to `f` in `a.ts`.
6. `this.load()` in `Store.init` links to `Store.load`.
7. `new Store()` gives an `INSTANTIATES` edge to `Store`.
8. A call inside an anonymous callback in `g` has `g` as caller; one at module level has the file.
9. `import React from 'react'` and `import type { T } from './t'` add no edge.
10. `a.ts` and `b.ts` importing each other show in `import_cycles`.
11. A JavaScript `run()` with `run` defined only in a Python file stays unresolved.
12. `function g(f) { f() }` and `function g({ f }) { f() }` with `f` imported leave the call unresolved.
13. `import { h } from './a'` with `a.ts` doing `function g() {}; export { g as h }` links `h()` to `g`.
14. Scanning the same project twice leaves the same `IMPORTS_MODULE` edges, none duplicated or lost.
15. Every earlier test still passes.

## Out of scope

Path aliases (spec 11), JSX (12), functions passed by name (13), CommonJS `require`, dynamic `import()`,
`super` calls, inheritance and types used to resolve `obj.m()`.

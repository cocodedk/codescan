---
gate: bash scripts/gate.sh tests/test_js_path_aliases.py
---
# 11: imports through tsconfig path aliases resolve

## What the owner wants

React projects made with Next.js or Vite usually import through an alias (`import { Button } from
'@/components/Button'`), which spec 10 treats as a package, so most calls in such a project stay
unresolved. Starts from `main` after spec 10 is merged.

## What changes

- **The nearest config is read.** For each importing file, the nearest `tsconfig.json` or `jsconfig.json`
  in its directory or above, inside the scanned root, supplies `compilerOptions.baseUrl` and
  `compilerOptions.paths`. The file is JSON with comments and trailing commas, as TypeScript allows.
  A relative `extends` is followed for both settings, the extending file winning; an `extends` naming a
  package is ignored.
- **Aliases resolve like relative imports.** A specifier matching a `paths` pattern (`@/*`, or an exact
  key) tries each listed target in order, with `*` replaced, using spec 10's extension and `index`
  lookup. As in TypeScript, targets are taken from `baseUrl` when one is in effect, else from the
  directory of the config that declares `paths`, which may be an extended base config, not the
  importer's nearest config. With `baseUrl` set,
  a bare specifier that is a project path (`components/Button`) also resolves from it.
- **Everything built on imports follows.** Calls, `new`, re-exports and `IMPORTS_MODULE` edges use the
  alias resolution the same way they use relative paths.

## Edges

- A specifier matching no pattern and no project path under `baseUrl` stays a package.
- An unreadable config is skipped with a warning in the scan statistics, not a failed scan.
- Two configs in one repository (a monorepo) each serve their own files.

## Done when

The suite passes, and a new `tests/test_js_path_aliases.py` proves (temporary projects, real Neo4j):

1. With `"paths": { "@/*": ["./src/*"] }`, `import { f } from '@/lib/f'` links `f()` to `src/lib/f.ts`.
2. A config with comments and a trailing comma is read.
3. A target list `["./src/*", "./shared/*"]` resolves to `shared/` when `src/` lacks the file.
4. `"baseUrl": "src"` resolves `import { f } from 'lib/f'` to `src/lib/f.ts`.
5. A `tsconfig.json` that `extends` `./tsconfig.base.json` uses the base file's `paths`.
6. `apps/web/tsconfig.json` extending `../../configs/tsconfig.base.json`, whose `paths` maps `@/*` to
   `["../src/*"]` with no `baseUrl`, resolves `@/f` to the root `src/f.ts`.
7. In `apps/web` and `apps/admin`, each with its own config mapping `@/*`, `@/x` resolves inside each app.
8. `import React from 'react'` still adds no edge.
9. Every earlier test still passes.

## Out of scope

Aliases set only in `vite.config`, `webpack.config` or `babel.config`, package `exports` maps, workspace
packages imported by package name, and `extends` from npm packages.

---
gate: bash scripts/gate.sh tests/test_js_references.py
---
# 13: functions passed by name count as used

## What the owner wants

JavaScript passes functions around more than it calls them: `onClick={save}`, a route table
`{ path: '/', component: Home }`, `items.map(renderRow)`, `lazy(() => import('./Page'))`. None of these
is a call, so after spec 12 such code still looks unused, and `blast_radius` misses what depends on it
without `possible_callers` warning about it. Starts from `main` after spec 12 is merged.

## What changes

- **A name used as a value is a reference.** In JavaScript and TypeScript, an identifier that resolves
  (as in spec 10, aliases included) to a project function or class, used as a call argument, a JSX
  attribute value, an object property value (shorthand `{ Home }` included) or an array element, is
  recorded by the enclosing named function, else the file: `CALLS` with a new `kind` constant `reference`
  for a function, `INSTANTIATES` for a class.
- **Dynamic imports are references.** `import('./Page')` with a literal specifier adds an `IMPORTS_MODULE`
  edge and a reference to that file's default export, so `lazy(() => import('./Page'))` uses `Page`.
- **Tools that ask "is it used?" count references; tools that count calls do not.** `callers`,
  `uncalled_functions`, the test links, `transitive_calls` and `blast_radius` read them as they read any
  `CALLS` edge. `most_called_functions`, `most_calling_functions`, `function_call_arguments` and the
  `calls` count of `graph_summary` leave out edges of `kind` `reference`.

## Edges

- A name that resolves to nothing in the project (a package import, a local variable, a parameter)
  records nothing.
- `export default Page` and `export { Page }` are not references; importers are counted where they use it.
- A name called and also passed in one function gives both edges; each tool's rule above decides which
  it counts.
- Python is unchanged: a Python function passed by name stays unlinked.

## Done when

The suite passes, and a new `tests/test_js_references.py` proves (temporary projects, real Neo4j):

1. `<button onClick={save}>` in `Form` links `Form` to `save` with `kind` `reference`.
2. `const routes = [{ path: '/', component: Home }]` at module level links the file to `Home`.
3. `items.map(renderRow)` in `List` links `List` to `renderRow`.
4. `const Page = lazy(() => import('./Page'))` links the file to `Page.tsx`'s default export and adds an
   `IMPORTS_MODULE` edge.
5. A class passed by name gives `INSTANTIATES`.
6. A function used only by reference is not in `uncalled_functions`.
7. `most_called_functions` and the `calls` count of `graph_summary` do not count a reference.
8. A parameter named like a project function (`function f(save) { run(save) }`) records no reference.
9. A package function passed by name (`items.map(sortBy)` with `sortBy` from `lodash`) adds nothing to
    `unresolved_references`.
10. `function_call_arguments` and `most_calling_functions` leave out a reference.
11. Every earlier test still passes.

## Out of scope

Python functions passed by name, references through variables (`const h = save; h()`), string-based
routing or registries, and `require` calls.

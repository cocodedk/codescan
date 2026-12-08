---
gate: bash scripts/gate.sh tests/test_react_components.py
---
# 12: React components and JSX are linked

## What the owner wants

In React code a component is used by writing `<Button />`, not by calling `Button()`, and many components
are wrapped in `memo` or `forwardRef`, so after spec 10 most of a React app still has no callers.
Starts from `main` after spec 11 is merged.

## What changes

- **Wrapped components are nodes.** A function passed to `memo`, `forwardRef`, `React.memo` or
  `React.forwardRef` (nested wrappers included, `memo(forwardRef(...))`) and assigned to a variable becomes
  a `Function` named by the variable: `const Button = memo(function Button() {})` and
  `const Button = memo((props) => ...)` both give `Button`. Under `export default` without a variable it
  takes the inner function's name, else `default`. The wrapper names are constants.
- **Wrapping an existing component adds no node.** `const Fast = memo(Button)`, `forwardRef(Button)` and
  `export default memo(Button)` make `Fast`, or the default export, another name for `Button`: a call,
  JSX element or import through it links to `Button`.
- **A JSX element is a call.** An element whose tag starts with an uppercase letter (`<Button>`,
  `<Button />`) is a call of that name by the enclosing named function, else the file, stored as `CALLS`
  with a new `kind` constant `jsx` and resolved exactly like `Button()` (same file, imports, re-exports,
  aliases); a class component gets `INSTANTIATES`. `<ui.Button />` with `ui` a namespace import resolves
  like `ui.Button()`. The edge's `args` lists the element's attribute names.
- **Everything reading `CALLS` counts JSX.** `callers`, `uncalled_functions`, the test links and
  `blast_radius` see a component used in JSX as called, with no change to those tools.

## Edges

- Lowercase tags (`<div>`, `<span>`) and fragments (`<>`) record nothing.
- A member tag that is not a namespace import (`<Ctx.Provider>`, `<motion.div>`) stays an unresolved
  placeholder.
- JSX inside an anonymous callback (`items.map(i => <Row />)`) belongs to the enclosing named function.
- Hooks (`useState`, a project `useCart`) are ordinary calls already handled by spec 10.

## Done when

The suite passes, and a new `tests/test_react_components.py` proves (temporary projects, real Neo4j):

1. `<Button />` in `App` links `App` to `Button` defined in the same file, with `kind` `jsx`.
2. `<Button label="x" />` with `Button` imported from `./Button` links to it, and `args` holds `label`.
3. `const Card = memo(function Card() {})` and `const Row = forwardRef((p, ref) => null)` are functions
   `Card` and `Row`, and `<Card />` links to `Card`.
4. `const Box = React.memo(React.forwardRef(() => null))` is a function `Box`.
5. `<Page />` with `class Page extends React.Component` gives `INSTANTIATES` to `Page`.
6. `import * as ui from './ui'` then `<ui.Button />` links to `Button` in `ui.tsx`.
7. `<div>`, `<>` and `<Ctx.Provider>` add no resolved edge.
8. `items.map(i => <Row />)` inside `List` gives `List` the edge to `Row`.
9. A component used only in JSX is not in `uncalled_functions`.
10. `function Button({ Icon }) { return <Icon /> }` with an imported `Icon` gives no edge to it.
11. `const Fast = memo(Button)` adds no node, and `<Fast />` links to `Button`; a file importing the
    default of a file doing `export default memo(Button)` and rendering it links to `Button` too.
12. Every earlier test still passes.

## Out of scope

Components passed by name (spec 13), JavaScript tests (14), higher-order components other than `memo`
and `forwardRef`, context and props flow, server or client component boundaries, and class-component
methods React calls itself (`render`, lifecycle methods), which have no callers.

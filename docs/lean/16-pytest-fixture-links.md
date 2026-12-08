---
gate: bash scripts/gate.sh tests/test_fixture_links.py
---
# 16: tests link to the pytest fixtures they use

## What the owner wants

Most pytest suites share setup through fixtures: `def test_login(app):` receives what the `app` fixture
returns, without calling it. The graph records no link from the test to the fixture, so `blast_radius`
follows a change in `create_app` back to the `app` fixture and stops: every test using `app` is missing,
and `possible_callers` cannot warn, because there is no unresolved call to count. Starts from `main`.

## What changes

- **Fixtures are recognised.** A function decorated with `pytest.fixture` (bare, called with arguments,
  or imported as `from pytest import fixture`) is a fixture. Its fixture name is the `name=` argument
  when given, else the function's own name. When one file or class defines the same fixture name twice,
  the last definition is the fixture, as Python binds it.
- **`conftest.py` is test code.** The default test file patterns gain `conftest.py`, so its functions are
  `TestFunction`s wherever it sits.
- **Which names a function asks for.** As in pytest: its positional-or-keyword and keyword-only
  parameters that have no default value; a method that is not a `staticmethod` skips its first
  parameter. `*args` and `**kwargs` ask for nothing.
- **A name is looked up from the test's place.** Nearest first: the test's class, its module, then the
  `conftest.py` of the test file's directory and of each directory above it inside the scanned root.
  A name found nowhere (a built-in fixture such as `tmp_path`, or a plugin's) adds nothing.
- **Each test links to every fixture it ends up using.** A test function asks for its own names and for
  the names of the `autouse=True` fixtures defined in its class, its module and those `conftest.py`
  files. Each name is looked up from the test's place, and the fixture found asks for its own names in
  turn, again looked up from the test's place, as pytest does; a fixture that asks for its own name gets
  the same-named fixture further up. The test gets `(:Function)-[:CALLS {kind: 'fixture'}]->(:Function)`
  to every fixture reached, with a new `kind` constant. Fixtures get no edges to each other.
- **Tools that ask "is it used or reached?" count fixture edges; tools that count calls do not.**
  `callers`, `callees`, `find_function_relations`, `transitive_calls`, `uncalled_functions` and
  `blast_radius` read them like any `CALLS` edge. `function_call_arguments`, `most_called_functions`,
  `most_calling_functions` and the `calls` count of `graph_summary` leave out edges of `kind` `fixture`,
  and no `TESTS` edge is made from one. The other tools reading `CALLS` (`recursive_functions`,
  `functions_calling_references`, `pass_through_functions`, `untested_functions`) never meet a fixture
  edge, since one always runs from a test to a fixture.

## Edges

- A name in a `@pytest.mark.parametrize` on the test or its class is a value and links to nothing, unless
  that decorator has `indirect=True` or lists the name in `indirect=[...]`.
- The lookup of a fixture's names stops at a name already reached, so a loop of fixtures ends.
- Fixture links never cross languages and never point at a function that is not a fixture.

## Done when

The suite passes, and a new `tests/test_fixture_links.py` proves (temporary projects, real Neo4j):

1. `@pytest.fixture def app(): return create_app()` and `def test_login(app):` in one file link
   `test_login` to `app` with `kind` `fixture`.
2. The same with `app` in `tests/conftest.py` and the test in `tests/api/test_login.py`.
3. With `app` in both `tests/conftest.py` and `tests/api/conftest.py`, a test in `tests/api/` links to
   the nearer one only.
4. `@pytest.fixture(name="client") def make_client():` links a test asking for `client` to
   `make_client`; `from pytest import fixture` with `@fixture` is recognised.
5. With `client(app)` and `app` in `tests/conftest.py` and another `app` in `tests/api/conftest.py`, a
   test in `tests/api/` asking for `client` links to `client` and to the `app` in `tests/api/`; a test in
   `tests/` links to `client` and to the `app` in `tests/`.
6. `app(app)` in `tests/api/conftest.py` over `app` in `tests/conftest.py`: a test in `tests/api/` asking
   for `app` links to both.
7. An `autouse=True` fixture in `tests/conftest.py` links to every test in `tests/` and below and to none
   outside it; overridden by a plain `app` in `tests/api/conftest.py`, the tests there link to that one.
8. `def test_x(tmp_path, retries=3, *args, **kwargs):` adds no edge, nor does the `self` of a test method.
9. `@pytest.mark.parametrize("app", [1])` adds no edge to the `app` fixture; with `indirect=True` it does.
10. A file defining `app` twice links to the second.
11. `blast_radius` on a range in `create_app` lists `test_login` in `tests`.
12. `function_call_arguments`, `most_called_functions` and the `calls` count of `graph_summary` leave out
    fixture edges, and `test_login` gets no `TESTS` edge to `app`.
13. Every earlier test still passes. The builder may change any earlier test that pins the exact default
    test file patterns, and nothing else in them.

## Out of scope

Fixtures inherited from a base test class, `@pytest.mark.usefixtures`, `request.getfixturevalue`, fixtures from plugins, installed packages or
`pytest_plugins`, fixtures imported into a module or `conftest.py` from another file, parameters filled by
`unittest.mock.patch` decorators, and unittest `setUp` methods.

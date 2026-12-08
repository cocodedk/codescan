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
  when given, else the function's own name.
- **`conftest.py` is test code.** The default test file patterns gain `conftest.py`, so its functions are
  `TestFunction`s wherever it sits.
- **Parameters link to fixtures.** For each parameter of a test function or of a fixture (`self`, `cls`
  and `request` excepted), the scan looks for a fixture of that name the way pytest does: in the same
  class, then the same module, then the `conftest.py` files of the file's directory and each directory
  above it inside the scanned root, nearest first. The first one found gets
  `(:Function)-[:CALLS {kind: 'fixture'}]->(:Function)` from the test or fixture, with a new `kind`
  constant. A name found nowhere (a built-in fixture such as `tmp_path`, or a plugin's) adds nothing.
- **`autouse` fixtures reach their scope.** A fixture with `autouse=True` gets the same edge from every
  test function in its scope: its class, its module, or, in a `conftest.py`, every test file in that
  directory and below.
- **Everything reading `CALLS` follows.** `blast_radius` walks from a fixture to the tests and fixtures
  using it with no change, and `uncalled_functions` no longer lists a fixture that tests use.

## Edges

- A parameter named in the test's own `@pytest.mark.parametrize` argument names is a value, not a
  fixture, and links to nothing.
- A fixture overriding a same-named fixture from a `conftest.py` further up wins, as in pytest.
- A fixture's own parameters link the same way, so `client(app)` makes `client` reach `app`.
- Fixture links never cross languages and never point at a non-fixture function of the same name.

## Done when

The suite passes, and a new `tests/test_fixture_links.py` proves (temporary projects, real Neo4j):

1. `@pytest.fixture def app(): return create_app()` and `def test_login(app):` in one file link
   `test_login` to `app` with `kind` `fixture`.
2. The same with `app` in `tests/conftest.py` and the test in `tests/api/test_login.py`.
3. With `app` in both `tests/conftest.py` and `tests/api/conftest.py`, a test in `tests/api/` links to
   the nearer one only.
4. `@pytest.fixture(name="client") def make_client():` links a test asking for `client` to `make_client`.
5. `from pytest import fixture` with `@fixture` is recognised.
6. A fixture `client(app)` links to `app`.
7. An `autouse=True` fixture in `tests/conftest.py` links to every test in `tests/` and below, and to
   none outside it.
8. `def test_x(tmp_path):` adds no edge; `@pytest.mark.parametrize("app", [1]) def test_y(app):` adds
   no edge to the `app` fixture.
9. `blast_radius` on a range in `create_app` lists `test_login` in `tests`.
10. Every earlier test still passes. The builder may change any earlier test that pins the exact default
    test file patterns, and nothing else in them.

## Out of scope

`@pytest.mark.usefixtures`, `request.getfixturevalue`, fixtures from plugins or installed packages,
`pytest_plugins` declarations, and unittest `setUp` methods.

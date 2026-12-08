"""Python resolution ignores JavaScript and TypeScript files and definitions."""
from call_helpers import instantiated, resolved_calls, rows, scan
from import_helpers import edges
from js_helpers import scan_project

# The JavaScript file comes first, so a module index that took it in would mean it by `a`
SHADOWED = {"a.js": "export function run() {}\n", "a.py": "def run(): pass\n",
            "m.py": "from a import run\ndef main():\n    run()\n"}


def test_should_not_build_a_class_defined_only_in_javascript_from_python(session, tmp_path):
    scan_project(session, tmp_path, {"lib.js": "class Foo {}\n", "m.py": "def f():\n    Foo()\n"})
    assert instantiated(session) == set()


def test_should_not_resolve_a_python_method_call_to_a_javascript_method(session, tmp_path):
    scan_project(session, tmp_path, {"lib.js": "class R { run() {} }\n", "m.py": "def f(r):\n    self.run()\n"})
    assert resolved_calls(session) == set()


def test_should_not_link_a_javascript_test_to_a_python_function_by_name(session, tmp_path):
    scan_project(session, tmp_path, {"m.py": "def compute(): pass\n", "tests/lib.js": "function test_compute() {}\n"})
    assert rows(session, "MATCH (t)-[:TESTS]->(f) RETURN t.name, f.name") == set()


def test_should_not_link_a_python_test_class_to_a_javascript_class(session, tmp_path):
    scan_project(session, tmp_path, {"lib.js": "class Foo {}\n", "tests/test_lib.py": "class TestFoo: pass\n"})
    assert rows(session, "MATCH (t)-[:TESTS]->(c) RETURN t.name, c.name") == set()


def test_should_not_link_a_javascript_test_class_to_a_python_class(session, tmp_path):
    scan_project(session, tmp_path, {"m.py": "class Foo: pass\n", "tests/lib.js": "class TestFoo {}\n"})
    assert rows(session, "MATCH (t)-[:TESTS]->(c) RETURN t.name, c.name") == set()


# These two run last in the JavaScript tests: test_neo4j_graph_queries reads the call edges they leave behind
def test_should_resolve_a_python_import_to_the_python_module_of_the_same_name(session, tmp_path):
    scan(session, tmp_path, SHADOWED)
    assert rows(session, "MATCH (:Function {name: 'main'})-[:CALLS]->(f:Function) RETURN f.file") == {("a.py",)}


def test_should_draw_a_python_import_edge_to_the_python_module_of_the_same_name(session, tmp_path):
    scan(session, tmp_path, SHADOWED)
    assert edges(session) == [("m.py", "a.py")]

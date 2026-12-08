"""JavaScript and TypeScript files reach the graph: their files, functions and classes (spec 09, done-when 1-12)."""
import pytest
from call_helpers import rows
from js_helpers import names, scan_project

SPANS = "MATCH (f:Function) RETURN f.name, f.line, f.end_line"
STORE = "class Store { constructor() {} load() {} handle = () => {} }\n"


def test_should_give_each_scanned_file_its_language_and_skip_declarations_and_node_modules(session, tmp_path):
    files = {name: "" for name in ("a.js", "b.jsx", "c.ts", "d.tsx", "e.py", "f.mjs", "g.cjs", "h.mts", "i.cts",
                                   "types.d.ts", "node_modules/lib/x.js")}
    scan_project(session, tmp_path, files)
    assert rows(session, "MATCH (f:File) RETURN f.path, f.language") == {
        ("a.js", "javascript"), ("b.jsx", "javascript"), ("c.ts", "typescript"), ("d.tsx", "typescript"),
        ("e.py", "python"), ("f.mjs", "javascript"), ("g.cjs", "javascript"), ("h.mts", "typescript"),
        ("i.cts", "typescript"),
    }


def test_should_record_declared_async_generator_and_default_exported_functions_with_their_span(session, tmp_path):
    source = "function f() {\n}\nasync function g() {}\nexport default function h() {\n  return 1;\n}\nfunction* k() {}\n"
    scan_project(session, tmp_path, {"m.js": source})
    assert rows(session, SPANS) == {("f", 1, 2), ("g", 3, 3), ("h", 4, 6), ("k", 7, 7)}


def test_should_name_a_function_assigned_to_a_variable_after_the_variable(session, tmp_path):
    source = "const a = () => {}\nconst b = function () {}\nlet c = async () => 1\nvar d = function* () {}\n"
    scan_project(session, tmp_path, {"m.js": source})
    assert names(session) == {"a", "b", "c", "d"}


@pytest.mark.parametrize("file", ["store.js", "store.ts"])
def test_should_put_methods_and_arrow_fields_in_their_class(session, tmp_path, file):
    scan_project(session, tmp_path, {file: STORE})
    query = "MATCH (:Class {name: 'Store'})-[:CONTAINS]->(f:Function) RETURN f.name"
    assert names(session, query) == {"Store.constructor", "Store.load", "Store.handle"}


def test_should_not_record_a_callback_as_a_function(session, tmp_path):
    scan_project(session, tmp_path, {"m.js": "function g(items) {\n  return items.map(x => x * 2)\n}\n"})
    assert names(session) == {"g"}


def test_should_give_a_nested_function_the_line_of_the_named_function_around_it(session, tmp_path):
    source = "function outer() {\n  function inner() {}\n  items.forEach(() => { const deep = () => {} })\n}\n"
    scan_project(session, tmp_path, {"m.js": source})
    assert rows(session, "MATCH (f:Function) RETURN f.name, f.parent_line") == {
        ("outer", -1), ("inner", 1), ("deep", 1)}


def test_should_give_a_function_the_complexity_python_gives_the_same_branches(session, tmp_path):
    files = {
        "m.js": "function f(a, b, x) {\n  if (a && b) {}\n  switch (x) { case 1: break; }\n}\n",
        "m.py": "def f(a, b, x):\n    if a and b:\n        pass\n    match x:\n        case 1:\n            pass\n",
    }
    scan_project(session, tmp_path, files)
    assert rows(session, "MATCH (f:Function) RETURN f.file, f.complexity") == {("m.js", 4), ("m.py", 4)}


def test_should_give_functions_in_a_test_directory_the_test_labels(session, tmp_path):
    scan_project(session, tmp_path, {"tests/helper.js": "function setup() {}\n"})
    labels = session.run("MATCH (f:Function {name: 'setup'}) RETURN labels(f) AS l").single()["l"]
    assert set(labels) == {"Function", "Test", "TestFunction"}


def test_should_keep_the_functions_before_a_syntax_error(session, tmp_path):
    scan_project(session, tmp_path, {"m.ts": "function before(): void {}\nfunction broken( {\n"})
    assert "before" in names(session)


def test_should_skip_minified_files(session, tmp_path):
    files = {"static/js/jquery.min.js": "", "static/js/x.min.mjs": "", "static/js/y.min.cjs": "",
             "static/js/app.js": ""}
    scan_project(session, tmp_path, files)
    assert names(session, "MATCH (f:File) RETURN f.path") == {"static/js/app.js"}


def test_should_not_resolve_a_python_call_to_a_function_defined_only_in_javascript(session, tmp_path):
    scan_project(session, tmp_path, {"lib.js": "function run() {}\n", "main.py": "def main():\n    run()\n"})
    assert rows(session, "MATCH (:Function)-[:CALLS]->(f:Function {is_reference: false}) RETURN f.name") == set()


def test_should_not_link_a_python_test_to_a_function_defined_only_in_javascript(session, tmp_path):
    scan_project(session, tmp_path, {"lib.js": "function compute() {}\n", "tests/test_lib.py": "def test_compute(): pass\n"})
    assert rows(session, "MATCH (t)-[:TESTS]->(f) RETURN t.name, f.name") == set()


def test_should_name_an_anonymous_default_export_default(session, tmp_path):
    scan_project(session, tmp_path, {"a.js": "export default () => {}\n", "b.js": "export default function () {}\n"})
    assert rows(session, "MATCH (f:Function) RETURN f.name, f.file") == {("default", "a.js"), ("default", "b.js")}

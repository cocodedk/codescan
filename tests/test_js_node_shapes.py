"""JavaScript and TypeScript definitions take the shapes, labels and counts Python definitions have."""
import pytest
from call_helpers import rows
from js_helpers import names, scan_project

from codescan_lib.constants import STAT_CLASSES, STAT_FUNCTIONS

DEFINITIONS = "MATCH (n) WHERE n:Function OR n:Class RETURN n.name"
STORE = "class Store { constructor() {} load() {} handle = () => {} }\n"


def test_should_give_javascript_definitions_the_labels_and_properties_of_python_ones(session, tmp_path):
    files = {"m.py": "class A:\n    def f(self):\n        pass\n", "m.ts": "class A {\n  f(): void {}\n}\n"}
    scan_project(session, tmp_path, files)
    shapes: dict[str, set[tuple[tuple[str, ...], tuple[str, ...]]]] = {}
    for row in session.run("MATCH (n) WHERE n:Function OR n:Class RETURN n.file AS file, labels(n) AS l, keys(n) AS k"):
        shapes.setdefault(row["file"], set()).add((tuple(sorted(row["l"])), tuple(sorted(row["k"]))))
    assert shapes["m.ts"] == shapes["m.py"]


def test_should_make_static_methods_getters_and_setters_class_methods(session, tmp_path):
    source = "class Box {\n  static make() {}\n  get size() { return 0 }\n  set size(v) {}\n}\n"
    scan_project(session, tmp_path, {"box.js": source})
    assert rows(session, "MATCH (f:Function) RETURN f.name, f.line") == {("Box.make", 2), ("Box.size", 3), ("Box.size", 4)}


def test_should_not_record_object_literal_methods_iifes_or_anonymous_classes(session, tmp_path):
    source = "const o = { m() {}, n: () => {} };\n(function () {})();\nexport default class { m() {} }\n"
    scan_project(session, tmp_path, {"m.js": source})
    assert names(session, DEFINITIONS) == set()


def test_should_not_name_a_typescript_export_assignment_default(session, tmp_path):
    scan_project(session, tmp_path, {"m.ts": "function kept() {}\nexport = () => {}\n"})
    assert names(session) == {"kept"}


@pytest.mark.parametrize("file", ["a.js", "a.ts"])
def test_should_make_only_arrow_function_fields_class_methods(session, tmp_path, file):
    source = "class A {\n  f = function () {}\n  static s = function () {}\n  g = function* () {}\n}\n"
    scan_project(session, tmp_path, {file: source})
    assert names(session, DEFINITIONS) == {"A"}


def test_should_mark_a_class_inside_a_function_nested_and_every_class_plain(session, tmp_path):
    scan_project(session, tmp_path, {"m.js": "class A {}\nfunction f() { class B {} }\n"})
    assert rows(session, "MATCH (c:Class) RETURN c.name, c.nested, c.plain") == {("A", False, True), ("B", True, True)}


def test_should_give_methods_of_a_class_inside_a_function_that_function_as_parent(session, tmp_path):
    scan_project(session, tmp_path, {"m.js": "function f() {\n  class B { m() {} }\n}\n"})
    assert rows(session, "MATCH (f:Function) RETURN f.name, f.parent_line") == {("f", -1), ("B.m", 1)}


def test_should_connect_the_file_to_its_classes_and_functions_but_not_methods(session, tmp_path):
    scan_project(session, tmp_path, {"store.js": STORE + "function top() {}\n"})
    assert names(session, "MATCH (:File)-[:CONTAINS]->(n) RETURN n.name") == {"Store", "top"}


def test_should_skip_typescript_signatures_and_keep_abstract_classes(session, tmp_path):
    source = ("abstract class Shape { abstract area(): number; describe() {} }\n"
              "interface I { m(): void }\nfunction f(a: string): void;\nfunction f(a: any) {}\n")
    scan_project(session, tmp_path, {"m.ts": source})
    assert names(session, DEFINITIONS) == {"Shape", "Shape.describe", "f"}


def test_should_read_jsx_in_tsx_files(session, tmp_path):
    source = "const App = (): JSX.Element => <div>{items.map(i => <b>{i}</b>)}</div>;\nfunction after() {}\n"
    scan_project(session, tmp_path, {"app.tsx": source})
    assert names(session) == {"App", "after"}


def test_should_label_test_classes_and_example_definitions_by_their_file(session, tmp_path):
    files = {"tests/fixture.js": "class Fixture { make() {} }\n", "examples/demo.js": "function demo() {}\n"}
    scan_project(session, tmp_path, files)
    found = {(row["name"], tuple(sorted(row["l"]))) for row in
             session.run("MATCH (n) WHERE n:Function OR n:Class RETURN n.name AS name, labels(n) AS l")}
    assert found == {
        ("Fixture", ("Class", "Test", "TestClass")),
        ("Fixture.make", ("ClassFunction", "Function", "Test", "TestFunction")),
        ("demo", ("Example", "ExampleFunction", "Function")),
    }


def test_should_skip_next_and_coverage_directories(session, tmp_path):
    scan_project(session, tmp_path, {".next/a.js": "", "coverage/b.js": "", "c.js": ""})
    assert names(session, "MATCH (f:File) RETURN f.path") == {"c.js"}


def test_should_count_javascript_definitions_in_the_scan_statistics(session, tmp_path):
    stats = scan_project(session, tmp_path, {"store.js": STORE})
    assert (stats.elements[STAT_FUNCTIONS], stats.elements[STAT_CLASSES]) == (3, 1)

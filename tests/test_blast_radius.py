"""blast_radius lists what can reach changed lines through calls, and the tests that exercise it."""
import asyncio

import pytest

from codescan_lib.analysis import analyze_directory
from codescan_lib.constants import (
    FOUND_BY_CHANGED,
    KIND_FUNCTION,
    KIND_MODULE,
    TEST_METHOD_CALL,
    TEST_METHOD_NAMING,
)
from codescan_lib.db_operations import clear_database
from codescan_lib.mcp_tools.blast_radius import blast_radius

# c (lines 1-2) is called by b (lines 4-5), which is called by a (lines 7-8)
CHAIN = "def c():\n    return 1\n\ndef b():\n    return c()\n\ndef a():\n    return b()\n"
CYCLES = "def f():\n    return g()\n\ndef g():\n    return f()\n\ndef h():\n    return h()\n"
FOO_INIT = "class Foo:\n    def __init__(self):\n        self.x = 1\n\ndef make():\n    return Foo()\n"
DECORATED_METHOD = "class Foo:\n    @staticmethod\n    def m():\n        return 1\n\ndef make():\n    return Foo()\n"
DECORATED_CLASS = "from dataclasses import dataclass\n\n@dataclass\nclass Foo:\n    x: int = 1\n\ndef make():\n    return Foo()\n"
TEST_FILE = "tests/test_m.py"
CALLS_A = "from m import a\n\ndef test_runs():\n    assert a()\n"
MODULE_CALLS_A = "from m import a\n\nVALUE = a()\n"


def scan(session, root, files, skip_dunder_methods=True):
    clear_database(session, quiet=True)
    for name, source in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    analyze_directory(str(root), session, skip_dunder_methods=skip_dunder_methods)


def change(file, start, end=None):
    return {"file": file, "start_line": start, "end_line": end or start}


def radius(session, root, files, *changes, skip_dunder_methods=True, **options):
    scan(session, root, files, skip_dunder_methods)
    return blast_radius(list(changes), **options)


def affected(result):
    return [(row["name"], row["distance"]) for row in result["affected"]]


def found_test(name, line, distance, found_by, file=TEST_FILE, kind=KIND_FUNCTION):
    return {"name": name, "file": file, "line": line, "kind": kind, "distance": distance, "found_by": found_by}


def test_should_list_every_caller_up_the_chain_at_its_distance(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CHAIN}, change("m.py", 2))
    assert affected(result) == [("c", 0), ("b", 1), ("a", 2)]


def test_should_keep_a_same_named_function_in_another_file_apart(session, tmp_path):
    files = {"x.py": "def c():\n    return 1\n\ndef p():\n    return c()\n",
             "y.py": "def c():\n    return 2\n\ndef q():\n    return c()\n"}
    result = radius(session, tmp_path, files, change("x.py", 2))
    assert [(row["name"], row["file"]) for row in result["affected"]] == [("c", "x.py"), ("p", "x.py")]


def test_should_list_each_function_of_a_cycle_once_at_its_shortest_distance(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CYCLES}, change("m.py", 2), change("m.py", 8))
    assert affected(result) == [("f", 0), ("h", 0), ("g", 1)]


def test_should_list_module_level_code_as_a_module(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CHAIN, "main.py": "from m import b\n\nb()\n"}, change("m.py", 5))
    modules = [row for row in result["affected"] if row["name"] == "main.py"]
    assert modules == [{"name": "main.py", "file": "main.py", "line": 0, "kind": KIND_MODULE, "distance": 1,
                        "possible_callers": 0}]


@pytest.mark.parametrize("skip_dunder_methods", [True, False])
def test_should_list_what_builds_a_class_when_its_init_changes(session, tmp_path, skip_dunder_methods):
    result = radius(session, tmp_path, {"m.py": FOO_INIT}, change("m.py", 3), skip_dunder_methods=skip_dunder_methods)
    assert ("make", 1) in affected(result)


def test_should_list_a_test_that_reaches_the_change_through_calls(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CHAIN, TEST_FILE: CALLS_A}, change("m.py", 2))
    assert result["tests"] == [found_test("test_runs", 3, 3, TEST_METHOD_CALL)]


def test_should_keep_tests_out_of_affected(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CHAIN, TEST_FILE: CALLS_A}, change("m.py", 2))
    assert affected(result) == [("c", 0), ("b", 1), ("a", 2)]


def test_should_keep_a_test_files_module_level_code_out_of_affected(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CHAIN, TEST_FILE: MODULE_CALLS_A}, change("m.py", 2))
    assert affected(result) == [("c", 0), ("b", 1), ("a", 2)]


def test_should_list_a_test_files_module_level_code_in_tests_as_the_whole_file(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CHAIN, TEST_FILE: MODULE_CALLS_A}, change("m.py", 2))
    assert result["tests"] == [found_test(TEST_FILE, 0, 3, TEST_METHOD_CALL, kind=KIND_MODULE)]


def test_should_walk_through_a_test_helper_to_the_test(session, tmp_path):
    source = "from m import a\n\ndef helper():\n    return a()\n\ndef test_runs():\n    assert helper()\n"
    result = radius(session, tmp_path, {"m.py": CHAIN, TEST_FILE: source}, change("m.py", 2))
    assert result["tests"] == [found_test("helper", 3, 3, TEST_METHOD_CALL), found_test("test_runs", 6, 4, TEST_METHOD_CALL)]


def test_should_find_a_test_linked_only_by_its_name(session, tmp_path):
    files = {"m.py": CHAIN, TEST_FILE: "def test_c():\n    assert True\n"}
    result = radius(session, tmp_path, files, change("m.py", 2))
    assert result["tests"] == [found_test("test_c", 1, 1, TEST_METHOD_NAMING)]


def test_should_list_a_changed_test_as_changed(session, tmp_path):
    result = radius(session, tmp_path, {TEST_FILE: "def test_x():\n    assert True\n"}, change(TEST_FILE, 2))
    assert result["tests"] == [found_test("test_x", 1, 0, FOUND_BY_CHANGED)]


def test_should_return_ranges_that_hit_nothing_as_unmatched(session, tmp_path):
    unscanned, between = change("nope.py", 1), change("m.py", 3)
    result = radius(session, tmp_path, {"m.py": CHAIN}, unscanned, between, change("m.py", 2))
    assert result["unmatched"] == [unscanned, between]


def test_should_stop_at_max_depth_and_say_so(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CHAIN}, change("m.py", 2), max_depth=1)
    assert (affected(result), result["truncated"]) == ([("c", 0), ("b", 1)], True)


def test_should_cut_each_list_at_the_limit_and_say_so(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CHAIN}, change("m.py", 2), limit=1)
    assert (affected(result), result["truncated"]) == ([("c", 0)], True)


def test_should_not_flag_a_walk_that_ran_out_of_callers(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CHAIN}, change("m.py", 2))
    assert (len(result["affected"]), result["truncated"]) == (3, False)


def test_should_not_flag_a_cycle_that_closes_at_max_depth(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": CYCLES}, change("m.py", 2), max_depth=1)
    assert (affected(result), result["truncated"]) == ([("f", 0), ("g", 1)], False)


def test_should_count_unresolved_calls_with_the_same_name(session, tmp_path):
    source = CHAIN + "\ndef z(x):\n    return x.c()\n"
    result = radius(session, tmp_path, {"m.py": source}, change("m.py", 2))
    assert [(row["name"], row["possible_callers"]) for row in result["affected"]] == [("c", 1), ("b", 0), ("a", 0)]


def test_should_count_a_decorator_line_as_part_of_its_method_not_its_class(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": DECORATED_METHOD}, change("m.py", 2))
    assert affected(result) == [("Foo.m", 0)]


def test_should_count_a_decorator_line_as_part_of_its_class(session, tmp_path):
    result = radius(session, tmp_path, {"m.py": DECORATED_CLASS}, change("m.py", 3))
    assert affected(result) == [("make", 1)]


def test_should_find_a_test_that_builds_a_changed_class(session, tmp_path):
    files = {"lib.py": "class Foo:\n    x = 1\n", TEST_FILE: "from lib import Foo\n\ndef test_builds():\n    assert Foo()\n"}
    result = radius(session, tmp_path, files, change("lib.py", 2))
    assert result["tests"] == [found_test("test_builds", 3, 1, TEST_METHOD_CALL)]


def test_should_register_the_tool_with_the_server():
    import codescan_mcp_server  # the server's own import, not this file's, puts the name on it
    from codescan_lib.mcp_tools.base import mcp

    listed = "blast_radius" in {tool.name for tool in asyncio.run(mcp.list_tools())}
    assert (codescan_mcp_server.blast_radius is blast_radius, listed) == (True, True)

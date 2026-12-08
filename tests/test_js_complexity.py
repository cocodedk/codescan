"""JavaScript and TypeScript functions get complexity and max_nesting by spec 04's rules."""
from js_helpers import measures, scan_project


def measured(session, tmp_path, body):
    """(complexity, max_nesting) of `function f(a, b, c, xs)` with the given body."""
    scan_project(session, tmp_path, {"m.js": f"function f(a, b, c, xs) {{\n{body}\n}}\n"})
    return measures(session)["f"]


def test_should_give_a_branchless_function_complexity_1_and_nesting_0(session, tmp_path):
    assert measured(session, tmp_path, "return a + b") == (1, 0)


def test_should_add_one_for_each_loop_catch_ternary_and_logical_operator(session, tmp_path):
    body = ("for (;;) {}\nfor (const x of xs) {}\nfor (const k in xs) {}\nwhile (a) {}\ndo {} while (b);\n"
            "try {} catch (e) {} finally {}\nconst v = a ? b : c;\nreturn a ?? (b || c && a);")
    assert measured(session, tmp_path, body)[0] == 11


def test_should_add_one_for_each_case_but_none_for_default(session, tmp_path):
    body = "switch (a) {\n  case 1: break;\n  case 2: break;\n  default: break;\n}"
    assert measured(session, tmp_path, body)[0] == 3


def test_should_add_one_for_if_and_one_for_else_if_but_none_for_else(session, tmp_path):
    assert measured(session, tmp_path, "if (a) {} else if (b) {} else {}")[0] == 3


def test_should_not_nest_an_else_if_deeper_than_its_if(session, tmp_path):
    assert measured(session, tmp_path, "if (a) {} else if (b) {} else {}")[1] == 1


def test_should_nest_an_if_written_inside_else(session, tmp_path):
    assert measured(session, tmp_path, "if (a) {} else { if (b) {} }")[1] == 2


def test_should_nest_blocks_of_try_switch_and_loops(session, tmp_path):
    body = "try {\n  for (;;) { while (a) { switch (b) { case 1: if (c) {} } } }\n} catch (e) {}"
    assert measured(session, tmp_path, body)[1] == 5


def test_should_count_branches_of_an_anonymous_callback_toward_its_function(session, tmp_path):
    assert measured(session, tmp_path, "xs.forEach(x => { if (x) {} });")[0] == 2


def test_should_not_count_branches_of_a_named_inner_function_or_class(session, tmp_path):
    body = "function g() { if (a) {} }\nconst h = () => a && b;\nclass K { m() { if (c) {} } }"
    assert measured(session, tmp_path, body)[0] == 1


def test_should_measure_a_concise_arrow_body(session, tmp_path):
    scan_project(session, tmp_path, {"m.js": "const h = (a, b) => a && b;\n"})
    assert measures(session)["h"] == (2, 0)


def test_should_count_branches_of_a_default_parameter_toward_its_function(session, tmp_path):
    scan_project(session, tmp_path, {"m.js": "function f(x = a || b) {}\n"})
    assert measures(session)["f"][0] == 2


def test_should_take_the_deeper_nesting_of_the_parameters_and_the_body(session, tmp_path):
    source = "function f(cb = () => { if (a) { if (b) {} } }) { if (c) {} }\n"
    scan_project(session, tmp_path, {"m.js": source})
    assert measures(session)["f"][1] == 2


def test_should_measure_an_arrow_whose_one_parameter_has_no_parentheses(session, tmp_path):
    scan_project(session, tmp_path, {"m.js": "const h = x => x || 1;\n"})
    assert measures(session)["h"] == (2, 0)

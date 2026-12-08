"""Choosing which languages a scan reads with scanner.py's --languages (spec 09b, done-when 1-6)."""
import sys
from pathlib import Path

import pytest
from js_helpers import names

import scanner
from codescan_lib.analysis import analyze_directory
from codescan_lib.constants import IGNORE_DIRS, JS_IGNORE_DIRS, LANGUAGE_PYTHON
from codescan_lib.db_operations import clear_database

PROJECT = {"a.py": "def f():\n    pass\n", "b.js": "function g() {}\n", "c.ts": "function h(): void {}\n"}
FILES = "MATCH (f:File) RETURN f.path"
ALLOWED = ("python", "javascript", "typescript")
WRONG_NAMES = ["ruby", ""]
README = Path(__file__).resolve().parent.parent / "README.md"
PY = "x = 1\n"
# Python files wherever the scanner before spec 09 read them, beside two files it never read
NESTED = {"a.py": PY, "pkg/b.py": PY, "coverage/report.py": PY, ".next/x.py": PY, ".py": PY,
          "node_modules/n.py": PY, "coverage/b.js": "function g() {}\n"}
BEFORE_09 = {"a.py", "pkg/b.py", "coverage/report.py", ".next/x.py", ".py"}  # what that scanner read of NESTED
OUTSIDE_JS_FOLDERS = {"a.py", "pkg/b.py", ".py"}  # what a scan reading JavaScript or TypeScript reads of NESTED


def write_project(root: Path, files: dict[str, str] = PROJECT) -> None:
    """Write the files in their folders (by default one Python, one JavaScript and one TypeScript file)."""
    for name, source in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)


def run_scanner(monkeypatch: pytest.MonkeyPatch, *options: str) -> None:
    """Run scanner.py's main() as the command line would, with the given options."""
    monkeypatch.setattr(sys, "argv", ["scanner.py", *options])
    scanner.main()


def scan(monkeypatch: pytest.MonkeyPatch, root: Path, *options: str, files: dict[str, str] = PROJECT) -> None:
    """Write the project, then scan it with scanner.py and the given options."""
    write_project(root, files)
    run_scanner(monkeypatch, "--project-dir", str(root), "--quiet", *options)


@pytest.mark.parametrize(("options", "scanned"), [
    pytest.param((), {"a.py", "b.js", "c.ts"}, id="every language without the option"),
    pytest.param(("--languages", "python"), {"a.py"}, id="python"),
    pytest.param(("--languages", "python,typescript"), {"a.py", "c.ts"}, id="python and typescript"),
    pytest.param(("--languages", " Python , JavaScript "), {"a.py", "b.js"}, id="case and spaces ignored"),
    pytest.param(("--languages", "typescript,TypeScript"), {"c.ts"}, id="a repeated name counts once"),
])
def test_should_scan_only_the_files_of_the_chosen_languages(session, monkeypatch, tmp_path, options, scanned):
    scan(monkeypatch, tmp_path, *options)
    assert names(session, FILES) == scanned


def test_should_scan_with_python_alone_exactly_the_files_the_scanner_read_before_spec_09(session, monkeypatch,
                                                                                          tmp_path):
    scan(monkeypatch, tmp_path, "--languages", "python", files=NESTED)
    assert names(session, FILES) == BEFORE_09


@pytest.mark.parametrize("options", [
    pytest.param((), id="every language"),
    pytest.param(("--languages", "python,typescript"), id="typescript without javascript"),
])
def test_should_skip_the_coverage_and_next_folders_when_it_reads_javascript_or_typescript(session, monkeypatch,
                                                                                           tmp_path, options):
    scan(monkeypatch, tmp_path, *options, files=NESTED)
    assert names(session, FILES) == OUTSIDE_JS_FOLDERS


@pytest.mark.parametrize(("options", "ignored"), [
    pytest.param((), IGNORE_DIRS + JS_IGNORE_DIRS, id="every language"),
    pytest.param(("--languages", "python"), IGNORE_DIRS, id="python"),
])
def test_should_print_the_folders_it_ignores_for_the_chosen_languages(monkeypatch, capsys, tmp_path, options,
                                                                      ignored):
    run_scanner(monkeypatch, "--project-dir", str(tmp_path), *options)
    assert f"Ignoring directories: {', '.join(ignored)}\n" in capsys.readouterr().out


@pytest.mark.parametrize("wrong", WRONG_NAMES)
def test_should_stop_on_a_wrong_name_with_a_message_naming_the_allowed_languages(monkeypatch, capsys, tmp_path,
                                                                                  wrong):
    with pytest.raises(SystemExit):
        scan(monkeypatch, tmp_path, "--languages", wrong)
    message = capsys.readouterr().err
    assert all(language in message for language in ALLOWED)


@pytest.mark.parametrize("wrong", WRONG_NAMES)
def test_should_write_nothing_to_the_graph_when_a_name_is_wrong(session, monkeypatch, tmp_path, wrong):
    clear_database(session, quiet=True)
    session.run("CREATE (:Marker)")
    with pytest.raises(SystemExit):
        scan(monkeypatch, tmp_path, "--languages", wrong)
    assert names(session, "MATCH (n) RETURN head(labels(n))") == {"Marker"}


def test_should_not_count_a_file_of_a_language_not_chosen_in_the_scan_statistics(session, tmp_path):
    write_project(tmp_path)
    clear_database(session, quiet=True)
    stats = analyze_directory(str(tmp_path), session, languages={LANGUAGE_PYTHON})
    assert (stats.files_scanned, stats.files_skipped) == (1, 0)


def test_should_list_the_languages_option_in_the_scanner_help(monkeypatch, capsys):
    with pytest.raises(SystemExit):
        run_scanner(monkeypatch, "--help")
    assert "--languages" in capsys.readouterr().out


def test_should_list_the_languages_option_among_the_readme_scanner_options():
    assert "--languages" in README.read_text()

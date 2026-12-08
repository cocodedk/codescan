"""Choosing which languages a scan reads with scanner.py's --languages (spec 09b, done-when 1-6)."""
import sys
from pathlib import Path

import pytest
from js_helpers import names

import scanner
from codescan_lib.analysis import analyze_directory
from codescan_lib.constants import LANGUAGE_PYTHON
from codescan_lib.db_operations import clear_database

PROJECT = {"a.py": "def f():\n    pass\n", "b.js": "function g() {}\n", "c.ts": "function h(): void {}\n"}
FILES = "MATCH (f:File) RETURN f.path"
ALLOWED = ("python", "javascript", "typescript")
WRONG_NAMES = ["ruby", ""]
README = Path(__file__).resolve().parent.parent / "README.md"


def write_project(root: Path) -> None:
    """Write a project holding one Python, one JavaScript and one TypeScript file."""
    for name, source in PROJECT.items():
        (root / name).write_text(source)


def run_scanner(monkeypatch: pytest.MonkeyPatch, *options: str) -> None:
    """Run scanner.py's main() as the command line would, with the given options."""
    monkeypatch.setattr(sys, "argv", ["scanner.py", *options])
    scanner.main()


def scan(monkeypatch: pytest.MonkeyPatch, root: Path, *options: str) -> None:
    """Write the project, then scan it with scanner.py and the given options."""
    write_project(root)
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

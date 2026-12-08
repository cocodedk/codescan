"""Which files a scan reads, the language each is written in, and the Cypher that keeps a lookup to Python."""
import fnmatch
import os
from collections.abc import Collection

from .constants import (
    GRAMMAR_LANGUAGES,
    JS_EXTENSIONS,
    LANGUAGE_PYTHON,
    LANGUAGES,
    PYTHON_EXTENSIONS,
    SKIPPED_FILE_PATTERNS,
)


def grammar_of(path: str) -> str:
    """The tree-sitter grammar that reads a JavaScript or TypeScript file, "" for any other file."""
    return JS_EXTENSIONS.get(os.path.splitext(path)[1], "")


def language_of(path: str) -> str:
    """The language a file is analyzed as: javascript or typescript by its extension, else python."""
    return GRAMMAR_LANGUAGES.get(grammar_of(path), LANGUAGE_PYTHON)


def is_scanned(path: str, languages: Collection[str]) -> bool:
    """True for a file in one of `languages` that is neither a type declaration nor minified."""
    name = os.path.basename(path)
    known = os.path.splitext(name)[1] in PYTHON_EXTENSIONS or bool(grammar_of(name))
    chosen = known and language_of(name) in languages
    return chosen and not any(fnmatch.fnmatch(name, pattern) for pattern in SKIPPED_FILE_PATTERNS)


def chosen_languages(names: str) -> frozenset[str]:
    """The languages a comma-separated list names, ignoring case and spaces around the commas.

    Raises ValueError, naming the allowed languages, when a name is unknown or empty.
    """
    chosen = frozenset(name.strip().lower() for name in names.split(","))
    if unknown := chosen.difference(LANGUAGES):
        raise ValueError(f"unknown language {min(unknown)!r}. "
                         f"Use one or more of {', '.join(LANGUAGES)}, separated by commas.")
    return chosen


def in_python_file(alias: str) -> str:
    """Cypher condition: the node bound to `alias` is defined in a Python file."""
    return f"EXISTS {{ MATCH (:File {{path: {alias}.file, language: '{LANGUAGE_PYTHON}'}}) }}"

"""Which files a scan reads, the language each is written in, and the Cypher that keeps a lookup to Python."""
import fnmatch
import os

from .constants import (
    GRAMMAR_LANGUAGES,
    JS_EXTENSIONS,
    LANGUAGE_PYTHON,
    PYTHON_EXTENSIONS,
    SKIPPED_FILE_PATTERNS,
)


def grammar_of(path: str) -> str:
    """The tree-sitter grammar that reads a JavaScript or TypeScript file, "" for any other file."""
    return JS_EXTENSIONS.get(os.path.splitext(path)[1], "")


def language_of(path: str) -> str:
    """The language a file is analyzed as: javascript or typescript by its extension, else python."""
    return GRAMMAR_LANGUAGES.get(grammar_of(path), LANGUAGE_PYTHON)


def is_scanned(path: str) -> bool:
    """True for a Python, JavaScript or TypeScript file that is neither a type declaration nor minified."""
    name = os.path.basename(path)
    known = os.path.splitext(name)[1] in PYTHON_EXTENSIONS or bool(grammar_of(name))
    return known and not any(fnmatch.fnmatch(name, pattern) for pattern in SKIPPED_FILE_PATTERNS)


def in_python_file(alias: str) -> str:
    """Cypher condition: the node bound to `alias` is defined in a Python file."""
    return f"EXISTS {{ MATCH (:File {{path: {alias}.file, language: '{LANGUAGE_PYTHON}'}}) }}"

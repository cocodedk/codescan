import ast
import os
from collections.abc import Collection
from typing import Any

from neo4j import Session
from tqdm import tqdm

from .analyzer import CodeAnalyzer
from .constants import (
    FILE_TYPE_EXAMPLE,
    FILE_TYPE_PRODUCTION,
    FILE_TYPE_TEST,
    LANGUAGE_PYTHON,
    LANGUAGES,
)
from .coverage_links import link_tests
from .db_operations import ensure_indexes, link_file_contents, write_file_node
from .definition_writes import DefinitionWriter
from .graph_batch import GraphBatch
from .import_edges import resolve_imports
from .js_analyzer import analyze_js
from .languages import ignored_dirs, is_scanned, language_of
from .relationships import count_unresolved, resolve_calls
from .stats_collector import StatsCollector
from .utils import (
    get_relative_path,
    is_example_file,
    is_project_file,
    is_test_file,
    project_roots,
)


def analyze_file(
    file_path: str,
    session: Session,
    base_dir: str,
    stats_collector: StatsCollector | None = None,
    custom_patterns: dict[str, Any] | None = None,
    skip_dunder_methods: bool = True,
    defer_relationships: bool = False,
) -> None:
    """
    Analyze a single Python, JavaScript or TypeScript file and add its content to the graph database.

    Args:
        file_path: Path to the file to analyze
        session: Neo4j database session
        base_dir: Base directory of the project for relative path computation
        stats_collector: Statistics collector to use
        custom_patterns: Dictionary with custom test detection patterns
        skip_dunder_methods: Whether to skip dunder methods (default: True)
        defer_relationships: Leave call resolution and test linking to finalize_graph().
            Pass True when analyzing several files and call finalize_graph() once at the
            end: resolving per file settles each call on what has been scanned so far,
            so the result then depends on the order of the files
    """
    # Use provided stats collector or create a new one
    stats = stats_collector if stats_collector is not None else StatsCollector()

    # Skip standard library files
    if not is_project_file(file_path, base_dir):
        stats.register_skipped_file(file_path, "Not a project file")
        return

    # Convert to relative path for storage
    rel_path = get_relative_path(file_path, base_dir)

    # Check if file is a test file or example file
    is_test_flag = is_test_file(rel_path, custom_patterns)
    is_example_flag = is_example_file(rel_path)

    file_type = (
        FILE_TYPE_TEST if is_test_flag else FILE_TYPE_EXAMPLE if is_example_flag else FILE_TYPE_PRODUCTION
    )

    # Register file with stats collector
    stats.register_file(rel_path, file_type)

    language = language_of(rel_path)
    write_file_node(session, rel_path, file_type, language)
    if language != LANGUAGE_PYTHON:
        analyze_js(file_path, session, DefinitionWriter(GraphBatch(rel_path), stats, is_test_flag, is_example_flag))
        link_file_contents(session, rel_path)
        return

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=file_path)
            # Pass the test file flag and stats collector to CodeAnalyzer
            analyzer = CodeAnalyzer(
                rel_path,
                session,
                is_test_file=is_test_flag,
                stats_collector=stats,
                skip_dunder_methods=skip_dunder_methods,
                project_roots=project_roots(base_dir),
            )
            analyzer.visit(tree)
            analyzer.flush()

            if not defer_relationships:
                resolve_calls(session)
                resolve_imports(session)
                if is_test_flag:
                    analyzer.process_test_relationships(custom_patterns)

            link_file_contents(session, rel_path)

    except SyntaxError as e:
        stats.register_file_error(rel_path, "SyntaxError", str(e))
    except UnicodeDecodeError:
        stats.register_file_error(
            rel_path, "UnicodeDecodeError", "Unable to decode file"
        )


def analyze_directory(
    directory: str,
    session: Session,
    ignore_dirs: list[str] | None = None,
    custom_patterns: dict[str, Any] | None = None,
    verbose: bool = False,
    skip_dunder_methods: bool = True,
    languages: Collection[str] = LANGUAGES,
) -> StatsCollector:
    """
    Recursively analyze the Python, JavaScript and TypeScript files in a directory and its subdirectories.

    Args:
        directory: Directory to scan
        session: Neo4j database session
        ignore_dirs: List of directory names to ignore (defaults to ignored_dirs(languages))
        custom_patterns: Dictionary with custom test detection patterns
        verbose: Whether to print verbose output during scanning
        skip_dunder_methods: Whether to skip dunder methods (default: True)
        languages: The languages to read (default: every language); a file in any other is not
            read and does not count in the statistics

    Returns:
        Statistics collector with information about the analysis
    """
    if ignore_dirs is None:
        ignore_dirs = ignored_dirs(languages)

    stats = StatsCollector(verbose=verbose)
    ensure_indexes(session)

    # Store the base directory to identify project files
    base_dir = os.path.abspath(directory)

    # Collect the files first so the progress bar knows the total
    scanned_files: list[str] = []
    for root, dirs, files in os.walk(directory):
        # Modify dirs in-place to avoid traversing ignored directories
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        scanned_files += [os.path.join(root, f) for f in files if is_scanned(f, languages)]

    for full_path in tqdm(scanned_files, desc="Analyzing files", unit="file"):
        analyze_file(
            full_path,
            session,
            base_dir,
            stats,
            custom_patterns,
            skip_dunder_methods,
            defer_relationships=True,
        )

    finalize_graph(session, custom_patterns)
    stats.set_reference_functions(count_unresolved(session))
    return stats


def finalize_graph(session: Session, custom_patterns: dict[str, Any] | None = None) -> None:
    """Resolve calls and link tests across every file analyzed so far."""
    resolve_calls(session)
    resolve_imports(session)
    link_tests(session, (custom_patterns or {}).get("test_funcs"))

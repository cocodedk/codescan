"""Helpers for the tests that scan small JavaScript, TypeScript and Python projects through the directory walk."""
from codescan_lib.analysis import analyze_directory
from codescan_lib.db_operations import clear_database
from codescan_lib.stats_collector import StatsCollector

FUNCTIONS = "MATCH (f:Function) RETURN f.name"


def scan_project(session, root, files) -> StatsCollector:
    """Write the files, then scan the directory the way the scanner does."""
    clear_database(session, quiet=True)
    for name, source in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    return analyze_directory(str(root), session)


def names(session, query=FUNCTIONS):
    """The first column of every row the query returns."""
    return {row[0] for row in session.run(query)}


def measures(session):
    """(complexity, max_nesting) of each function, by name."""
    query = "MATCH (f:Function) RETURN f.name AS name, f.complexity AS c, f.max_nesting AS n"
    return {row["name"]: (row["c"], row["n"]) for row in session.run(query)}

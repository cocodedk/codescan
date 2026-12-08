"""Queue Class and Function nodes in the one shape every language writes, and count them in the scan statistics."""
from .constants import COLOR_CLASS_CONTAINS, MAIN_FUNCTION
from .graph_batch import LINKS, NODES, GraphBatch
from .stats_collector import StatsCollector

Span = tuple[int, int, int]  # first line, last line, length in lines

MERGE_CLASS = (
    "UNWIND $rows AS row MERGE (c{labels} "
    "{{name: row.name, file: $file, line: row.line, start_line: row.start_line, end_line: row.end_line, "
    "length: row.length, nested: row.nested, plain: row.plain}})"
)
MERGE_FUNCTION = """UNWIND $rows AS row
            MERGE (f{labels} {{name: row.name, file: $file, is_reference: false,
                               line: row.line, start_line: row.start_line, end_line: row.end_line,
                               length: row.length, parent_line: row.parent_line}})"""
CONTAIN_METHOD = """UNWIND $rows AS row
                MATCH (c:Class {name: row.class_name, file: $file})
                MATCH (f:Function {name: row.func_name, file: $file, line: row.line, is_reference: false})
                MERGE (c)-[:CONTAINS {color: $color}]->(f)"""


class DefinitionWriter:
    """Queues one file's classes and functions, labelled by the kind of file they live in."""

    def __init__(self, batch: GraphBatch, stats: StatsCollector, is_test: bool, is_example: bool) -> None:
        self.batch, self.stats = batch, stats
        self.is_test, self.is_example = is_test, is_example

    def labels(self, kind: str) -> str:
        """Neo4j labels for a Class or Function node, by the kind of file it lives in."""
        if self.is_test:
            return f":{kind}:Test:Test{kind}"
        if self.is_example:
            return f":{kind}:Example:Example{kind}"
        return f":{kind}"

    def add_class(self, name: str, span: Span, start_line: int, nested: bool, plain: bool) -> None:
        """Queue a Class node."""
        line, end_line, length = span
        self.stats.register_class(
            name=name, file_path=self.batch.file_path, line=line, is_test=self.is_test, is_example=self.is_example)
        self.batch.add(
            NODES, MERGE_CLASS.format(labels=self.labels("Class")), name=name, line=line, start_line=start_line,
            end_line=end_line, length=length, nested=nested, plain=plain,
        )

    def add_function(self, name: str, owner: str | None, span: Span, start_line: int, parent_line: int) -> str:
        """Queue a Function node, contained by its class when it is a method; return its full name."""
        line, end_line, length = span
        full_name = f"{owner}.{name}" if owner else name
        self.stats.register_function(
            name=full_name, file_path=self.batch.file_path, line=line, is_test=self.is_test, is_reference=False,
            length=length,
        )
        labels = self.labels("Function")
        if name == MAIN_FUNCTION:
            labels += ":MainFunction"
        if owner:
            labels += ":ClassFunction"
        self.batch.add(
            NODES, MERGE_FUNCTION.format(labels=labels), name=full_name, line=line, start_line=start_line,
            end_line=end_line, length=length, parent_line=parent_line,
        )
        if owner:
            self.batch.add(
                LINKS, CONTAIN_METHOD, color=COLOR_CLASS_CONTAINS, class_name=owner, func_name=full_name, line=line)
        return full_name

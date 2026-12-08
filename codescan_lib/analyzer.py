import ast
from typing import Any

from .analyzer_calls import CallsMixin
from .analyzer_constants import ConstantsMixin
from .analyzer_imports import ImportsMixin
from .analyzer_scope import ScopeMixin
from .bindings import scan_module
from .call_names import deferred_nodes, import_origins, keeps_class
from .complexity import mark_complexity
from .constants import SCOPE_CLASS, SCOPE_FUNCTION, SCOPE_MODULE
from .coverage_links import link_tests
from .definition_writes import DefinitionWriter
from .forwarders import mark_forwarder
from .graph_batch import GraphBatch
from .stats_collector import StatsCollector
from .utils import first_line, is_example_file, node_span


class CodeAnalyzer(CallsMixin, ConstantsMixin, ImportsMixin, ScopeMixin):
    """Walks one file's AST and queues its classes, functions, constants, calls and imports for the graph."""

    def __init__(
        self,
        file_path: str,
        session: Any,
        is_test_file: bool = False,
        stats_collector: StatsCollector | None = None,
        skip_dunder_methods: bool = True,
        project_roots: set[str] | None = None,
    ) -> None:
        self.file_path: str = file_path
        self.session: Any = session
        self.current_class: str | None = None
        self.current_function: str | None = None
        self.current_function_line: int = -1  # tells apart same-named functions in one file
        self.is_test_file: bool = is_test_file
        self.is_example_file: bool = is_example_file(file_path)
        self.current_scope: str = SCOPE_MODULE
        self.skip_dunder_methods: bool = skip_dunder_methods
        self.batch = GraphBatch(file_path)  # this file's writes, sent by flush()
        self.project_roots: set[str] = project_roots or set()  # top-level packages and modules of the scan
        self.external_names: set[str] = set()  # names this file imported from outside the project
        self.import_bindings: dict[str, str] = {}  # names this file imported from the project -> dotted name
        self.module_rebound: set[str] = set()  # see CallsMixin
        self.module_unstable: set[str] = set()
        self.scopes: list[tuple[set[str], set[str]]] = []
        self.origins: dict[str, str] = {}
        self.deferred: set[int] = set()
        self.class_outer_imports: list[tuple[set[str], dict[str, str]]] = []  # imports outside each open class
        self.blocked_names: set[str] = set()
        self.enclosing_bound: set[str] = set()
        self.sole_bindings: set[str] = set()
        self.instances: dict[str, tuple[str, int]] = {}

        # Use provided stats collector or create a new one
        self.stats: StatsCollector = (
            stats_collector if stats_collector is not None else StatsCollector()
        )
        self.definitions = DefinitionWriter(self.batch, self.stats, is_test_file, self.is_example_file)

    def _visit_all(self, nodes: list[Any]) -> None:
        for child in nodes:
            self.visit(child)

    def visit_Module(self, node: ast.Module) -> None:
        """Scan the module's bindings and exports, then visit its body."""
        scan = scan_module(node)
        self.module_rebound = scan.untrusted()
        self.blocked_names = set(self.module_rebound)  # module-level calls trust what a function would
        self.module_unstable, self.deferred, self.origins = scan.unstable(), deferred_nodes(node), import_origins(node)
        self.record_exports(scan, node)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Queue a Class node, then visit the class body in its own scope."""
        self.definitions.add_class(
            node.name, node_span(node), first_line(node), nested=self.current_scope != SCOPE_MODULE,
            plain=keeps_class(node.decorator_list, self.external_names - self.blocked_names, self.origins),
        )

        # Decorators and base classes run in the enclosing scope; the body in the class's
        self._visit_all([*node.decorator_list, *node.bases, *node.keywords])
        # A class body is invisible to its methods, and to the classes inside it: they see what is outside it
        outside = (
            self.class_outer_imports[-1] if self.current_scope == SCOPE_CLASS
            else (set(self.external_names), dict(self.import_bindings))
        )
        with self._scope(SCOPE_CLASS, node.name, self.current_function, self.current_function_line), \
                self._class_bindings(node):
            self.class_outer_imports.append(outside)
            try:
                self._visit_all(node.body)
            finally:
                self.class_outer_imports.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        """Queue a Function node (skipping dunder methods when asked), then visit the body in its own scope."""
        name = node.name
        if self.skip_dunder_methods and name.startswith("__") and name.endswith("__"):
            self.record_skipped_imports(node)
            return

        line = node.lineno
        owner = self.current_class if self.current_scope == SCOPE_CLASS else None
        full_name = self.definitions.add_function(
            name, owner, node_span(node), first_line(node), self.current_function_line)

        # Decorators, defaults and annotations run in the enclosing scope; the body in the function's
        self._visit_all([*node.decorator_list, node.args])
        if node.returns:
            self.visit(node.returns)
        outside = self.class_outer_imports[-1] if owner else None
        with self._scope(SCOPE_FUNCTION, self.current_class, full_name, line, outside), self._bindings(node):
            mark_forwarder(self.batch, node, full_name, line, owner is not None, self.external_names)
            mark_complexity(self.batch, node, full_name, line)
            self._visit_all(node.body)

    visit_AsyncFunctionDef = visit_FunctionDef

    def flush(self) -> None:
        """Write everything this file defines to the graph."""
        self.batch.flush(self.session)

    def process_test_relationships(self, custom_patterns: dict[str, Any] | None = None) -> None:
        """Relate test code to production code. Called at the end of analyze_file for test files."""
        if self.is_test_file:
            prefixes = (custom_patterns or {}).get("test_funcs")
            link_tests(self.session, prefixes)

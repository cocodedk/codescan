import builtins
import os

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Neo4j connection details
NEO4J_HOST = os.getenv("NEO4J_HOST", "localhost")
NEO4J_PORT_BOLT = os.getenv("NEO4J_PORT_BOLT", "7600")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
NEO4J_URI = f"bolt://{NEO4J_HOST}:{NEO4J_PORT_BOLT}"

# Test detection configuration
TEST_DIR_PATTERNS = os.getenv("TEST_DIR_PATTERNS", "tests/,test/,testing/").split(",")
TEST_FILE_PATTERNS = os.getenv("TEST_FILE_PATTERNS", "test_*.py,*_test.py").split(",")
TEST_FUNCTION_PREFIXES = os.getenv("TEST_FUNCTION_PREFIXES", "test_").split(",")
TEST_CLASS_PATTERNS = os.getenv("TEST_CLASS_PATTERNS", "Test*,*Test").split(",")

# Directories to ignore during analysis
IGNORE_DIRS = ['.git', '__pycache__', 'drp_venv', 'venv', '.venv', 'node_modules', 'build', 'dist', '.cache']
# Next.js build output and test coverage reports, ignored as well when a scan reads JavaScript or TypeScript
JS_IGNORE_DIRS = ['.next', 'coverage']

# Set of built-in functions to ignore
BUILTIN_FUNCTIONS = set(dir(builtins))

# Edge colours used when writing relationships to the graph
COLOR_CALLS = "#FF9800"
COLOR_CLASS_CONTAINS = "#9C27B0"
COLOR_DEFINES = "#E91E63"
COLOR_IMPORTS = "#4CAF50"
COLOR_TESTS = "#3F51B5"
COLOR_FILE_CONTAINS = "#2196F3"
COLOR_IMPORTS_MODULE = "#00BCD4"

TYPE_CHECKING_NAME = "TYPE_CHECKING"
TYPE_CHECKING_MODULES = {"typing", "typing_extensions"}  # the modules whose TYPE_CHECKING is the real one

# How a TESTS edge was found
TEST_METHOD_NAMING = "naming_pattern"
TEST_METHOD_CALL = "call"

# Where the analyzer is while it walks a file; stored on Constant nodes as `scope`
SCOPE_MODULE = "module"
SCOPE_CLASS = "class"
SCOPE_FUNCTION = "function"

# The shape of a call, stored on CALLS edges as `kind`
BARE_CALL = "bare"
SELF_CALL = "self"
ATTR_CALL = "attr"

# Receivers that make `receiver.name()` a self call
RECEIVER_SELF = "self"
RECEIVER_CLS = "cls"
SELF_NAMES = (RECEIVER_SELF, RECEIVER_CLS)

# What kind of file a scanned file is (the keys of the by-type counts)
FILE_TYPE_PRODUCTION = "production"
FILE_TYPE_TEST = "test"
FILE_TYPE_EXAMPLE = "example"

# The element counts a scan reports
STAT_CLASSES = "classes"
STAT_FUNCTIONS = "functions"
STAT_CONSTANTS = "constants"
STAT_CALLS = "calls"
STAT_IMPORTS = "imports"
STAT_REFERENCE_FUNCTIONS = "reference_functions"
STAT_TEST_FUNCTIONS = "test_functions"
STAT_TEST_CLASSES = "test_classes"

# Decorators known to return the class they decorate (by the module that defines them): a call to such a class builds it
CLASS_PRESERVING_DECORATORS = {
    "dataclasses.dataclass", "functools.total_ordering", "typing.final", "typing.runtime_checkable", "enum.unique",
}

# blast_radius: how many caller steps the walk takes, and how many rows each list keeps
BLAST_RADIUS_MAX_DEPTH = 10
BLAST_RADIUS_LIMIT = 200
# What an affected row is (`kind`), and how a test whose own lines changed was found (`found_by`)
KIND_FUNCTION = "function"
KIND_MODULE = "module"
FOUND_BY_CHANGED = "changed"
INIT_METHOD = "__init__"  # a range in a class's __init__ changes the class too

# The language of a scanned file, stored on File nodes as `language`
LANGUAGE_PYTHON = "python"
LANGUAGE_JAVASCRIPT = "javascript"
LANGUAGE_TYPESCRIPT = "typescript"
LANGUAGES = (LANGUAGE_PYTHON, LANGUAGE_JAVASCRIPT, LANGUAGE_TYPESCRIPT)  # what a scan reads unless told fewer
PYTHON_EXTENSIONS = (".py",)
# The tree-sitter grammar that reads each JavaScript and TypeScript extension, in this order, and the files skipped
GRAMMAR_JAVASCRIPT = "javascript"
GRAMMAR_TYPESCRIPT = "typescript"
GRAMMAR_TSX = "tsx"
JS_EXTENSIONS = {
    ".js": GRAMMAR_JAVASCRIPT, ".mjs": GRAMMAR_JAVASCRIPT, ".cjs": GRAMMAR_JAVASCRIPT, ".jsx": GRAMMAR_JAVASCRIPT,
    ".ts": GRAMMAR_TYPESCRIPT, ".mts": GRAMMAR_TYPESCRIPT, ".cts": GRAMMAR_TYPESCRIPT, ".tsx": GRAMMAR_TSX,
}
GRAMMAR_LANGUAGES = {
    GRAMMAR_JAVASCRIPT: LANGUAGE_JAVASCRIPT, GRAMMAR_TYPESCRIPT: LANGUAGE_TYPESCRIPT, GRAMMAR_TSX: LANGUAGE_TYPESCRIPT,
}
SKIPPED_FILE_PATTERNS = ("*.d.ts", "*.min.js", "*.min.mjs", "*.min.cjs")  # type declarations and minified bundles

# The tree-sitter node types and fields the JavaScript and TypeScript walk reads
JS_NAME_FIELD = "name"
JS_PROPERTY_FIELD = "property"  # a JavaScript class field's name (TypeScript calls it `name`)
JS_BODY_FIELD = "body"
JS_PARAMETERS_FIELD = "parameters"  # absent on a one-identifier arrow such as `x => x`
JS_OPERATOR_FIELD = "operator"
JS_FUNCTION_DECLARATIONS = ("function_declaration", "generator_function_declaration")
JS_ARROW = "arrow_function"  # the only function value a class field makes a method
JS_FUNCTION_VALUES = (JS_ARROW, "function_expression", "generator_function")
JS_METHOD = "method_definition"
JS_FUNCTIONS = (*JS_FUNCTION_DECLARATIONS, *JS_FUNCTION_VALUES, JS_METHOD)
JS_CLASS_DECLARATIONS = ("class_declaration", "abstract_class_declaration")
JS_SCOPES = frozenset((*JS_FUNCTIONS, *JS_CLASS_DECLARATIONS))  # a class declared inside one of these is nested
JS_CLASS_BODY = "class_body"
JS_CLASS_FIELDS = ("field_definition", "public_field_definition")
JS_VARIABLE = "variable_declarator"
JS_IDENTIFIER = "identifier"
JS_EXPORT = "export_statement"
JS_DEFAULT_KEYWORD = "default"  # the keyword token of an `export default` statement
JS_DEFAULT_NAME = "default"  # the name of an anonymous `export default` function
JS_IF = "if_statement"
JS_ELSE = "else_clause"
JS_LOOPS = ("for_statement", "for_in_statement", "while_statement", "do_statement")  # `for_in` covers for...of
# Each of these adds one path, as do the logical operators; each block opens a level one deeper
JS_BRANCHES = (JS_IF, *JS_LOOPS, "switch_case", "catch_clause", "ternary_expression")
JS_BINARY = "binary_expression"
JS_LOGICAL_OPERATORS = ("&&", "||", "??")
JS_BLOCKS = (JS_IF, *JS_LOOPS, "try_statement", "switch_statement")
MAIN_FUNCTION = "main"  # a function of this name gets the MainFunction label

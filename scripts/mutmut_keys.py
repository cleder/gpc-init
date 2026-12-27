# ruff: noqa: INP001
"""What the mutmut state helper keys its records on: names, hashes and settings."""

import ast
import hashlib
import json
import re
import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

# Settings that choose which tests run, not which mutants exist.
TEST_SELECTION_KEYS = frozenset(
    {"pytest_add_cli_args_test_selection", "pytest_add_cli_args", "tests_dir"},
)
CLASS_SEPARATOR = "ǁ"
FNV_OFFSET = 0x811C9DC5
FNV_PRIME = 0x01000193
MASK_32 = 0xFFFFFFFF
MUTANT = re.compile(r"^(?P<module>.+)\.(?P<base>[^.]+)__mutmut_(?P<number>\d+)$")


class StateError(Exception):
    """The request or the stored state cannot be used."""


def fnv1a32(names: Iterable[str]) -> int:
    """Return FNV-1a 32 over the UTF-8 bytes of the sorted names joined by newlines."""
    value = FNV_OFFSET
    for byte in "\n".join(sorted(names)).encode():
        value = ((value ^ byte) * FNV_PRIME) & MASK_32
    return value


def blob_hash(path: Path) -> str:
    """Return the git blob hash of a file, as ``git hash-object`` prints it."""
    data = path.read_bytes()
    header = f"blob {len(data)}\0".encode()
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


@dataclass(frozen=True)
class MutantRef:
    """The parts of a mutmut mutant name."""

    module: str
    class_name: str | None
    function: str
    number: int


def parse_mutant(name: str) -> MutantRef:
    """Split ``pkg.mod.x_fn__mutmut_3`` or ``pkg.mod.xǁClassǁfn__mutmut_3``."""
    match = MUTANT.match(name)
    if match is None:
        raise _not_a_mutant(name)
    base, number = match["base"], int(match["number"])
    if base.startswith(f"x{CLASS_SEPARATOR}"):
        _, class_name, *function = base.split(CLASS_SEPARATOR)
        return MutantRef(
            match["module"], class_name, CLASS_SEPARATOR.join(function), number
        )
    if base.startswith("x_"):
        return MutantRef(match["module"], None, base[2:], number)
    raise _not_a_mutant(name)


def _not_a_mutant(name: str) -> StateError:
    return StateError(f"not a mutmut mutant name: {name}")


def mutant_sort_key(name: str) -> tuple[str, str, str, int]:
    """Order mutants by module, class, function and mutant number."""
    ref = parse_mutant(name)
    return (ref.module, ref.class_name or "", ref.function, ref.number)


def _scope(tree: ast.Module, class_name: str | None) -> list[ast.stmt]:
    """Return the statements a function is looked up in: the module or one class."""
    if class_name is None:
        return tree.body
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            return node.body
    return []


def _shape(value: object) -> object:
    """
    Describe a syntax tree without the fields that hold nothing.

    ``ast.dump`` differs between Python versions, which add fields and change
    whether empty ones are printed. Stored hashes must not.
    """
    if isinstance(value, ast.AST):
        fields = (
            (name, _shape(child))
            for name, child in ast.iter_fields(value)
            if child is not None and child != []
        )
        return (type(value).__name__, *fields)
    if isinstance(value, list):
        return [_shape(item) for item in value]
    return value


def function_hash(source: str, class_name: str | None, function: str) -> str | None:
    """Hash one function's syntax tree, so layout and comments do not matter."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in _scope(tree, class_name):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and (
            node.name == function
        ):
            return hashlib.sha256(repr(_shape(node)).encode()).hexdigest()
    return None


def config_hash(config: Mapping[str, Any]) -> str:
    """Hash the mutation settings, leaving out the test selection."""
    kept = {k: v for k, v in config.items() if k not in TEST_SELECTION_KEYS}
    text = json.dumps(kept, sort_keys=True, default=str)
    return hashlib.sha256(text.encode()).hexdigest()


DEFAULT_MAX_ATTEMPTS = 2
# Bounds the batch of names an agent has to copy.
DEFAULT_MAX_MUTANTS = 50


@dataclass(frozen=True)
class Settings:
    """The workflow's budgets."""

    max_attempts: int = DEFAULT_MAX_ATTEMPTS
    max_mutants_per_pass: int = DEFAULT_MAX_MUTANTS


@dataclass(frozen=True)
class Context:
    """Everything a decision depends on besides the mutants themselves."""

    root: Path
    mutmut_version: str
    today: str
    settings: Settings
    config_hash: str


def _is_positive_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _positive(table: Mapping[str, Any], key: str) -> int | None:
    value = table.get(key)
    if value is None:
        return None
    if not _is_positive_int(value):
        msg = f"[tool.mutmut-workflow] {key} must be a positive integer"
        raise StateError(msg)
    return cast("int", value)


def load_context(root: Path, *, mutmut_version: str, today: str) -> Context:
    """Read the budgets and the mutation settings from ``pyproject.toml``."""
    path = root / "pyproject.toml"
    tool: dict[str, Any] = {}
    if path.is_file():
        tool = tomllib.loads(path.read_text(encoding="utf-8")).get("tool", {})
    workflow = tool.get("mutmut-workflow", {})
    settings = Settings(
        max_attempts=_positive(workflow, "max_attempts_per_mutant")
        or DEFAULT_MAX_ATTEMPTS,
        max_mutants_per_pass=_positive(workflow, "max_mutants_per_pass")
        or DEFAULT_MAX_MUTANTS,
    )
    return Context(
        root=root,
        mutmut_version=mutmut_version,
        today=today,
        settings=settings,
        config_hash=config_hash(tool.get("mutmut", {})),
    )

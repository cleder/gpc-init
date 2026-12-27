#!/usr/bin/env python3
"""
Run a project's tests where mutmut runs them, before mutmut does.

mutmut runs the tests inside ``mutants/``, which holds only the source paths, the
``also_copy`` entries and a fixed list of files. A test that reads any other file
passes from the project root and fails there. This builds the same copy, without
mutating anything, and runs the selected tests in it twice in one process, as
mutmut's stats and clean sessions do::

    mutmut_preflight.py --root <project>

Run it with the project's own Python. It prints pytest's output and exits with
its status. The list of copied files follows mutmut 3.10.
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

PREFIX = ".mutmut-preflight-"
ALWAYS_COPIED = (
    "tests",
    "test",
    "setup.cfg",
    "pyproject.toml",
    "uv.lock",
    "poetry.lock",
    "Pipfile.lock",
    "pdm.lock",
)
# Where mutmut imports the mutated code from, inside its copy.
IMPORT_ROOTS = (".", "src", "source")
TWICE = """\
import sys
sys.path[:0] = {paths!r}
import pytest
args = sys.argv[1:]
sys.exit(max(pytest.main(args), pytest.main(args)))
"""


def _guess_source_paths(root: Path) -> list[str]:
    """Return the source path mutmut assumes when none is configured."""
    name = root.resolve().name
    folders = ["lib", "src", name]
    folders += [name.replace(old, new) for new in ("_", "") for old in ("-", " ")]
    found = [folder for folder in folders if (root / folder).is_dir()]
    return found[:1] or [f"{name}.py"]


def _copied_entries(root: Path, config: Mapping[str, Any]) -> list[str]:
    """Return what mutmut copies into ``mutants/``."""
    sources = (
        config.get("source_paths")
        or config.get("paths_to_mutate")
        or _guess_source_paths(root)
    )
    root_tests = [path.name for path in root.glob("test*.py")]
    return [*sources, *config.get("also_copy", []), *ALWAYS_COPIED, *root_tests]


def _copy(root: Path, entry: str, target: Path) -> None:
    source, destination = root / entry, target / entry
    if not source.exists():
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(
            source,
            destination,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", f"{PREFIX}*"),
        )
    else:
        shutil.copy2(source, destination)


def run_sessions(root: Path) -> int:
    """Copy the project as mutmut would and run the selected tests in the copy."""
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    config = tomllib.loads(text).get("tool", {}).get("mutmut", {})
    selection = [
        *config.get("pytest_add_cli_args_test_selection", []),
        *config.get("tests_dir", []),
    ]
    # Inside the project, as mutants/ is, so tests find the same parents.
    with tempfile.TemporaryDirectory(prefix=PREFIX, dir=root) as made:
        target = Path(made).resolve()
        for entry in _copied_entries(root, config):
            _copy(root, entry, target)
        paths = [str(target / p) for p in IMPORT_ROOTS if (target / p).is_dir()]
        command = [sys.executable, "-c", TWICE.format(paths=paths), *selection]
        done = subprocess.run(  # noqa: S603
            [*command, "-q", "-p", "no:randomly"],
            cwd=target,
            check=False,
        )
    return done.returncode


def main(argv: list[str] | None = None) -> int:
    """Run the sessions of one project."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    return run_sessions(parser.parse_args(argv).root)


if __name__ == "__main__":
    sys.exit(main())

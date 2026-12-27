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
its status. What is copied and how pytest is called follow mutmut 3.10.
"""

import argparse
import configparser
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Iterator, Mapping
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
# As mutmut does, the project's own source folders are taken off the path.
TWICE = """\
import os, sys
sys.path = [p for p in sys.path if os.path.realpath(p) not in {originals!r}]
sys.path[:0] = {paths!r}
import pytest
sys.exit(max(pytest.main({stats!r}), pytest.main({clean!r})))
"""
# What mutmut passes to every session before and after the test selection.
BEFORE = ["--rootdir=.", "--tb=native", "-x", "-q"]
PLUGINS_OFF = ["-p", "no:randomly", "-p", "no:random-order"]


def _config(root: Path) -> Mapping[str, Any]:
    """Read mutmut's settings from ``pyproject.toml``, or else ``setup.cfg``."""
    path = root / "pyproject.toml"
    if path.is_file():
        tool = tomllib.loads(path.read_text(encoding="utf-8")).get("tool", {})
        if "mutmut" in tool:
            return tool["mutmut"]
    parser = configparser.ConfigParser()
    parser.read(root / "setup.cfg", encoding="utf-8")
    if not parser.has_section("mutmut"):
        return {}
    items = parser.items("mutmut")
    return {key: [line for line in value.split("\n") if line] for key, value in items}


def _guess_source_paths(root: Path) -> list[str]:
    """Return the source path mutmut assumes when none is configured."""
    name = root.resolve().name
    folders = ["lib", "src", name]
    folders += [name.replace(old, new) for new in ("_", "") for old in ("-", " ")]
    found = [folder for folder in folders if (root / folder).is_dir()]
    return found[:1] or [f"{name}.py"]


def _source_files(root: Path, entry: str) -> Iterator[Path]:
    """Return the files mutmut copies for a source path: linked folders are left."""
    if (root / entry).is_file():
        yield root / entry
        return
    for folder, subfolders, files in os.walk(root / entry):
        subfolders[:] = [s for s in subfolders if not s.startswith(PREFIX)]
        yield from (Path(folder) / name for name in files)


def _copy_sources(root: Path, config: Mapping[str, Any], target: Path) -> None:
    sources = (
        config.get("source_paths")
        or config.get("paths_to_mutate")
        or _guess_source_paths(root)
    )
    for entry in sources:
        for path in _source_files(root, entry):
            destination = target / path.relative_to(root)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, destination)


def _copy_also(root: Path, entry: str, target: Path) -> None:
    """Copy an ``also_copy`` entry: mutmut makes no folder for a single file."""
    source, destination = root / entry, target / entry
    if source.is_dir():
        ignore = shutil.ignore_patterns(f"{PREFIX}*")
        shutil.copytree(source, destination, dirs_exist_ok=True, ignore=ignore)
    elif source.is_file():
        shutil.copy2(source, destination)


def _build_copy(root: Path, config: Mapping[str, Any], target: Path) -> str:
    """Fill ``target`` as mutmut fills ``mutants/``; return why that failed."""
    # A run that is killed leaves the copy behind; git must not pick it up.
    (target / ".gitignore").write_text("*\n", encoding="utf-8")
    _copy_sources(root, config, target)
    root_tests = [path.name for path in root.glob("test*.py")]
    for entry in [*config.get("also_copy", []), *ALWAYS_COPIED, *root_tests]:
        try:
            _copy_also(root, entry, target)
        except FileNotFoundError:
            return (
                f"also_copy: mutmut cannot copy {entry}, its folder is not in "
                "mutants/. List the folder instead."
            )
    return ""


def _sessions(root: Path, config: Mapping[str, Any], target: Path) -> str:
    """Return the program that runs the stats and the clean session in the copy."""
    selection = [
        *config.get("pytest_add_cli_args_test_selection", []),
        *config.get("tests_dir", []),
    ]
    stats, clean = (
        [
            *BEFORE,
            *PLUGINS_OFF,
            *selection,
            *config.get(f"pytest_add_cli_args_{run}", []),
            *config.get("pytest_add_cli_args", []),
        ]
        for run in ("stats_run", "clean_run")
    )
    return TWICE.format(
        originals={os.path.realpath(root / p) for p in IMPORT_ROOTS},
        paths=[str(target / p) for p in IMPORT_ROOTS if (target / p).is_dir()],
        stats=stats,
        clean=clean,
    )


def run_sessions(root: Path) -> int:
    """Copy the project as mutmut would and run the selected tests in the copy."""
    config = _config(root)
    # Inside the project, as mutants/ is, so tests find the same parents.
    with tempfile.TemporaryDirectory(prefix=PREFIX, dir=root) as made:
        target = Path(made).resolve()
        problem = _build_copy(root, config, target)
        if problem:
            print(problem)  # noqa: T201
            return 1
        done = subprocess.run(  # noqa: S603
            [sys.executable, "-c", _sessions(root, config, target)],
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

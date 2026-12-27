"""Fixtures shared by the tests of scripts/mutmut_state.py."""

import importlib.util
import sys
from collections.abc import Mapping
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SCRIPT = Path(__file__).parents[2] / "scripts" / "mutmut_state.py"

SOURCE = """\
def fn(x):
    return x + 1


def other(y):
    return y * 2


class Box:
    def put(self, z):
        return z
"""

PYPROJECT = """\
[tool.mutmut]
source_paths = ["pkg/"]
also_copy = ["data"]
pytest_add_cli_args_test_selection = ["tests/"]

[tool.mutmut-workflow]
max_attempts_per_mutant = 2
"""


@pytest.fixture(scope="session")
def ms() -> ModuleType:
    """Load scripts/mutmut_state.py, which is not an importable package."""
    # Running the script puts its directory on the path; loading it by file does not.
    sys.path.insert(0, str(SCRIPT.parent))
    spec = importlib.util.spec_from_file_location("mutmut_state", SCRIPT)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def module_source() -> str:
    """Return the source of the module the mutants belong to."""
    return SOURCE


@pytest.fixture
def pyproject() -> str:
    """Return the project's pyproject.toml."""
    return PYPROJECT


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """Create a small project with one module and one library file."""
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "mod.py").write_text(SOURCE, encoding="utf-8")
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "yaml.py").write_text("a = 1\nb = 2\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    return tmp_path


class StateHarness:
    """The helper module, a project and the factories the tests build requests with."""

    def __init__(self, ms: ModuleType, root: Path) -> None:
        """Bind the helper module and the project it runs against."""
        self.ms = ms
        self.root = root

    def command(self, command: str, **payload: object) -> dict[str, Any]:
        """Run one command of the helper's command line interface."""
        out: dict[str, Any] = self.ms.run_command(
            command,
            self.root,
            {"mutmut_version": "3.8.1", **payload},
            today="2026-11-25",
        )
        return out

    def snapshot(self, label: str, statuses: Mapping[str, str]) -> dict[str, Any]:
        """Snapshot a fake ``mutmut results`` that reports these statuses."""
        lines = "".join(f"    {name}: {status}\n" for name, status in statuses.items())
        (self.root / "results.txt").write_text(lines, encoding="utf-8")
        mutmut = self.root / "fake-mutmut"
        mutmut.write_text(
            f"#!{sys.executable}\nprint(open('results.txt').read(), end='')\n",
            encoding="utf-8",
        )
        mutmut.chmod(0o755)
        return self.command("snapshot", label=label, mutmut=str(mutmut))

    def ctx(self, version: str = "3.8.1") -> Any:
        """Return the helper's context for this project."""
        return self.ms.load_context(
            self.root,
            mutmut_version=version,
            today="2026-11-25",
        )

    def analysis(self, mutant: str, outcome: str, **kwargs: object) -> Any:
        """Return one analysis verdict; a missing test states a rule by default."""
        if outcome == "missing_test":
            kwargs.setdefault("business_rule", "a blocked app must stay blocked")
        return self.ms.Analysis(mutant=mutant, outcome=outcome, **kwargs)

    def run(self, gaps: list[str], analyses: list[Any], **kwargs: object) -> Any:
        """Return one workflow pass, with quiet defaults."""
        values: dict[str, object] = {
            "gaps": gaps,
            "analyses": analyses,
            "written": [],
            "write_failures": {},
            "config_problems": [],
            "unanalyzed": [],
            "verify_ok": True,
            "status": {},
        }
        values.update(kwargs)
        return self.ms.Run(**values)

    def attempt(self, mutant: str, status: str = "survived") -> dict[str, Any]:
        """Run one pass in which a test was written for `mutant`."""
        analysis = self.analysis(
            mutant,
            "missing_test",
            test_file="tests/t.py",
            test_name="t",
        )
        summary: dict[str, Any] = self.ms.record(
            self.ctx(),
            self.run([mutant], [analysis], written=[mutant], status={mutant: status}),
        )
        return summary


@pytest.fixture
def state(ms: ModuleType, root: Path) -> StateHarness:
    """Return the harness for a fresh project."""
    return StateHarness(ms, root)

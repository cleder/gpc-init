"""Tests for scripts/mutmut_preflight.py: the tests run where mutmut runs them."""

import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[2] / "scripts" / "mutmut_preflight.py"
SELECTION = 'pytest_add_cli_args_test_selection = ["tests/"]\n'
READS_DATA = """\
from pathlib import Path


def test_reads_data():
    assert (Path(__file__).parents[1] / "data.txt").read_text() == "a"
"""


class Project:
    """A small project whose tests the script runs."""

    def __init__(self, root: Path) -> None:
        """Start with an empty project."""
        self.root = root

    def write(self, name: str, text: str) -> None:
        """Write one file of the project."""
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def configure(self, mutmut: str) -> None:
        """Write the settings of ``[tool.mutmut]``."""
        self.write("pyproject.toml", f"[tool.mutmut]\n{SELECTION}{mutmut}")

    def preflight(self) -> subprocess.CompletedProcess[str]:
        """Run the script on the project."""
        return subprocess.run(  # noqa: S603
            [sys.executable, str(SCRIPT), "--root", str(self.root)],
            capture_output=True,
            text=True,
            check=False,
        )


@pytest.fixture
def project(tmp_path: Path) -> Project:
    """Return a project with one package and one data file."""
    made = Project(tmp_path)
    made.write("pkg/__init__.py", "VALUE = 1\n")
    made.write("data.txt", "a")
    made.configure('source_paths = ["pkg/"]\n')
    return made


def test_a_file_mutmut_does_not_copy_fails_the_tests(project: Project) -> None:
    project.write("tests/test_data.py", READS_DATA)

    done = project.preflight()

    assert done.returncode == 1
    assert "FileNotFoundError" in done.stdout


def test_a_file_listed_in_also_copy_is_there(project: Project) -> None:
    project.write("tests/test_data.py", READS_DATA)
    project.configure('source_paths = ["pkg/"]\nalso_copy = ["data.txt"]\n')

    done = project.preflight()

    assert done.returncode == 0, done.stdout


@pytest.mark.parametrize(
    ("folder", "settings"),
    [("pkg", 'source_paths = ["pkg/"]\n'), ("src/pkg", "")],
)
def test_the_code_is_imported_from_the_copy(
    folder: str, settings: str, project: Project
) -> None:
    project.write(f"{folder}/inner.py", "")
    project.configure(settings)
    project.write(
        "tests/test_where.py",
        "import pkg.inner\n\n\ndef test_where():\n"
        "    assert '.mutmut-preflight-' in pkg.inner.__file__\n",
    )

    done = project.preflight()

    assert done.returncode == 0, done.stdout


def test_the_tests_run_twice_in_one_process(project: Project) -> None:
    project.write(
        "tests/test_once.py",
        "import sys\n\n\ndef test_once():\n"
        "    assert not hasattr(sys, 'ran_before')\n"
        "    sys.ran_before = True\n",
    )

    done = project.preflight()

    assert done.returncode == 1


def test_the_copy_is_removed_afterwards(project: Project) -> None:
    project.write("tests/test_data.py", READS_DATA)

    project.preflight()

    assert list(project.root.glob(".mutmut-preflight-*")) == []

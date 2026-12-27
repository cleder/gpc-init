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


@pytest.mark.parametrize(
    "option",
    ["pytest_add_cli_args", "pytest_add_cli_args_clean_run"],
)
def test_the_tests_get_the_arguments_mutmut_passes(
    option: str, project: Project
) -> None:
    project.write("tests/slow/test_slow.py", "def test_slow():\n    assert False\n")
    project.write("tests/test_fast.py", "def test_fast():\n    pass\n")
    ignore = '["--ignore=tests/slow"]'
    settings = f'source_paths = ["pkg/"]\n{option} = {ignore}\n'
    if option == "pytest_add_cli_args_clean_run":
        settings += f"pytest_add_cli_args_stats_run = {ignore}\n"
    project.configure(settings)

    done = project.preflight()

    assert done.returncode == 0, done.stdout


def test_the_project_itself_cannot_be_imported(
    project: Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    project.write("helper.py", "")
    project.write(
        "tests/test_help.py", "import helper\n\n\ndef test_help():\n    pass\n"
    )
    monkeypatch.setenv("PYTHONPATH", str(project.root))

    done = project.preflight()

    assert "No module named 'helper'" in done.stdout


def test_a_linked_folder_in_a_source_path_is_not_copied(project: Project) -> None:
    project.write("shared/mod.py", "")
    (project.root / "pkg" / "linked").symlink_to(project.root / "shared")
    project.write(
        "tests/test_linked.py",
        "import pkg.linked.mod\n\n\ndef test_linked():\n    pass\n",
    )

    done = project.preflight()

    assert "No module named 'pkg.linked'" in done.stdout


def test_a_file_mutmut_has_no_folder_for_is_refused(project: Project) -> None:
    project.write("docs/spec.md", "a")
    project.configure('source_paths = ["pkg/"]\nalso_copy = ["docs/spec.md"]\n')

    done = project.preflight()

    assert done.returncode == 1
    assert "also_copy: mutmut cannot copy docs/spec.md" in done.stdout


def test_settings_in_setup_cfg_are_read(project: Project) -> None:
    project.write("pyproject.toml", "")
    project.write(
        "setup.cfg",
        "[mutmut]\nsource_paths = pkg/\nalso_copy = data.txt\n"
        "pytest_add_cli_args_test_selection = tests/\n",
    )
    project.write("tests/test_data.py", READS_DATA)

    done = project.preflight()

    assert done.returncode == 0, done.stdout


def test_the_copy_ignores_itself_in_git(project: Project) -> None:
    project.write(
        "tests/test_ignored.py",
        "from pathlib import Path\n\n\ndef test_ignored():\n"
        "    assert Path('.gitignore').read_text() == '*\\n'\n",
    )

    done = project.preflight()

    assert done.returncode == 0, done.stdout

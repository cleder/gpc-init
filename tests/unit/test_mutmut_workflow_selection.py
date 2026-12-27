"""Which test files the mutmut-kill-survivors workflow believes mutmut runs."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

WORKFLOW = (
    Path(__file__).parents[2] / ".claude" / "workflows" / "mutmut-kill-survivors.js"
)
NODE = shutil.which("node")


def _in_selection(
    file: str,
    selection: list[str],
    pytest_args: list[str] | None = None,
    root: str = "",
) -> bool:
    assert NODE
    source = WORKFLOW.read_text(encoding="utf-8")
    names = "addStep|normalPath|ignoreRules|globToRegExp|inSelection"
    functions = re.findall(
        rf"^function (?:{names})\(.*?\n}}\n",
        source,
        re.MULTILINE | re.DOTALL,
    )
    call = json.dumps([file, selection, pytest_args or [], root])
    script = "".join(functions) + f"console.log(inSelection(...{call}))"
    result = subprocess.run(  # noqa: S603
        [NODE, "-e", script],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip() == "true"


@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize(
    "options",
    [
        ["--ignore=tests/slow"],
        ["--ignore", "tests/slow"],
        ["--ignore=./tests/slow/"],
        ["--ignore=tests/slow/test_x.py"],
        ["--ignore-glob=*slow*"],
        ["--ignore-glob", "tests/sl?w"],
        ["--ignore-glob=*/test_x.py"],
        ["--ignore-glob=tests/[st]low/*"],
        ["--ignore-glob=tests/[!u]*/*"],
    ],
)
def test_an_ignored_test_file_is_outside_the_selection(options: list[str]) -> None:
    file = "tests/slow/test_x.py"

    assert not _in_selection(file, ["tests/", *options])
    assert not _in_selection(file, ["tests/"], options)


@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize(
    ("file", "selection"),
    [
        ("tests/unit/test_a.py", ["tests/", "--ignore=tests/slow"]),
        ("tests/slower/test_a.py", ["tests/", "--ignore=tests/slow"]),
        ("tests/unit/test_a.py", ["tests/", "--ignore-glob=slow*"]),
        # pytest collects what it is given by name, even when also told to ignore it.
        ("tests/slow/test_x.py", ["tests/slow", "--ignore=tests/slow"]),
        ("tests/slow/test_x.py", ["tests/slow/test_x.py", "--ignore=tests/slow"]),
    ],
)
def test_a_test_file_pytest_still_collects_is_in_the_selection(
    file: str,
    selection: list[str],
) -> None:
    assert _in_selection(file, selection)


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_the_value_of_an_ignore_option_is_not_a_selected_path() -> None:
    assert not _in_selection(
        "tests/slow/test_x.py", ["tests/unit", "--ignore", "tests/slow"]
    )


@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize(
    "options",
    [
        ["--deselect", "tests/slow/test_x.py"],
        ["--confcutdir", "tests"],
        ["-k", "tests"],
    ],
)
def test_the_value_of_an_extra_argument_is_not_a_selected_path(
    options: list[str],
) -> None:
    assert not _in_selection("tests/slow/test_x.py", ["tests/unit"], options)


@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize(
    "option",
    [
        "--ignore=/work/project/tests/slow",
        "--ignore=tests/unit/../slow",
        "--ignore=tests//slow",
        "--ignore-glob=/work/project/tests/slow*",
    ],
)
def test_an_ignored_path_is_matched_however_it_is_written(option: str) -> None:
    assert not _in_selection(
        "tests/slow/test_x.py", ["tests/"], [option], "/work/project"
    )


def test_the_preflight_reads_the_extra_pytest_arguments(tmp_path: Path) -> None:
    source = WORKFLOW.read_text(encoding="utf-8")
    snippet = re.search(r"CONFIG_SNIPPET = String\.raw`(.*?)`", source, re.DOTALL)
    assert snippet
    tmp_path.joinpath("pyproject.toml").write_text(
        '[tool.mutmut]\npytest_add_cli_args = ["--ignore=tests/slow"]\n',
        encoding="utf-8",
    )
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-c", snippet[1]],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )

    assert json.loads(result.stdout)["pytest_args"] == ["--ignore=tests/slow"]

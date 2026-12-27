"""The CLI output quoted in README.md matches what the CLI prints."""

import re
from pathlib import Path

import typer
from typer.testing import CliRunner

from pc_init.cli import app

README = Path(__file__).parents[2] / "README.md"


def _readme_block(first_line: str) -> str:
    """Return the body of the README ``text`` block that starts with ``first_line``."""
    blocks = re.findall(
        r"^```text\n(.*?)^```$",
        README.read_text(encoding="utf-8"),
        re.MULTILINE | re.DOTALL,
    )
    matches = [block for block in blocks if block.startswith(first_line)]
    assert len(matches) == 1, f"expected one README block starting {first_line!r}"
    return str(matches[0])


def _squash(text: str) -> str:
    return " ".join(text.split())


def _quoted_options() -> dict[str, str]:
    """Map each option in the README help block to its help text."""
    section = _readme_block("Usage: pc-init").split("Options:\n")[1]
    section = section.split("\nCommands:")[0]
    options: dict[str, str] = {}
    for entry in re.split(r"^  (?=--)", section, flags=re.MULTILINE)[1:]:
        match = re.match(
            r"(--[\w-]+)\s+(?:TEXT\s+|\[[\w|]+\]\s+)?(.*)", entry, re.DOTALL
        )
        assert match, f"cannot read README option: {entry!r}"
        name, help_text = match.groups()
        options[name] = _squash(re.sub(r"\[default: [^\]]*\]", "", help_text))
    return options


def _cli_options() -> dict[str, str]:
    """Map each option of the ``pc-init`` command to its help text."""
    command = typer.main.get_command(app)
    params = command.get_params(command.context_class(command))
    return {
        param.opts[0]: _squash(getattr(param, "help", "") or "") for param in params
    }


def test_help_options_match_the_cli() -> None:
    assert _quoted_options() == _cli_options()


def test_list_output_matches_the_cli() -> None:
    result = CliRunner().invoke(app, ["list"])

    assert result.exit_code == 0, result.output
    assert _readme_block("Languages:").strip() == result.output.strip()

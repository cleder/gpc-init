"""Check which staged files the bundled Agent Skills preset sends to LintLang."""

import os
import shutil
import subprocess
from pathlib import Path

import yaml

from pc_init.catalog import Catalog
from pc_init.generator import GenerationRequest, generate


def test_skill_lintlang_selects_staged_instructions(
    tmp_path: Path, fixtures_dir: Path
) -> None:
    git = shutil.which("git")
    prek = shutil.which("prek")
    assert git is not None
    assert prek is not None

    config_path = tmp_path / ".pre-commit-config.yaml"
    source = Path(__file__).resolve().parents[2]
    result = generate(
        GenerationRequest(langs=(), frameworks=("skill",), catalog=Catalog.load(source))
    )
    config = yaml.safe_load(result.content)
    repo = next(
        repo
        for repo in config["repos"]
        if repo["repo"] == "https://github.com/hermes-labs-ai/lintlang"
    )
    hook = next(hook for hook in repo["hooks"] if hook["id"] == "lintlang")

    # Dry-run the released selector and generated overrides as a local hook.
    # Update the manifest snapshot when the preset pins a new release.
    manifest_path = fixtures_dir / "lintlang" / f"{repo['rev']}.yaml"
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    config["repos"] = [{"repo": "local", "hooks": [manifest[0] | hook]}]
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")

    expected = {
        ".kiro/steering/nested/formatting.md",
        "nested/.windsurfrules",
        "nested/AGENTS.override.md",
        ".claude/rules/nested/formatting.md",
        ".github/agents/reviewer.agent.md",
    }
    staged = sorted(expected | {"notes.csv", "docs/reviewer.agent.md"})
    for name in (*staged, ".kiro/steering/unstaged.md", ".claude/rules/unstaged.md"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Keep headings short.\n", encoding="utf-8")

    subprocess.run(  # noqa: S603
        [git, "init", "--quiet", "--template="], cwd=tmp_path, check=True, timeout=30
    )
    subprocess.run(  # noqa: S603
        [git, "add", "--force", "--", *staged],
        cwd=tmp_path,
        check=True,
        timeout=30,
    )
    run = subprocess.run(  # noqa: S603
        [prek, "run", "--dry-run", "--verbose", "--color", "never", "lintlang"],
        cwd=tmp_path,
        env={**os.environ, "PREK_HOME": str(tmp_path / "prek-cache")},
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    selected = {
        line.removeprefix("  - ")
        for line in run.stdout.splitlines()
        if line.startswith("  - ")
    }
    assert selected == expected, run.stdout

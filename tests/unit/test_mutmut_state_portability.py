"""Tests for scripts/mutmut_state.py: state that other runs and machines read."""

import ast
from pathlib import Path
from typing import Any

import pytest

FN1 = "pkg.mod.x_fn__mutmut_1"
FN2 = "pkg.mod.x_fn__mutmut_2"
SCRIPT = Path(__file__).parents[2] / "scripts" / "mutmut_state.py"


def test_a_verdict_that_expires_during_the_pass_does_not_block_recording(
    state: Any,
) -> None:
    test_file = state.root / "tests.py"
    test_file.write_text("a = 1\n", encoding="utf-8")
    verdict = state.analysis(
        FN2,
        "test_design",
        evidence=["tests.py:1"],
    )
    state.ms.record(state.ctx(), state.run([FN2], [verdict]))
    state.snapshot("start", {FN1: "survived", FN2: "survived"})
    state.command("triage")
    test_file.write_text("a = 1\nb = 2\n", encoding="utf-8")

    reply = state.command(
        "record",
        analyses=[{"mutant": FN1, "outcome": "dead_code"}],
        written=[],
        write_failures={},
        config_problems=[],
        unanalyzed=[],
        verify_ok=True,
        verified=False,
    )

    assert reply["gaps"] == 2


def test_a_failed_verify_run_counts_no_attempt_for_a_failed_write(
    state: Any,
) -> None:
    analysis = state.analysis(FN1, "missing_test", test_file="t.py", test_name="t")

    state.ms.record(
        state.ctx(),
        state.run(
            [FN1],
            [analysis],
            write_failures={FN1: "the test failed against the original code"},
            verify_ok=False,
        ),
    )

    assert state.ms.load_records(state.root, "pkg.mod") == []


def test_the_function_hash_is_the_same_on_every_python(ms: Any) -> None:
    source = "def fn(x, *args):\n    return x + 1\n"

    assert ms.function_hash(source, None, "fn") == (
        "124e9e8d1bf687216a9caa3dd4fb352251ff09f0c32d778b9728d9e3a1e4d02f"
    )


@pytest.mark.parametrize(
    "name",
    [
        "mutmut_state",
        "mutmut_keys",
        "mutmut_relay",
        "mutmut_preflight",
    ],
)
def test_the_helper_parses_on_python_3_11(name: str) -> None:
    source = SCRIPT.with_name(f"{name}.py").read_text(encoding="utf-8")

    ast.parse(source, feature_version=(3, 11))


@pytest.mark.parametrize("cited", ["{root}/lib/yaml.py", "lib/yaml.py"])
def test_files_inside_the_project_are_stored_relative(cited: str, state: Any) -> None:
    path = cited.format(root=state.root)
    verdict = state.analysis(FN1, "equivalent", evidence=[f"see {path}:1"])

    state.ms.record(state.ctx(), state.run([FN1], [verdict]))

    [record] = state.ms.load_records(state.root, "pkg.mod")
    assert list(record.dependencies) == ["lib/yaml.py"]
    assert record.evidence == ["see lib/yaml.py:1"]


def test_files_in_the_home_directory_are_stored_without_its_name(
    state: Any, tmp_path_factory: pytest.TempPathFactory, monkeypatch: Any
) -> None:
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    (home / "typing.py").write_text("a = 1\n", encoding="utf-8")
    verdict = state.analysis(FN1, "equivalent", evidence=[f"{home}/typing.py:1"])

    state.ms.record(state.ctx(), state.run([FN1], [verdict]))

    [record] = state.ms.load_records(state.root, "pkg.mod")
    assert list(record.dependencies) == ["~/typing.py"]
    assert record.evidence == ["~/typing.py:1"]
    assert state.ms.Store(state.ctx()).current(FN1) is not None


def test_free_text_is_stored_without_the_home_directory_name(
    state: Any, tmp_path_factory: pytest.TempPathFactory, monkeypatch: Any
) -> None:
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    note = f"{home}/x.py failed in {home}. {state.root}/pkg/mod.py, not {home}-other"
    analysis = state.analysis(
        FN1,
        "missing_test",
        summary=note,
        business_rule=note,
        source=note,
        test_file="t.py",
        test_name="t",
    )

    state.ms.record(
        state.ctx(),
        state.run([FN1], [analysis], write_failures={FN1: note}),
    )

    [record] = state.ms.load_records(state.root, "pkg.mod")
    stored = f"~/x.py failed in ~. pkg/mod.py, not {home}-other"
    assert [record.summary, record.business_rule, record.source] == [stored] * 3
    assert [record.last_reason, record.history[0]["reason"]] == [stored] * 2


def test_a_project_reached_through_a_link_is_stored_relative(
    state: Any, tmp_path_factory: pytest.TempPathFactory
) -> None:
    link = tmp_path_factory.mktemp("links") / "project"
    link.symlink_to(state.root)
    verdict = state.analysis(FN1, "equivalent", evidence=[f"{link}/lib/yaml.py:1"])

    state.ms.record(state.ctx(), state.run([FN1], [verdict]))

    [record] = state.ms.load_records(state.root, "pkg.mod")
    assert list(record.dependencies) == ["lib/yaml.py"]
    assert record.evidence == ["lib/yaml.py:1"]

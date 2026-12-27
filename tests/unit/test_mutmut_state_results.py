"""Tests for scripts/mutmut_state.py: reading mutmut's results itself."""

import json
from typing import Any

import pytest

FN1 = "pkg.mod.x_fn__mutmut_1"
FN2 = "pkg.mod.x_fn__mutmut_2"
OTHER1 = "pkg.mod.x_other__mutmut_1"
CAUGHT = "pkg.mod.x_other__mutmut_2"
MANY = [f"pkg.mod.x_fn__mutmut_{n}" for n in range(1, 1001)]


def _record(state: Any, **overrides: object) -> dict[str, Any]:
    payload: dict[str, object] = {
        "analyses": [],
        "written": [],
        "write_failures": {},
        "config_problems": [],
        "unanalyzed": [],
        "verify_ok": True,
        "verified": False,
    }
    payload.update(overrides)
    out: dict[str, Any] = state.command("record", **payload)
    return out


def _missing_test(mutant: str) -> dict[str, str]:
    return {
        "mutant": mutant,
        "outcome": "missing_test",
        "test_file": "tests/t.py",
        "test_name": "t",
    }


def test_a_snapshot_answers_with_counts_and_no_names(state: Any) -> None:
    statuses = dict.fromkeys(MANY, "caught by type check")
    statuses[FN1] = "survived"
    statuses[OTHER1] = "no tests"

    out = state.snapshot("start", statuses)

    assert out == {
        "total": 1001,
        "gaps": 2,
        "counts": {"caught by type check": 999, "no tests": 1, "survived": 1},
        "checksum": state.ms.fnv1a32(["1001 2"]),
    }


def test_the_snapshot_directory_ignores_itself(state: Any) -> None:
    state.snapshot("start", {FN1: "survived"})

    assert (state.root / ".mutmut-run" / ".gitignore").read_text() == "*\n"


def test_a_mutmut_that_fails_is_refused(state: Any) -> None:
    with pytest.raises(state.ms.StateError, match="mutmut"):
        state.command("snapshot", label="start", mutmut="false")


def test_an_unknown_snapshot_label_is_refused(state: Any) -> None:
    with pytest.raises(state.ms.StateError, match="label"):
        state.command("snapshot", label="../x", mutmut="true")


def test_triage_without_a_snapshot_is_refused(state: Any) -> None:
    with pytest.raises(state.ms.StateError, match="snapshot"):
        state.command("triage")


def test_triage_returns_only_the_batch_and_counts_the_rest(state: Any) -> None:
    statuses = dict.fromkeys(MANY, "survived")
    statuses[FN2] = "no tests"
    state.snapshot("start", statuses)

    out = state.command("triage")

    batch = MANY[:50]
    assert out["to_analyze"] == {"names": batch, "checksum": state.ms.fnv1a32(batch)}
    assert out["no_tests"] == {"names": [FN2], "checksum": state.ms.fnv1a32([FN2])}
    assert out["counts"]["deferred"] == 950
    assert out["gaps"] == 1000


def test_record_without_a_fresh_run_keeps_the_starting_statuses(state: Any) -> None:
    state.snapshot("start", dict.fromkeys(MANY, "survived"))

    out = _record(state, unanalyzed=MANY[:50])

    assert out["counts"]["still_surviving"] == 1000
    assert out["counts"]["deferred"] == 950
    assert out["still_surviving"] == MANY[:50]
    assert out["counts"]["killed"] == 0


def test_record_takes_kills_from_the_fresh_run(state: Any) -> None:
    state.snapshot("start", {FN1: "survived", FN2: "survived", CAUGHT: "killed"})
    state.snapshot("targeted", {FN1: "killed", FN2: "killed", CAUGHT: "killed"})
    state.snapshot("fresh", {FN1: "killed", FN2: "survived", CAUGHT: "survived"})

    out = _record(
        state,
        analyses=[_missing_test(FN1), _missing_test(FN2)],
        written=[FN1, FN2],
        verified=True,
    )

    assert out["gaps"] == 2
    assert out["killed"] == [FN1]
    assert out["still_surviving"] == [FN2]
    assert out["new_gaps"] == [CAUGHT]
    assert out["contradictions"] == [
        {"name": FN2, "targeted": "killed", "fresh": "survived"},
    ]
    [record] = state.ms.load_records(state.root, "pkg.mod")
    assert (record.mutant, record.attempts) == (FN2, 1)


def test_the_record_reply_signs_its_counts(state: Any) -> None:
    state.snapshot("start", dict.fromkeys(MANY, "survived"))

    out = _record(state, unanalyzed=MANY[:50])

    signed = [f"{key}={count}" for key, count in out["counts"].items()]
    assert out["checksum"] == state.ms.fnv1a32([*signed, "gaps=1000"])


def test_a_mutmut_in_the_home_directory_is_found(state: Any, monkeypatch: Any) -> None:
    state.snapshot("start", {FN1: "survived"})
    monkeypatch.setenv("HOME", str(state.root))

    out = state.command("snapshot", label="start", mutmut="~/fake-mutmut")

    assert out["total"] == 1


def test_the_full_summary_is_written_to_disk(state: Any) -> None:
    state.snapshot("start", dict.fromkeys(MANY, "survived"))

    _record(state, unanalyzed=MANY[:50])

    path = state.root / ".mutmut-run" / "summary.json"
    assert len(json.loads(path.read_text())["still_surviving"]) == 1000


def test_record_claiming_a_fresh_run_without_one_is_refused(state: Any) -> None:
    state.snapshot("start", {FN1: "survived"})

    with pytest.raises(state.ms.StateError, match="fresh"):
        _record(state, unanalyzed=[FN1], verified=True)


def test_a_new_pass_forgets_the_previous_fresh_run(state: Any) -> None:
    state.snapshot("fresh", {FN1: "killed"})

    state.snapshot("start", {FN1: "survived"})

    with pytest.raises(state.ms.StateError, match="fresh"):
        _record(state, unanalyzed=[FN1], verified=True)


def test_a_mutmut_that_cannot_be_started_is_refused(state: Any) -> None:
    with pytest.raises(state.ms.StateError, match="could not run mutmut"):
        state.command("snapshot", label="start", mutmut="/no/such/mutmut")


def test_the_next_pass_takes_mutants_that_had_no_turn_yet(state: Any) -> None:
    statuses = dict.fromkeys(MANY, "survived")
    state.snapshot("start", statuses)
    dead = [{"mutant": name, "outcome": "dead_code"} for name in MANY[:49]]
    _record(state, analyses=dead, unanalyzed=[MANY[49]])

    state.snapshot("start", statuses)
    out = state.command("triage")

    assert out["to_analyze"]["names"] == MANY[50:100]


def test_mutants_come_round_again_when_all_had_a_turn(
    pyproject: str, state: Any
) -> None:
    (state.root / "pyproject.toml").write_text(
        pyproject + "max_mutants_per_pass = 1\n", encoding="utf-8"
    )
    batches = []

    for _ in range(3):
        state.snapshot("start", {FN1: "survived", FN2: "survived"})
        batch = state.command("triage")["to_analyze"]["names"]
        batches.append(batch)
        _record(state, unanalyzed=batch)

    assert batches == [[FN1], [FN2], [FN1]]


def test_a_killed_mutant_loses_its_past_turns(pyproject: str, state: Any) -> None:
    (state.root / "pyproject.toml").write_text(
        pyproject + "max_mutants_per_pass = 1\n", encoding="utf-8"
    )
    state.snapshot("start", {FN1: "survived"})
    _record(state, unanalyzed=[FN1])
    state.snapshot("start", {FN1: "killed", FN2: "survived"})
    _record(state, unanalyzed=[FN2])

    state.snapshot("start", {FN1: "survived", FN2: "survived"})

    assert state.command("triage")["to_analyze"]["names"] == [FN1]

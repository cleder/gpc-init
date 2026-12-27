"""Tests for scripts/mutmut_state.py: storage."""

import json
from typing import Any

FN1 = "pkg.mod.x_fn__mutmut_1"
FN2 = "pkg.mod.x_fn__mutmut_2"
OTHER1 = "pkg.mod.x_other__mutmut_1"
PUT1 = "pkg.mod.xǁBoxǁput__mutmut_1"


def test_state_is_one_file_per_module_and_survives_a_round_trip(state: Any) -> None:
    state.attempt(FN1)
    state.attempt(PUT1)
    path = state.root / ".mutmut-analysis" / "pkg.mod.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == 2
    assert [r["mutant"] for r in data["records"]] == [FN1, PUT1]
    assert path.read_text(encoding="utf-8").endswith("\n")


def test_migrating_v1_keeps_matching_records_and_drops_stale_ones(state: Any) -> None:
    mod_path = state.root / "pkg" / "mod.py"
    v1 = [
        {
            "mutant_name": FN1,
            "source_file": "pkg/mod.py",
            "file_hash": state.ms.blob_hash(mod_path),
            "equivalent_reason": "kept",
        },
        {
            "mutant_name": OTHER1,
            "source_file": "pkg/mod.py",
            "file_hash": "0" * 40,
            "equivalent_reason": "stale",
        },
    ]
    (state.root / ".mutmut-equivalents.json").write_text(
        json.dumps(v1), encoding="utf-8"
    )
    assert state.ms.migrate_v1(state.ctx()) == (1, 1)
    [record] = state.ms.load_records(state.root, "pkg.mod")
    assert (record.mutant, record.status, record.last_reason) == (
        FN1,
        "equivalent",
        "kept",
    )
    assert state.ms.triage(state.ctx(), [FN1]).equivalent == [FN1]


def test_the_cli_triage_prints_lists_with_checksums(state: Any) -> None:
    state.snapshot("start", {FN2: "survived", FN1: "survived"})
    out = state.command("triage")
    assert out["to_analyze"] == {
        "names": [FN1, FN2],
        "checksum": state.ms.fnv1a32([FN1, FN2]),
    }
    assert out["counts"]["parked"] == 0


def test_the_cli_record_round_trips_a_payload(state: Any) -> None:
    state.snapshot("start", {FN1: "survived"})
    state.snapshot("fresh", {FN1: "killed"})
    out = state.command(
        "record",
        analyses=[
            {
                "mutant": FN1,
                "outcome": "missing_test",
                "test_file": "tests/t.py",
                "test_name": "t",
            },
        ],
        written=[FN1],
        write_failures={},
        config_problems=[],
        unanalyzed=[],
        verify_ok=True,
        verified=True,
    )
    assert out["killed"] == [FN1]

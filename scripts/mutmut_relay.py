# ruff: noqa: INP001
"""
What passes between the mutmut state helper, mutmut and the agents.

Requests are checked, ``mutmut results`` is read into snapshots, and replies
are kept short enough for an agent to copy.
"""

import json
import os
import re
import shutil
import subprocess
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any, TypeVar, cast

from mutmut_keys import StateError, fnv1a32

T = TypeVar("T")
SIGNATURE = re.compile(r"^#fnv1a32 (?P<sum>\d+)\n")
# Snapshots of one pass; not state, so it ignores itself in git.
RUN_DIR = ".mutmut-run"
SNAPSHOTS = ("start", "targeted", "fresh")
RESULT_LINE = re.compile(r"^\s+(\S+__mutmut_\d+): (.+?)\s*$")
GAP_STATUSES = ("survived", "no tests")
MAX_NEW_GAPS = 20


def require(ok: object, message: str) -> None:
    """Raise ``StateError`` with the message unless the condition holds."""
    if not ok:
        raise StateError(message)


def _is_kind(value: object, kind: type) -> bool:
    """Return whether the value has the type; a bool is not an int here."""
    if kind is int:
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, kind)


def is_strings(value: object) -> bool:
    """Return whether the value is a list of strings."""
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _is_string_map(value: object) -> bool:
    if not isinstance(value, dict):
        return False
    return is_strings(list(value)) and is_strings(list(value.values()))


def read_field(  # noqa: UP047
    payload: Mapping[str, Any], key: str, kind: type[T]
) -> T:
    """Return a request field of one type, or raise naming the field."""
    require(key in payload, f"missing field: {key}")
    value = payload[key]
    require(_is_kind(value, kind), f"field {key} must be a {kind.__name__}")
    return value


def read_strings(value: object, key: str) -> list[str]:
    """Return the value as a list of strings, or raise naming the field."""
    require(is_strings(value), f"field {key} must be a list of strings")
    return cast("list[str]", value)


def read_string_map(value: object, key: str) -> dict[str, str]:
    """Return the value as a map of strings, or raise naming the field."""
    require(_is_string_map(value), f"field {key} must be an object of strings")
    return cast("dict[str, str]", value)


def signed_list(names: list[str]) -> dict[str, Any]:
    """Return names with the checksum that exposes a miscopy."""
    return {"names": names, "checksum": fnv1a32(names)}


def decode_request(text: str) -> dict[str, Any]:
    """Check the request's checksum line and decode its JSON body."""
    match = SIGNATURE.match(text)
    if match is None:
        msg = "request checksum missing: the first line must be '#fnv1a32 <number>'"
        raise StateError(msg)
    body = text[match.end() :].rstrip("\n")
    if fnv1a32([body]) != int(match["sum"]):
        msg = "request checksum mismatch: the request was altered in transit"
        raise StateError(msg)
    request = json.loads(body)
    require(isinstance(request, dict), "the request must be a JSON object")
    return cast("dict[str, Any]", request)


def snapshot_path(root: Path, label: str) -> Path:
    """Return the file one snapshot of this pass is stored in."""
    return root / RUN_DIR / f"{label}.json"


def take_snapshot(root: Path, label: str, mutmut: str) -> dict[str, str]:
    """
    Store the status of every mutant, as ``mutmut results`` reports it now.

    The ``start`` snapshot begins a pass, so it removes the previous pass's files.
    """
    require(label in SNAPSHOTS, f"field label must be one of {', '.join(SNAPSHOTS)}")
    try:
        done = subprocess.run(  # noqa: S603
            [os.path.expanduser(mutmut), "results", "--all", "true"],  # noqa: PTH111
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as error:
        msg = f"could not run mutmut: {error}"
        raise StateError(msg) from error
    require(
        done.returncode == 0,
        f"mutmut results exited with {done.returncode}: {done.stderr.strip()[-300:]}",
    )
    matches = (RESULT_LINE.match(line) for line in done.stdout.splitlines())
    statuses = {m[1]: m[2] for m in matches if m}
    if label == "start":
        shutil.rmtree(root / RUN_DIR, ignore_errors=True)
    path = snapshot_path(root, label)
    path.parent.mkdir(exist_ok=True)
    (path.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    path.write_text(json.dumps(statuses), encoding="utf-8")
    return statuses


def load_snapshot(root: Path, label: str) -> dict[str, str]:
    """Return a stored snapshot, or refuse if this pass did not take it."""
    path = snapshot_path(root, label)
    require(path.is_file(), f"there is no {label} snapshot; run snapshot first")
    return cast("dict[str, str]", json.loads(path.read_text(encoding="utf-8")))


def gap_names(statuses: Mapping[str, str]) -> list[str]:
    """Return the mutants that no test killed."""
    return [name for name, status in statuses.items() if status in GAP_STATUSES]


def snapshot_reply(statuses: Mapping[str, str]) -> dict[str, Any]:
    """Count a snapshot for an agent, without its names."""
    total, gaps = len(statuses), len(gap_names(statuses))
    return {
        "total": total,
        "gaps": gaps,
        "counts": dict(Counter(statuses.values())),
        # A miscopied number could report a clean run.
        "checksum": fnv1a32([f"{total} {gaps}"]),
    }


def find_contradictions(
    written: list[str],
    targeted: Mapping[str, str],
    fresh: Mapping[str, str],
) -> list[dict[str, str]]:
    """Return the mutants the targeted run killed and the fresh run did not."""
    return [
        {"name": n, "targeted": "killed", "fresh": fresh.get(n, "missing")}
        for n in written
        if targeted.get(n) == "killed" and fresh.get(n) != "killed"
    ]


# Lists that grow with the project; a response keeps only this pass's mutants.
BATCH_ROWS = ("equivalent", "parked", "suspected_bugs", "test_design", "other")
BATCH_NAMES = ("killed", "still_surviving")


def brief_summary(summary: dict[str, Any], batch: set[str]) -> dict[str, Any]:
    """Count every list and keep the entries an agent can copy."""
    brief = dict(summary)
    brief["counts"] = {key: len(value) for key, value in summary.items()}
    for key in BATCH_NAMES:
        brief[key] = [name for name in summary[key] if name in batch]
    for key in BATCH_ROWS:
        brief[key] = [row for row in summary[key] if row["mutant"] in batch]
    del brief["deferred"]
    brief["new_gaps"] = summary["new_gaps"][:MAX_NEW_GAPS]
    return brief


def signed_reply(brief: dict[str, Any], gap_count: int) -> dict[str, Any]:
    """Add the gap count and a checksum over the counts to a record reply."""
    signed = [f"{key}={count}" for key, count in brief["counts"].items()]
    # Asking again would count attempts twice, so a miscopy must be detectable.
    checksum = fnv1a32([*signed, f"gaps={gap_count}"])
    return {"gaps": gap_count, **brief, "checksum": checksum}

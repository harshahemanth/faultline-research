"""The complete list of evidence permitted in this edition."""

import csv
import hashlib
import io
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/libero-object-v1"
WEB = ROOT / "web"
ARCHIVE = ROOT / "studies/faultline-libero-object-v1-results.zip"
DIGEST = "b3faf84911580fbd9154419e21391186a4f7aa98450924e7d32f2bfa0ca89a8c"
PROTOCOL = (
    "https://github.com/harshahemanth/faultline-robotics/tree/"
    "ddd88248503ab37379f2a1e1a8e4765ca5918ca9/experiments/libero/study"
)
TABLES = {
    "starts": (
        500,
        "Paired starts",
        "Task outcomes, first placement, later losses and repeat flags.",
    ),
    "tasks": (
        12,
        "Task totals",
        "Shared and differing outcomes by task, including the pilot exclusion.",
    ),
    "successes": (
        927,
        "Successful placements",
        "Peak movement, rotation and tilt for each successful run.",
    ),
    "intervals": (3, "Motion intervals", "When the two disturbed episodes crossed 10 mm."),
    "versions": (
        24,
        "Results by simulator",
        "Completion, missing evidence and follow-up by version.",
    ),
    "thresholds": (
        216,
        "Sensitivity analysis",
        "Disturbance counts at nine movement and rotation limits.",
    ),
    "human": (
        12,
        "Demonstration exclusions",
        "Aggregate replay checks. No human baseline qualified.",
    ),
}
FILES = {"README.md", "methods.md", "verify.py", "outcomes.svg", "index.html", "SHA256SUMS"} | {
    f"data/{n}.csv" for n in TABLES
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def regular(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"Expected a regular, unlinked file at {path}")
    return path.read_bytes()


def rows(name):
    text = regular(STUDY / "data" / (name + ".csv")).decode("utf-8")
    result = list(csv.DictReader(io.StringIO(text)))
    if len(result) != TABLES[name][0]:
        raise ValueError(f"Unexpected {name} count")
    return result


def check_evidence():
    """Check the archive before reading its members or running the verifier."""
    raw = regular(ARCHIVE)
    if digest(raw) != DIGEST:
        raise ValueError("Study ZIP differs from the reviewed file")
    if any(p.is_symlink() for p in (ROOT / "studies").rglob("*")):
        raise ValueError("Unexpected link under studies")
    expected = {ARCHIVE, *(STUDY / f for f in FILES)}
    if {p for p in ARCHIVE.parent.rglob("*") if not p.is_dir()} != expected:
        raise ValueError("Unexpected study file or missing evidence")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        prefix = ARCHIVE.stem + "/"
        if sorted(archive.namelist()) != sorted(prefix + f for f in FILES):
            raise ValueError("Unexpected archive members")
        for name in FILES:
            if archive.read(prefix + name) != regular(STUDY / name):
                raise ValueError(f"{name} differs from the reviewed ZIP")
    checks = regular(STUDY / "SHA256SUMS").decode().splitlines()
    actual = [digest(regular(STUDY / f)) + "  " + f for f in sorted(FILES - {"SHA256SUMS"})]
    if checks != actual:
        raise ValueError("Study checksum manifest mismatch")
    return raw

"""Refresh the two Markdown fragments locally. Normal builds need no Pandoc."""

import argparse
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/libero-object-v1"
FRAGMENTS = ROOT / "web/text"
PAGES = {"article": "README.md", "methods": "methods.md"}


def fingerprint(source):
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    return f"<!-- {source.name} sha256 {digest} -->\n"


def fragment(name):
    """Reject stale cached prose on runners that do not have Pandoc."""
    source = STUDY / PAGES[name]
    snapshot = (FRAGMENTS / (name + ".html")).read_text(encoding="utf8")
    stamp = fingerprint(source)
    if not snapshot.startswith(stamp):
        raise ValueError(f"Regenerate {name} from {source.name} with tools/render.py")
    return snapshot[len(stamp) :]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the HTML differs")
    args = parser.parse_args()
    for name, filename in PAGES.items():
        source = STUDY / filename
        body = subprocess.check_output(
            [
                "pandoc",
                "--from=gfm",
                "--to=html5",
                "--wrap=none",
                "--syntax-highlighting=none",
                str(source),
            ],
            encoding="utf8",
        )
        if args.check:
            if body != fragment(name):
                raise ValueError(f"Stale {name} HTML")
        else:
            (FRAGMENTS / (name + ".html")).write_text(fingerprint(source) + body, encoding="utf8")
        print(f"{filename} matches {name}.html")


if __name__ == "__main__":
    main()

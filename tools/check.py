"""Check the actual Pages directory before uploading anything."""

import argparse
import base64
import hashlib
import json
import posixpath
import re
import struct
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from build import PREVIEWS, PRODUCT, ROUTES, SITE, TITLES
from study import ARCHIVE, ROOT, STUDY, TABLES, WEB, check_evidence, regular, rows

FILES = {
    *ROUTES.values(),
    "assets/faultline.svg",
    "assets/wordmark-light.svg",
    "assets/research.css",
    "assets/faultline-layouts.png",
    "assets/faultline-ketchup.png",
    "libero-object/outcomes.svg",
    f"libero-object/data/{ARCHIVE.name}",
    "libero-object/data/report.html",
    "libero-object/data/verify.py",
    "libero-object/data/SHA256SUMS",
    *(f"libero-object/data/{n}.csv" for n in TABLES),
}
HOSTS = {"github.com", "huggingface.co", "research.google", "arxiv.org", "creativecommons.org"}
PRIVATE = re.compile(
    r"/Users/|/Volumes/|/private/|/home/|/tmp/|file://|localhost|127\.0\.0\.1|"
    r"\.sqlite3?\b|\.hdf5\b|\bgh[pousr]_[\w]{20,}|\bgithub_pat_|\bhf_[a-z0-9]{26,}|"
    r"\bAKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|bearer\s+\S+",
    re.IGNORECASE,
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Page(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.ids = set()
        self.urls = []
        self.canonical = []
        self.social = {}
        self.inline_csv = []
        self.starts = []
        self.pins = []
        self.heading = 0
        self.feed(content)
        self.close()
        require(self.heading == 1, "Expected one main heading")
        require("default-src 'none'" in content, "Missing offline content policy")
        for js in re.findall(r"<script>(.*?)</script>", content, re.S):
            digest = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
            require(f"script-src 'sha256-{digest}'" in content, "Unpinned report script")
            self.pins.append(digest)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.heading += tag == "h1"
        require(
            tag not in {"iframe", "base", "form", "audio", "video", "embed", "object"},
            f"Unexpected {tag}",
        )
        require(not any(k.startswith("on") for k in attributes), "Inline event handler")
        require(
            not {"srcset", "action", "poster", "xlink:href"}.intersection(attributes),
            "Unexpected source",
        )
        if "id" in attributes:
            key = attributes["id"]
            require(key not in self.ids, "Duplicate ID " + key)
            self.ids.add(key)
        if tag == "meta":
            key = attributes.get("property") or attributes.get("name") or ""
            if key.startswith(("og:", "twitter:")):
                field = "property" if key.startswith("og:") else "name"
                require(attributes.get(field) == key, "Wrong attribute for " + key)
                require(key not in self.social, "Duplicate " + key)
                self.social[key] = attributes.get("content")
        for attr in ("href", "src"):
            if attr not in attributes:
                continue
            url = attributes[attr]
            if tag == "link" and attr == "href" and attributes.get("rel") == "canonical":
                self.canonical.append(url)
            elif url.startswith("data:text/csv;base64,") and tag == "a":
                self.inline_csv.append(base64.b64decode(url.split(",", 1)[1], validate=True))
            else:
                self.urls.append((tag, url))
        if (
            tag == "a"
            and "href" in attributes
            and attributes["href"].startswith("libero-object/report/index.html#case-")
        ):
            self.starts.append(attributes)


def check_discovery(pages):
    """Check the hosted pages independently of the archived, offline report."""
    for kind, path in ROUTES.items():
        page = pages[path]
        canonical = SITE + path.removesuffix("index.html")
        require(page.canonical == [canonical], "Wrong canonical URL in " + path)
        require(("a", PRODUCT) in page.urls, "Missing Faultline link in " + path)
        card = "ketchup" if kind == "article" else "layouts"
        title, description = TITLES[kind]
        expected = {
            "og:type": "article" if kind == "article" else "website",
            "og:site_name": "Faultline Research",
            "og:url": canonical,
            "og:image:type": "image/png",
            "og:image:width": "1200",
            "og:image:height": "630",
            "twitter:card": "summary_large_image",
        }
        for prefix in ("og:", "twitter:"):
            expected[prefix + "title"] = title
            expected[prefix + "description"] = description
            expected[prefix + "image"] = f"{SITE}assets/faultline-{card}.png"
            expected[prefix + "image:alt"] = PREVIEWS[card]
        require(page.social == expected, "Incorrect share metadata in " + path)


def references(pages):
    checked = 0
    for path, page in pages.items():
        for tag, href in page.urls:
            link = urlsplit(href)
            if link.scheme or link.netloc:
                require(
                    tag == "a" and link.scheme == "https" and link.netloc in HOSTS,
                    "Unexpected external reference",
                )
                continue
            require(href and not link.path.startswith("/") and not link.query, "Non-portable URL")
            dest = (
                posixpath.normpath(posixpath.join(posixpath.dirname(path), link.path))
                if link.path
                else path
            )
            require(dest in FILES, f"Unresolved link in {path} to {href}")
            if tag == "script":
                raise ValueError("Only pinned inline scripts may execute")
            if link.fragment:
                require(dest in pages, "Fragment on non-page")
                anchor = link.fragment
                if anchor.startswith("case-"):
                    require(dest == ROUTES["report"], "Case link outside report")
                    anchor = anchor[5:]
                require(anchor in pages[dest].ids, f"Broken fragment {href}")
            checked += 1
    return checked


def check_starts(home, report):
    changes = [r for r in rows("starts") if r["placed_337"] != r["placed_330"]]
    require(len(changes) == 33, "Changed placement count differs")
    chart = home.starts[:33]
    require(len(home.starts) == 39, "Need 33 plotted changes and six ketchup links")
    for r in changes:
        links = [a for a in chart if a["href"].endswith("#case-" + r["case"])]
        require(len(links) == 1, "Missing or duplicated start " + r["case"])
        info = links[0]["aria-label"]
        require("layout " + r["case"][-2:] + "." in info, "Wrong layout")
        for k, label in (("337", "3.3.7"), ("330", "3.3.0")):
            clock = int(r["controls_" + k]) / 20
            text = f"Placed at {clock:.2f} s" if r["placed_" + k] == "1" else "Timed out"
            require(label + " — " + text in info, "Wrong placement reading for " + r["case"])
    require(
        [x["href"].split("#case-")[1] for x in home.starts[33:]]
        == [r["case"] for r in changes if r["target"] == "ketchup"],
        "Ketchup example mismatch",
    )
    data = json.loads(
        re.search(r'<script type="application/json" id="data">(.+?)</script>', report)[1]
    )
    require(len(data["pairs"]) == 500, "Expected 500 pairs")
    for pair, row in zip(data["pairs"], rows("starts")):
        require(pair[0] == row["case"], "Mismatched case")
        for arm, k in zip(pair[2:], ("337", "330")):
            expected = None
            if row["placed_" + k] == "1":
                expected = [
                    int(row[key + "_" + k] or 0)
                    for key in ("controls", "disturbed_on_success", "first_lost_ms")
                ]
            require(arm == expected, "Mismatched report values")
    require("case-link" in report and "hashchange" in report, "Missing case navigation")


def check(dest):
    raw = check_evidence()
    require(dest.is_dir() and not dest.is_symlink(), "Missing or linked site root")
    entries = list(dest.rglob("*"))
    require(not any(p.is_symlink() for p in entries), "Link in site")
    require(
        {p.relative_to(dest).as_posix() for p in entries if not p.is_dir()} == FILES,
        "Unapproved or missing site files",
    )
    pages = {}
    for path in sorted(FILES):
        payload = regular(dest / path)
        if path.endswith(".zip"):
            require(payload == raw, "The download is not the reviewed ZIP")
            continue
        if path.endswith(".png"):
            header = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", 1200, 630)
            require(payload.startswith(header), "Expected a 1200 x 630 PNG in " + path)
            require(payload == regular(WEB / path), "Changed preview image " + path)
            continue
        text = payload.decode("utf8")
        require(not PRIVATE.search(text), "Possible private reference in " + path)
        if path.endswith(".html"):
            pages[path] = Page(text)
            require("{{" not in text, f"Unfilled template in {path}")
        if path.endswith((".css", ".html", ".svg")):
            require(not re.search(r"url\s*\(|@import", text, re.I), "Unexpected resource load")
        if path.endswith(".svg"):
            require(not re.search(r"<script|\shref=|onload=", text, re.I), "Unexpected active SVG")
    for name, file in {
        "report.html": "index.html",
        "verify.py": "verify.py",
        "SHA256SUMS": "SHA256SUMS",
        **{n + ".csv": "data/" + n + ".csv" for n in TABLES},
    }.items():
        require(
            regular(dest / "libero-object/data" / name) == regular(STUDY / file),
            "Changed download " + name,
        )
    require(
        regular(dest / "libero-object/outcomes.svg") == regular(STUDY / "outcomes.svg"),
        "Changed plot",
    )
    for name in ("faultline.svg", "wordmark-light.svg", "research.css"):
        require(
            regular(dest / "assets" / name) == regular(WEB / "assets" / name),
            "Changed asset " + name,
        )
    for name, page in pages.items():
        if name in (ROUTES["report"], "libero-object/data/report.html"):
            require(page.inline_csv == [regular(STUDY / "data/starts.csv")], "Changed embedded CSV")
            require(len(page.pins) == 1, "Expected a single pinned report script")
        else:
            require(not page.inline_csv and not page.pins, "Unexpected embedded payload")
    check_discovery(pages)
    total = references(pages)
    check_starts(pages[ROUTES["home"]], regular(dest / ROUTES["report"]).decode())
    print(
        f"Verified {len(FILES)} files, {total} local references, 33 case links, 6 ketchup examples and 500 report pairs."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "_site")
    check(parser.parse_args().out)

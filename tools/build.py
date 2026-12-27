"""Build the static research site. Python 3.9+, standard library only."""

import argparse
import base64
import hashlib
import re
import subprocess
import sys
from html import escape
from pathlib import Path

from render import fragment
from study import ARCHIVE, DIGEST, PROTOCOL, ROOT, STUDY, TABLES, WEB, check_evidence, regular, rows

ROUTES = {
    "home": "index.html",
    "article": "libero-object/index.html",
    "report": "libero-object/report/index.html",
    "methods": "libero-object/methods/index.html",
    "data": "libero-object/data/index.html",
}
TITLES = {
    "home": (
        "Can a robot’s score hide new failures?",
        "We tested the same robot AI on 500 grocery layouts in two versions of a physics simulator. "
        "The success rates were nearly identical, yet 33 layouts had different outcomes.",
    ),
    "article": (
        "One placement apart, 33 different outcomes",
        "How two nearly identical success rates hid 33 differences on LIBERO-Object.",
    ),
    "methods": (
        "How we counted the 500 starts",
        "Study design, motion limits, paired results, repeatability, exclusions and source credits.",
    ),
    "data": (
        "Study data",
        "Download the study tables, offline report and Python recount for 500 paired LIBERO-Object starts.",
    ),
}
NAV = {"article": "Study", "report": "Report", "methods": "Methods", "data": "Data"}


def template(name, **values):
    source = regular(WEB / name).decode("utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], source)


def replace_one(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one occurrence of {old!r}")
    return text.replace(old, new)


def page(kind, content):
    root = "../" * ROUTES[kind].count("/")
    title, description = TITLES[kind]
    links = []
    for key, label in NAV.items():
        active = ' aria-current="page"' if key == kind else ""
        links.append(f'<a href="{root}{ROUTES[key]}"{active}>{label}</a>')
    return template(
        "shell.html",
        title=title,
        description=description,
        kind=kind,
        root=root,
        study=root + "libero-object/",
        nav="".join(links),
        content=content,
        protocol=PROTOCOL,
    ).encode("utf-8")


def result(run, build):
    if run["placed_" + build] == "0":
        return "Timed out"
    return f"Placed at {int(run['controls_' + build]) / 20:.2f} s"


def reading(value):
    seconds = value.removeprefix("Placed at ")
    return f"<b>{seconds}</b>" if seconds != value else value


def home():
    starts = rows("starts")
    bars, ketchup = [], []
    for task, item in enumerate(rows("tasks")[2:]):
        name = escape(item["scope"][3:])
        changed = [
            r
            for r in starts
            if r["case"].startswith(f"t{task:02}-") and r["placement_changed"] == "1"
        ]
        left, right = [], []
        for run in changed:
            reset = run["case"][-2:]
            url = ROUTES["report"] + "#case-" + run["case"]
            a, b = result(run, "337"), result(run, "330")
            label = f"{name}, layout {reset}. 3.3.7 — {a}. 3.3.0 — {b}."
            group = left if run["placed_337"] == "1" else right
            group.append(f'<a href="{url}" aria-label="{label}" title="{label}"></a>')
            if run["target"] == "ketchup":
                ketchup.append(
                    f'<tr><th scope="row"><a href="{url}" aria-label="Inspect ketchup layout {reset}">'
                    f'{reset} <span aria-hidden="true">↗</span></a></th>'
                    f"<td>{reading(a)}</td><td>{reading(b)}</td></tr>"
                )
        if (len(left), len(right)) != (int(item["lost"]), int(item["gained"])):
            raise ValueError(f"Bad direction counts on {name}")
        bars.append(
            f'<div class="bar"><div class="left">{"".join(left)}</div><span>{name}</span>'
            f'<div class="right">{"".join(right)}</div></div>'
        )
    return template("home.html", bars="\n".join(bars), ketchup="\n".join(ketchup))


def data_page(raw):
    listing = []
    for key, (n, title, desc) in TABLES.items():
        listing.append(
            f'<li><a href="{key}.csv" download><span><b>{title}</b>{desc}</span>'
            f'<span>{n} rows</span><span>{key}.csv <span aria-hidden="true">↓</span></span></a></li>'
        )
    return template(
        "data.html",
        tables="\n".join(listing),
        size=str(round(len(raw) / 1000)),
        zip=ARCHIVE.name,
        digest=DIGEST,
    )


def prose(kind):
    """Adjust links and instructions for the web copy. Keep the research text intact."""
    text = fragment(kind)
    base = "" if kind == "article" else "../"

    def rewrite(match):
        href = match[1]
        if href.startswith(("https://", "#")):
            return match[0]
        path, marker, anchor = href.partition("#")
        urls = {
            "README.md": "index.html",
            "methods.md": "methods/index.html",
            "index.html": "report/index.html",
            "verify.py": "data/verify.py",
            "SHA256SUMS": "data/SHA256SUMS",
        }
        dest = path if path.startswith("data/") else urls[path]
        download = " download" if dest.startswith("data/") else ""
        return f'href="{base}{dest}{marker}{anchor}"{download}'

    text = re.sub(r'href="([^"]+)"', rewrite, text)
    text = text.replace(
        "<table>",
        '<div class="sheet" role="region" aria-label="Scrollable data table" tabindex="0"><table>',
    )
    text = text.replace("</table>", "</table></div>")
    if kind == "article":
        text = replace_one(
            text,
            '<p><img src="outcomes.svg"',
            '<figure><div class="map" role="region" aria-label="Scrollable plot of 500 outcomes" tabindex="0"><img src="outcomes.svg"',
        )
        text = replace_one(
            text,
            " /></p>",
            ' /></div><figcaption><span>Scroll across the plot to see all 50 resets.</span><a href="report/index.html">Explore all 500 starts in the interactive report →</a></figcaption></figure>',
        )
        text = replace_one(
            text,
            '<p><a href="report/index.html">Interactive report</a>',
            '<p class="resources"><a href="data/report.html" download="faultline-libero-object-report.html">Save offline report</a>',
        )
        text = replace_one(
            text,
            "Download <code>index.html</code> and open it locally.",
            "In the report, use the shortcuts below the grid.",
        )
        text = replace_one(
            text,
            "From this folder, use Python 3.9 or newer.",
            'Download and extract the <a href="data/index.html">study ZIP</a>. In the extracted folder, use Python 3.9 or newer.',
        )
        for reset in ("11", "17"):
            text = replace_one(
                text,
                f"On reset {reset}",
                f'On <a href="report/index.html#case-t04-r{reset}">reset {reset}</a>',
            )
    else:
        text = replace_one(
            text,
            "Run <code>python3 verify.py</code>",
            'In the extracted <a href="../data/index.html">study ZIP</a>, run <code>python3 verify.py</code>',
        )
        toc = re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', text)
        links = "".join(f'<a href="#{anchor}">{name}</a>' for anchor, name in toc)
        text = replace_one(
            text,
            '<h2 id="design">',
            '<details class="contents"><summary>On this page</summary><nav aria-label="Methods sections">'
            + links
            + '</nav></details><h2 id="design">',
        )
    return f'<article class="prose">\n{text}</article>'


def report():
    """Add site navigation and links to individual cases without editing the offline report."""
    html = regular(STUDY / "index.html").decode("utf8")
    html = replace_one(
        html,
        '<div class="brand">',
        '<div class="brand"><a class="site-home" href="../../index.html" aria-label="Faultline Research home">',
    )
    html = replace_one(
        html,
        "<span>Research</span></div>",
        '</a><a class="back" href="../index.html"><span>← Study</span></a></div>',
    )
    html = replace_one(html, "</style>", regular(WEB / "report.css").decode() + "</style>")
    html = replace_one(
        html,
        "<title>One placement apart, 33 different outcomes · Faultline</title>",
        "<title>Interactive report · Faultline Research</title>",
    )
    script = re.search(r"<script>(.*?)</script>", html, flags=re.S)[1]
    extended = script + "\n" + regular(WEB / "linked-case.js").decode()

    def pin(js):
        return base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()

    html = replace_one(html, script, extended)
    return replace_one(html, pin(script), pin(extended)).encode("utf8")


def build():
    raw = check_evidence()
    subprocess.run([sys.executable, "-I", "-B", str(STUDY / "verify.py")], check=True)
    data = "libero-object/data/"
    outputs = {
        ROUTES["home"]: page("home", home()),
        ROUTES["article"]: page("article", prose("article")),
        ROUTES["methods"]: page("methods", prose("methods")),
        ROUTES["report"]: report(),
        ROUTES["data"]: page("data", data_page(raw)),
        "libero-object/outcomes.svg": regular(STUDY / "outcomes.svg"),
        data + ARCHIVE.name: raw,
        data + "report.html": regular(STUDY / "index.html"),
        data + "verify.py": regular(STUDY / "verify.py"),
        data + "SHA256SUMS": regular(STUDY / "SHA256SUMS"),
    }
    for key in TABLES:
        outputs[data + key + ".csv"] = regular(STUDY / "data" / (key + ".csv"))
    for asset in ("wordmark-light.svg", "faultline.svg", "research.css"):
        outputs["assets/" + asset] = regular(WEB / "assets" / asset)
    return outputs


def write_site(outputs, dest):
    """Never sweep the repository or follow links into unrelated files."""
    if dest.is_symlink():
        raise ValueError("Output may not be a link")
    if dest.exists():
        for item in dest.rglob("*"):
            if item.is_symlink() or (
                not item.is_dir()
                and (item.relative_to(dest).as_posix() not in outputs or item.stat().st_nlink != 1)
            ):
                raise ValueError(f"Unexpected output. Choose a fresh directory instead of {dest}")
    for path, content in outputs.items():
        target = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    print(f"Built {len(outputs)} files in {dest.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "_site")
    args = parser.parse_args()
    write_site(build(), args.out)


if __name__ == "__main__":
    main()

"""Exercise the same build and audit used by Pages in isolated directories."""

import contextlib
import io
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build
import check
import study


class ResearchSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = build.build()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.dest = self.directory / "faultline-research"
        with contextlib.redirect_stdout(io.StringIO()):
            build.write_site(self.site, self.dest)

    def change(self, page, before, after):
        file = self.dest / build.ROUTES[page]
        text = file.read_text(encoding="utf8")
        self.assertIn(before, text)
        file.write_text(text.replace(before, after, 1), encoding="utf8")

    def test_fresh_build_is_identical(self):
        self.assertEqual(self.site, build.build())
        self.assertEqual(set(self.site), check.FILES)
        check.check(self.dest)

    def test_download_and_source_match(self):
        self.assertEqual(
            (self.dest / "libero-object/data/report.html").read_bytes(),
            (study.STUDY / "index.html").read_bytes(),
        )
        self.assertEqual(
            (self.dest / "libero-object/data" / study.ARCHIVE.name).read_bytes(),
            study.ARCHIVE.read_bytes(),
        )

    def test_every_hosted_page_credits_the_tool_in_the_footer(self):
        for kind, path in build.ROUTES.items():
            with self.subTest(page=kind):
                footer = self.site[path].decode().split("<footer", 1)[1].split("</footer>", 1)[0]
                self.assertIn(
                    'Made with <a href="https://github.com/harshahemanth/faultline-robotics">Faultline</a>',
                    footer,
                )

    def test_article_links_to_demo_and_policy_instructions(self):
        article = self.site[build.ROUTES["article"]].decode()
        for slug in ("quickstart", "test-your-own-policy"):
            self.assertIn(f'href="{build.PRODUCT}#{slug}"', article)
        self.assertIn("faultline-robotics demo</code>", article)
        self.assertIn("faultline-demo/index.html", article)

    def test_share_image_must_match_the_story(self):
        self.change("article", "faultline-ketchup.png", "faultline-layouts.png")
        with self.assertRaisesRegex(ValueError, "share metadata"):
            check.check(self.dest)

    def test_canonical_url_cannot_point_off_site(self):
        self.change("report", build.SITE, "https://example.org/")
        with self.assertRaisesRegex(ValueError, "canonical URL"):
            check.check(self.dest)

    def test_duplicate_card_is_rejected(self):
        tag = '<meta name="twitter:card" content="summary_large_image">'
        self.change("data", tag, tag + tag)
        with self.assertRaisesRegex(ValueError, "Duplicate twitter:card"):
            check.check(self.dest)

    def test_wrong_preview_dimensions(self):
        path = self.dest / "assets/faultline-layouts.png"
        image = bytearray(path.read_bytes())
        image[16:20] = (600).to_bytes(4, "big")
        path.write_bytes(image)
        with self.assertRaisesRegex(ValueError, "1200 x 630"):
            check.check(self.dest)

    def test_reuse_terms_keep_numerical_data_separate(self):
        data = self.site[build.ROUTES["data"]].decode()
        self.assertIn("Numerical data reuse terms are pending.", data)
        self.assertIn("faultline-research/blob/main/LICENSE.md", data)
        self.assertIn("faultline-research/blob/main/LICENSES/Apache-2.0.txt", data)
        self.assertIn("https://creativecommons.org/licenses/by/4.0/", data)

    def test_article_shows_both_directions_without_simulator_ids(self):
        article = self.site[build.ROUTES["article"]].decode()
        self.assertNotRegex(re.sub(r"<[^>]*>", "", article), r"(?i)\bresets?\b|\bt\d\d-r\d\d\b")
        for case, left, right in (
            ("t04-r17", "Placed at 7.45 s", "Timed out"),
            ("t04-r11", "Timed out", "Placed at 6.90 s"),
        ):
            with self.subTest(case=case):
                link = f'href="report/index.html#case-{case}"'
                self.assertEqual(article.count(link), 1)
                example = article.split(link)[1].split("</a>")[0]
                self.assertLess(example.index(left), example.index(right))

    def test_article_scores_recounted_from_individual_layouts(self):
        article = self.site[build.ROUTES["article"]].decode()
        starts = study.rows("starts")
        for task in range(10):
            cases = [r for r in starts if r["case"].startswith(f"t{task:02}-")]
            item = cases[0]["target"].replace("_", " ")
            with self.subTest(item=item):
                left = sum(r["placed_337"] == "1" for r in cases)
                right = sum(r["placed_330"] == "1" for r in cases)
                changed = sum(r["placed_337"] != r["placed_330"] for r in cases)
                expected = f"{item}</th><td>{left}</td><td>{right}</td><td><b>{changed}</b>"
                self.assertIn(expected, article.lower())

    def test_article_disturbance_links_match_measured_events(self):
        article = self.site[build.ROUTES["article"]].decode()
        for event in study.rows("intervals"):
            link = f'href="report/index.html#case-{event["case"]}"'
            self.assertEqual(article.count(link), 1)
            example = article.split(link)[1].split("</tr>")[0]
            self.assertIn(event["mujoco"], example)
            for key in ("episode_peak_mm", "at_placement_mm"):
                self.assertIn(f"{float(event[key]):.2f} mm", example)

    def test_archive_corruption_stops_build(self):
        altered = self.directory / "bad.zip"
        altered.write_bytes(study.ARCHIVE.read_bytes()[:-1])
        with (
            patch.object(study, "ARCHIVE", altered),
            self.assertRaisesRegex(ValueError, "reviewed file"),
        ):
            build.build()

    def test_stale_evidence_download(self):
        (self.dest / "libero-object/data/starts.csv").write_bytes(b"only one start")
        with self.assertRaisesRegex(ValueError, "Changed download"):
            check.check(self.dest)

    def test_extra_file_cannot_ship_or_be_overwritten(self):
        unexpected = self.dest / "internal-review.txt"
        unexpected.write_text("internal", encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Unapproved"):
            check.check(self.dest)
        with self.assertRaisesRegex(ValueError, "Unexpected output"):
            build.write_site(self.site, self.dest)
        self.assertEqual(unexpected.read_text(encoding="utf8"), "internal")

    def test_do_not_follow_symlinks(self):
        (self.dest / "external").symlink_to(self.directory, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Link in site"):
            check.check(self.dest)
        with self.assertRaisesRegex(ValueError, "Unexpected output"):
            build.write_site(self.site, self.dest)

    def test_do_not_overwrite_hardlinked_outputs(self):
        original = self.dest / "index.html"
        os.link(original, self.directory / "outside.html")
        with self.assertRaisesRegex(ValueError, "Unexpected output"):
            build.write_site(self.site, self.dest)
        with self.assertRaisesRegex(ValueError, "unlinked file"):
            check.check(self.dest)

    def test_broken_project_relative_link(self):
        self.change("home", "libero-object/index.html", "/libero-object/index.html")
        with self.assertRaisesRegex(ValueError, "Non-portable URL"):
            check.check(self.dest)

    def test_invalid_case(self):
        self.change("article", "#case-t04-r17", "#case-t04-r77")
        with self.assertRaisesRegex(ValueError, "Broken fragment"):
            check.check(self.dest)

    def test_another_valid_case_cannot_be_substituted(self):
        self.change("home", "#case-t04-r17", "#case-t04-r11")
        with self.assertRaisesRegex(ValueError, "Missing or duplicated start"):
            check.check(self.dest)

    def test_mislabeled_time(self):
        self.change(
            "home", "Placed at 7.45 s. 3.3.0 — Timed out.", "Placed at 7.44 s. 3.3.0 — Timed out."
        )
        with self.assertRaisesRegex(ValueError, "Wrong placement reading"):
            check.check(self.dest)

    def test_no_private_paths(self):
        self.change("data", "Study data", "Study data file:///draft")
        with self.assertRaisesRegex(ValueError, "private reference"):
            check.check(self.dest)

    def test_changed_script_does_not_match_policy(self):
        self.change("report", "function openStart()", "function other()")
        with self.assertRaisesRegex(ValueError, "Unpinned"):
            check.check(self.dest)

    def test_images_must_be_local(self):
        self.change(
            "article", 'src="../assets/wordmark-light.svg"', 'src="https://github.com/other.svg"'
        )
        with self.assertRaisesRegex(ValueError, "Unexpected external reference"):
            check.check(self.dest)


if __name__ == "__main__":
    unittest.main()

"""Exercise the same build and audit used by Pages in isolated directories."""

import contextlib
import io
import os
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
        self.change("article", 'src="outcomes.svg"', 'src="https://github.com/other.svg"')
        with self.assertRaisesRegex(ValueError, "Unexpected external reference"):
            check.check(self.dest)


if __name__ == "__main__":
    unittest.main()

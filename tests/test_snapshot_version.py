#! /bin/env python3
#
# SPDX-FileCopyrightText: 2026 Vector Informatik GmbH
#
# SPDX-License-Identifier: MIT
#
"""Tests for scripts/check_version.py and scripts/apply_snapshot_version.py.

Run with: python3 -m unittest discover -s tests -p "test_snapshot*.py"
"""
import shutil
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import apply_snapshot_version  # noqa: E402
import check_version  # noqa: E402

# 2026-12-01 09:13:42 UTC
EPOCH = 1796116422


class ResolveTest(unittest.TestCase):

    def test_release_build_keeps_changelog_suffix(self):
        self.assertEqual(
            check_version.resolve((5, 0, 9), "rc1", (5, 0, 9), (5, 0, 9), (5, 0, 9), EPOCH),
            ((5, 0, 9), "rc1", False))

    def test_sources_newer_is_snapshot(self):
        self.assertEqual(
            check_version.resolve((5, 0, 8), "", (5, 0, 8), (5, 0, 9), (5, 0, 9), EPOCH),
            ((5, 0, 9), "dev202612010913", True))

    def test_snapshot_without_expected_version(self):
        version, _, snapshot = check_version.resolve((5, 0, 8), "", (5, 0, 8), (5, 1, 0), None, EPOCH)
        self.assertEqual(version, (5, 1, 0))
        self.assertTrue(snapshot)

    def test_snapshot_compares_numerically(self):
        _, _, snapshot = check_version.resolve((5, 0, 9), "", (5, 0, 9), (5, 0, 10), None, EPOCH)
        self.assertTrue(snapshot)

    def test_snapshot_needs_epoch(self):
        with self.assertRaises(ValueError):
            check_version.resolve((5, 0, 8), "", (5, 0, 8), (5, 0, 9), None, None)

    def test_sources_older_fails(self):
        with self.assertRaisesRegex(ValueError, "older than debian/changelog"):
            check_version.resolve((5, 0, 9), "", (5, 0, 9), (5, 0, 8), None, EPOCH)

    def test_rpm_and_deb_disagree_fails(self):
        with self.assertRaisesRegex(ValueError, "rpm/libsilkit5.spec has 5.0.8"):
            check_version.resolve((5, 0, 9), "", (5, 0, 8), (5, 0, 9), None, EPOCH)

    def test_expected_version_must_match_sources(self):
        with self.assertRaisesRegex(ValueError, "expected_version is 5.0.8"):
            check_version.resolve((5, 0, 8), "", (5, 0, 8), (5, 0, 9), (5, 0, 8), EPOCH)


class ApplyTest(unittest.TestCase):

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.pkg = self.tmp / "pkg"
        (self.pkg / "debian").mkdir(parents=True)
        (self.pkg / "rpm").mkdir()
        shutil.copy2(REPO / "debian" / "changelog", self.pkg / "debian" / "changelog")
        shutil.copy2(REPO / "rpm" / "libsilkit5.spec", self.pkg / "rpm" / "libsilkit5.spec")
        self.silkit = self.tmp / "sil-kit"
        header = self.silkit / "SilKit" / "include" / "silkit" / "capi" / "SilKitVersionMacros.h"
        header.parent.mkdir(parents=True)
        major, minor, patch = check_version.rpm_version(self.pkg)
        self.next = f"{major}.{minor}.{patch + 1}"
        header.write_text(
            f"#define SILKIT_VERSION_MAJOR {major}\n"
            f"#define SILKIT_VERSION_MINOR {minor}\n"
            f"#define SILKIT_VERSION_PATCH {patch + 1}\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, str(REPO / "scripts" / name), *args],
                              check=True, capture_output=True, text=True).stdout

    def outputs(self):
        out = self.run_script("check_version.py", "--pkg-dir", str(self.pkg), "--silkit-dir", str(self.silkit),
                              "--expected-version", self.next, "--source-date-epoch", str(EPOCH))
        return dict(line.split("=", 1) for line in out.splitlines())

    def test_snapshot_round_trip(self):
        before = self.outputs()
        self.assertEqual(before["snapshot"], "true")
        self.assertEqual(before["version"], self.next)
        self.assertEqual(before["suffix"], "dev202612010913")

        self.run_script("apply_snapshot_version.py", "--pkg-dir", str(self.pkg),
                        "--version", before["version"], "--suffix", before["suffix"],
                        "--silkit-sha", "0123456789abcdef", "--maintainer", "SIL Kit <silkit@example.com>",
                        "--source-date-epoch", str(EPOCH))

        changelog = (self.pkg / "debian" / "changelog").read_text(encoding="utf-8")
        self.assertTrue(changelog.startswith(
            f"libsilkit ({self.next}~dev202612010913-1ubuntu1) stable; urgency=medium\n\n"
            "  * Development snapshot of vectorgrp/sil-kit@0123456789abcdef\n\n"
            " -- SIL Kit <silkit@example.com>  Tue, 01 Dec 2026 09:13:42 +0000\n\n"
            "libsilkit ("))
        spec = (self.pkg / "rpm" / "libsilkit5.spec").read_text(encoding="utf-8")
        self.assertIn("%define version_suffix dev202612010913\n", spec)

        # the patched checkout is consistent: sources == changelog, the suffix is kept
        after = self.outputs()
        self.assertEqual(after["snapshot"], "false")
        self.assertEqual(after["version"], self.next)
        self.assertEqual(after["suffix"], "dev202612010913")


if __name__ == "__main__":
    unittest.main()

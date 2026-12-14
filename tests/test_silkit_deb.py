#! /bin/env python3
#
# SPDX-FileCopyrightText: 2026 Vector Informatik GmbH
#
# SPDX-License-Identifier: MIT
#
"""Tests for scripts/silkit_deb.py.

Run with: python3 -m unittest discover -s tests -p "test_silkit_deb*.py"
"""
import sys
import unittest

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from silkit_deb import set_debian_revision  # noqa: E402

REST = "  * Some change\n\n -- Jan Kraemer <jan.kraemer@vector.com>  Mon, 01 Dec 2026 09:00:00 +0000\n"


class SetDebianRevisionTest(unittest.TestCase):

    def test_release(self):
        changelog = "libsilkit (5.0.8-1ubuntu1) stable; urgency=medium\n" + REST
        self.assertEqual(
            set_debian_revision(changelog, "deb11"),
            "libsilkit (5.0.8-1+deb11) stable; urgency=medium\n" + REST,
        )

    def test_snapshot(self):
        changelog = "libsilkit (5.0.9~dev202612111242-1ubuntu1) stable; urgency=medium\n" + REST
        self.assertEqual(
            set_debian_revision(changelog, "deb11").splitlines()[0],
            "libsilkit (5.0.9~dev202612111242-1+deb11) stable; urgency=medium",
        )

    def test_only_the_top_entry_changes(self):
        older = "libsilkit (5.0.7-1ubuntu1) stable; urgency=medium\n" + REST
        changelog = "libsilkit (5.0.8-1ubuntu1) stable; urgency=medium\n" + REST + "\n" + older
        result = set_debian_revision(changelog, "deb11")
        self.assertTrue(result.startswith("libsilkit (5.0.8-1+deb11)"))
        self.assertTrue(result.endswith(older))

    def test_debian_changelog_of_the_repo(self):
        changelog = (REPO / "debian" / "changelog").read_text(encoding="utf-8")
        first = set_debian_revision(changelog, "deb11").splitlines()[0]
        self.assertRegex(first, r"^libsilkit \([0-9.]+(~[A-Za-z0-9]+)?-[0-9]+\+deb11\) ")

    def test_unexpected_version_is_an_error(self):
        with self.assertRaises(ValueError):
            set_debian_revision("libsilkit (5.0.8-1) stable; urgency=medium\n" + REST, "deb11")


if __name__ == "__main__":
    unittest.main()

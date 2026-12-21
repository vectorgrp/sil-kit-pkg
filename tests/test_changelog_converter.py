#! /bin/env python3
#
# SPDX-FileCopyrightText: 2026 Vector Informatik GmbH
#
# SPDX-License-Identifier: MIT
#
# Run with: python3 -m unittest discover -s tests -p "test_changelog*.py"
import sys
import unittest

from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from changelog_converter import SilKitVersion, merge_deb_log, merge_rpm_spec, parse_changelog  # noqa: E402

# Shaped like sil-kit docs/changelog/versions/5.0.8.md
SAMPLE = """# [5.0.8] - 2026-10-13

## Note on the SIL Kit MSI installer

Up to and including SIL Kit 5.0.7, the MSI installed per-user.

### What this means when you upgrade

- The 5.0.8 MSI can't detect an earlier per-user installation.
- Upgrading still works. The new installer:
  - disables the previous service, and
  - updates the CMake lookup.

| | Up to 5.0.7 | From 5.0.8 |
|---|---|---|

## Added

- Add Integration Test for Timestamp Behavior
- The documentation now lists every third party dependency found in the source tree with its
  version and license on the Licenses page, followed by the full license text of each component
  that ships one.

## Fixed

- The SIL Kit Registry could hang on shutdown.

# [5.0.7] - 2026-09-01

## Fixed

- Older entry
"""


class ParseChangelogTest(unittest.TestCase):

    def test_version_and_date(self):
        changelog = parse_changelog(SAMPLE.splitlines(True))
        self.assertEqual(changelog.version.pretty(), "5.0.8")
        self.assertEqual(changelog.cdate, date(2026, 10, 13))

    def test_only_change_sections(self):
        changes = parse_changelog(SAMPLE.splitlines(True)).changes
        self.assertEqual(changes, [
            "Add Integration Test for Timestamp Behavior",
            "The documentation now lists every third party dependency found in the source tree with its "
            "version and license on the Licenses page, followed by the full license text of each component "
            "that ships one.",
            "The SIL Kit Registry could hang on shutdown.",
        ])

    def test_header_is_not_appended(self):
        for change in parse_changelog(SAMPLE.splitlines(True)).changes:
            self.assertNotIn("#", change)

    def test_unreleased(self):
        changelog = parse_changelog(["# [5.0.9] - UNRELEASED\n", "\n", "## Added\n", "\n", "- New\n"],
                                    today=date(2026, 10, 27))
        self.assertEqual(changelog.cdate, date(2026, 10, 27))
        self.assertEqual(changelog.changes, ["New"])


V509 = SilKitVersion(5, 0, 9)
V510 = SilKitVersion(5, 1, 0)

DEB = """libsilkit (5.0.9-1ubuntu1) stable; urgency=medium
  * Old 5.0.9 change

 -- A <a@example.com>  Fri, 18 Dec 2026 10:00:00 +0100

libsilkit (5.0.8-1ubuntu1) stable; urgency=medium
  * 5.0.8 change

 -- A <a@example.com>  Tue, 13 Oct 2026 10:00:00 +0100
"""
DEB_ENTRY = """libsilkit (5.0.9-1ubuntu1) stable; urgency=medium
  * New 5.0.9 change

 -- A <a@example.com>  Mon, 21 Dec 2026 10:00:00 +0100

"""

SPEC = """%define version_major 5
%define version_minor 0
%define version_patch 9
%define version_suffix %{nil}
Name: libsilkit5

%changelog

* Fri Dec 18 2026 A <a@example.com> - 5.0.9
- Old 5.0.9 change

* Tue Oct 13 2026 A <a@example.com> - 5.0.8
- 5.0.8 change
"""
SPEC_ENTRY = "* Mon Dec 21 2026 A <a@example.com> - 5.0.9\n- New 5.0.9 change\n"


class MergeTest(unittest.TestCase):

    def test_deb_same_version_replaces(self):
        merged = merge_deb_log(DEB, DEB_ENTRY, V509)
        self.assertEqual(merged, DEB_ENTRY + DEB[DEB.index("libsilkit (5.0.8"):])

    def test_deb_new_version_prepends(self):
        entry = DEB_ENTRY.replace("5.0.9", "5.1.0")
        self.assertEqual(merge_deb_log(DEB, entry, V510), entry + DEB)

    def test_rpm_same_version_replaces(self):
        merged = merge_rpm_spec(SPEC.splitlines(True), SPEC_ENTRY, V509)
        self.assertEqual(merged, SPEC.replace(
            "* Fri Dec 18 2026 A <a@example.com> - 5.0.9\n- Old 5.0.9 change\n", SPEC_ENTRY))

    def test_rpm_same_version_last_entry(self):
        spec = SPEC[:SPEC.index("\n* Tue")] + "\n"
        merged = merge_rpm_spec(spec.splitlines(True), SPEC_ENTRY, V509)
        self.assertEqual(merged, spec.replace(
            "* Fri Dec 18 2026 A <a@example.com> - 5.0.9\n- Old 5.0.9 change\n", SPEC_ENTRY))

    def test_rpm_new_version_prepends(self):
        entry = SPEC_ENTRY.replace("5.0.9", "5.1.0")
        merged = merge_rpm_spec(SPEC.splitlines(True), entry, V510)
        self.assertIn("%define version_minor 1\n", merged)
        self.assertIn("%changelog\n\n" + entry + "\n* Fri Dec 18 2026 A <a@example.com> - 5.0.9", merged)


if __name__ == "__main__":
    unittest.main()

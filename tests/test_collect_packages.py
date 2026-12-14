#! /bin/env python3
#
# SPDX-FileCopyrightText: 2026 Vector Informatik GmbH
#
# SPDX-License-Identifier: MIT
#
"""Tests for scripts/collect_packages.py and the targets in release/packages.json.

Run with: python3 -m unittest discover -s tests -p "test_collect*.py"
"""
import json
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "collect_packages.py"


def target(target_id, release, internal=None):
    t = {
        "id": target_id,
        "image": f"ghcr.io/example/{target_id}:main",
        "release": release,
        "assets": [f"{target_id}-*.bin"],
    }
    if internal is not None:
        t["internal"] = internal
    return t


class CollectPackagesTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_script(self, *args):
        subprocess.run([sys.executable, str(SCRIPT), *args], check=True, stdout=subprocess.DEVNULL)

    def select(self, t):
        source = self.tmp / "build" / t["id"]
        source.mkdir(parents=True)
        (source / f"{t['id']}-1.bin").write_bytes(t["id"].encode())
        self.run_script(
            "select",
            "--target", json.dumps(t),
            "--source", str(source),
            "--dest", str(self.tmp / "targets" / t["id"]),
            "--image-digest", f"sha256:{t['id']}",
        )

    def manifest(self):
        dest = self.tmp / "out"
        self.run_script(
            "manifest",
            "--source", str(self.tmp / "targets"),
            "--dest", str(dest),
            "--version", "5.0.8",
            "--snapshot", "false",
            "--changelog-version", "5.0.8",
            "--silkit-ref", "v5.0.8",
            "--silkit-sha", "0" * 40,
            "--pkg-sha", "1" * 40,
            "--source-date-epoch", "0",
            "--run-url", "https://example.invalid/run",
        )
        with open(dest / "pkg-manifest.json", encoding="utf-8") as f:
            return json.load(f)

    def test_internal_flag_reaches_targets_and_files(self):
        self.select(target("public", release=True))
        self.select(target("internal", release=False, internal=True))
        self.select(target("hidden", release=False, internal=False))

        m = self.manifest()

        flags = {t["id"]: (t["release"], t["internal"]) for t in m["targets"]}
        self.assertEqual(flags, {
            "public": (True, False),
            "internal": (False, True),
            "hidden": (False, False),
        })
        files = {f["target"]: (f["release"], f["internal"]) for f in m["files"]}
        self.assertEqual(files, flags)

    def test_internal_defaults_to_false(self):
        self.select(target("old", release=True))
        m = self.manifest()
        self.assertFalse(m["targets"][0]["internal"])
        self.assertFalse(m["files"][0]["internal"])


class PackagesJsonTest(unittest.TestCase):

    def test_release_and_internal_are_booleans(self):
        # promote.yaml uses jq select(.release): a string such as "internal" would count as true
        with open(REPO / "release" / "packages.json", encoding="utf-8") as f:
            targets = json.load(f)["targets"]
        for t in targets:
            with self.subTest(target=t["id"]):
                self.assertIsInstance(t["release"], bool)
                self.assertIsInstance(t.get("internal", False), bool)

    def test_debian_11_is_internal_only(self):
        with open(REPO / "release" / "packages.json", encoding="utf-8") as f:
            targets = {t["id"]: t for t in json.load(f)["targets"]}
        for target_id in ("debian-11-x86_64-deb", "debian-11-x86_64-tgz"):
            with self.subTest(target=target_id):
                self.assertFalse(targets[target_id]["release"])
                self.assertTrue(targets[target_id]["internal"])


if __name__ == "__main__":
    unittest.main()

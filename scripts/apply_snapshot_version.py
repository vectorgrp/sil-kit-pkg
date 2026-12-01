#! /bin/env python3
#
# SPDX-FileCopyrightText: 2026 Vector Informatik GmbH
#
# SPDX-License-Identifier: MIT
#
"""Set a snapshot version (see check_version.py) in the debian/changelog and
rpm/libsilkit5.spec of a sil-kit-pkg checkout, for a build of sil-kit sources that are newer
than the packaging changelog. Only the working tree is changed, nothing is committed.

debian/changelog gets a new top entry, because dpkg-buildpackage takes the version from it.
The spec gets the version_* defines; its %changelog is left alone.
"""
import argparse
import re
import sys
import time

from pathlib import Path


def debian_entry(version: str, suffix: str, distribution: str, silkit_sha: str,
                 maintainer: str, source_date_epoch: int) -> str:
    date = time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime(source_date_epoch))
    return (
        f"libsilkit ({version}~{suffix}-1ubuntu1) {distribution}; urgency=medium\n"
        f"\n"
        f"  * Development snapshot of vectorgrp/sil-kit@{silkit_sha}\n"
        f"\n"
        f" -- {maintainer}  {date}\n"
        f"\n"
    )


def apply_debian(changelog: str, version: str, suffix: str, silkit_sha: str,
                 maintainer: str, source_date_epoch: int) -> str:
    match = re.match(r"libsilkit\s+\([^)]*\)\s+([^;]+);", changelog)
    if not match:
        raise ValueError(f"cannot parse the first entry of debian/changelog: {changelog.splitlines()[0]}")
    entry = debian_entry(version, suffix, match.group(1).strip(), silkit_sha, maintainer, source_date_epoch)
    return entry + changelog


def apply_spec(spec: str, version: str, suffix: str) -> str:
    values = dict(zip(("major", "minor", "patch"), version.split(".")))
    values["suffix"] = suffix
    for component, value in values.items():
        spec, count = re.subn(rf"^%define version_{component} .*$", f"%define version_{component} {value}",
                              spec, count=1, flags=re.MULTILINE)
        if count != 1:
            raise ValueError(f"no version_{component} in rpm/libsilkit5.spec")
    return spec


def rewrite(path: Path, transform):
    with open(path, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(transform(text))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg-dir", type=Path, required=True)
    ap.add_argument("--version", required=True, help="major.minor.patch")
    ap.add_argument("--suffix", required=True, help="e.g. dev202612010913")
    ap.add_argument("--silkit-sha", required=True)
    ap.add_argument("--maintainer", required=True, help="Name <email>")
    ap.add_argument("--source-date-epoch", type=int, required=True)
    args = ap.parse_args()

    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version):
        sys.exit(f"version must be major.minor.patch: {args.version}")
    if not re.fullmatch(r"[A-Za-z]+[0-9]+", args.suffix):
        sys.exit(f"suffix must be letters followed by digits: {args.suffix}")

    try:
        rewrite(args.pkg_dir / "debian" / "changelog",
                lambda text: apply_debian(text, args.version, args.suffix, args.silkit_sha,
                                          args.maintainer, args.source_date_epoch))
        rewrite(args.pkg_dir / "rpm" / "libsilkit5.spec",
                lambda text: apply_spec(text, args.version, args.suffix))
    except ValueError as ex:
        sys.exit(str(ex))

    print(f"snapshot version {args.version}~{args.suffix}")


if __name__ == "__main__":
    main()

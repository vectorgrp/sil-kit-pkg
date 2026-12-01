#! /bin/env python3
#
# SPDX-FileCopyrightText: 2026 Vector Informatik GmbH
#
# SPDX-License-Identifier: MIT
#
"""Determine the package version from the sil-kit sources and check it against
debian/changelog, rpm/libsilkit5.spec and, optionally, the version delivery expects.

sil-kit is bumped right after a release, while debian/changelog and the spec are only updated
when the next version is released. So:

  sources == changelog   release build, the version (and suffix) of debian/changelog is used
  sources >  changelog   snapshot build, the version gets the suffix dev<YYYYMMDDHHMM> of the
                         sil-kit commit time, e.g. 5.0.9~dev202612010913, which sorts before
                         5.0.9 in dpkg and rpm. apply_snapshot_version.py adds a matching entry
                         to the changelogs of the checkout (nothing is committed).
  sources <  changelog   error, the sil-kit ref is older than the packaging

Prints major, minor, patch, suffix, version, snapshot and changelog_version as key=value lines
(GITHUB_OUTPUT format).
"""
import argparse
import re
import sys
import time

from pathlib import Path


def read(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def deb_version(pkg_dir: Path):
    first_line = read(pkg_dir / "debian" / "changelog").splitlines()[0]
    match = re.match(r"libsilkit\s+\(([0-9]+)\.([0-9]+)\.([0-9]+)~*([A-Za-z]+[0-9]+)?-[0-9]+ubuntu[0-9]+\)", first_line)
    if not match:
        sys.exit(f"cannot parse the version from debian/changelog: {first_line}")
    return (int(match.group(1)), int(match.group(2)), int(match.group(3))), match.group(4) or ""


def rpm_version(pkg_dir: Path):
    spec = read(pkg_dir / "rpm" / "libsilkit5.spec")
    parts = []
    for component in ("major", "minor", "patch"):
        match = re.search(rf"^%define version_{component} ([0-9]+)\s*$", spec, re.MULTILINE)
        if not match:
            sys.exit(f"no version_{component} in rpm/libsilkit5.spec")
        parts.append(int(match.group(1)))
    return tuple(parts)


def silkit_version(silkit_dir: Path):
    header = silkit_dir / "SilKit" / "include" / "silkit" / "capi" / "SilKitVersionMacros.h"
    if header.exists():
        text = read(header)
        pattern = r"^#define SILKIT_VERSION_{} ([0-9]+)\s*$"
    else:
        # sil-kit refs from before the version moved into SilKitVersionMacros.h
        text = read(silkit_dir / "SilKit" / "cmake" / "SilKitVersion.cmake")
        pattern = r"^\s*set\s*\(\s*SILKIT_VERSION_{}\s*([0-9]+)\s*\)\s*$"
    parts = []
    for component in ("MAJOR", "MINOR", "PATCH"):
        match = re.search(pattern.format(component), text, re.MULTILINE)
        if not match:
            sys.exit(f"no SILKIT_VERSION_{component} in the sil-kit sources")
        parts.append(int(match.group(1)))
    return tuple(parts)


def fmt(version) -> str:
    return ".".join(str(v) for v in version)


def snapshot_suffix(source_date_epoch: int) -> str:
    return "dev" + time.strftime("%Y%m%d%H%M", time.gmtime(source_date_epoch))


def resolve(deb, deb_suffix, rpm, sources, expected, source_date_epoch):
    """Return (version, suffix, snapshot), or raise ValueError listing every mismatch."""
    errors = []
    if rpm != deb:
        errors.append(f"rpm/libsilkit5.spec has {fmt(rpm)}, debian/changelog has {fmt(deb)}")
    if expected is not None and expected != sources:
        errors.append(f"expected_version is {fmt(expected)}, the sil-kit sources have {fmt(sources)}")
    if sources < deb:
        errors.append(f"the sil-kit sources have {fmt(sources)}, older than debian/changelog {fmt(deb)}")
    if errors:
        raise ValueError("\n  ".join(errors))

    if sources == deb:
        return sources, deb_suffix, False
    if source_date_epoch is None:
        raise ValueError(f"snapshot build ({fmt(sources)} > changelog {fmt(deb)}) needs --source-date-epoch")
    return sources, snapshot_suffix(source_date_epoch), True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg-dir", type=Path, required=True)
    ap.add_argument("--silkit-dir", type=Path, required=True)
    ap.add_argument("--expected-version", default="", help="major.minor.patch, empty to skip")
    ap.add_argument("--source-date-epoch", type=int, default=None,
                    help="commit time of the sil-kit ref, for the suffix of a snapshot build")
    args = ap.parse_args()

    deb, deb_suffix = deb_version(args.pkg_dir)
    expected = None
    if args.expected_version:
        expected = tuple(int(v) for v in args.expected_version.split("-")[0].split("."))

    try:
        version, suffix, snapshot = resolve(
            deb, deb_suffix, rpm_version(args.pkg_dir), silkit_version(args.silkit_dir),
            expected, args.source_date_epoch)
    except ValueError as ex:
        sys.exit(f"version mismatch:\n  {ex}")

    if snapshot:
        print(f"snapshot build: sil-kit {fmt(version)}, packaging changelog {fmt(deb)}", file=sys.stderr)

    major, minor, patch = version
    print(f"major={major}")
    print(f"minor={minor}")
    print(f"patch={patch}")
    print(f"suffix={suffix}")
    print(f"version={fmt(version)}")
    print(f"snapshot={'true' if snapshot else 'false'}")
    print(f"changelog_version={fmt(deb)}")


if __name__ == "__main__":
    main()

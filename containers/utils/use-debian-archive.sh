#!/bin/sh
# SPDX-FileCopyrightText: 2026 Vector Informatik GmbH
#
# SPDX-License-Identifier: MIT
#
# Point apt at archive.debian.org for a Debian release that has left the regular mirrors.
# Bullseye (Debian 11): deb.debian.org still serves the bullseye-security index but no longer
# its packages (404), archive.debian.org has all three suites. http is fine: apt checks the
# signatures with the keyring of the image, and ca-certificates is not installed yet.
set -eu

. /etc/os-release
codename="${VERSION_CODENAME}"

rm -f /etc/apt/sources.list.d/debian.sources
cat > /etc/apt/sources.list <<SOURCES
deb http://archive.debian.org/debian ${codename} main
deb http://archive.debian.org/debian ${codename}-updates main
deb http://archive.debian.org/debian-security ${codename}-security main
SOURCES
echo "apt sources for ${codename} now point at archive.debian.org"

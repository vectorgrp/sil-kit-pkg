# SPDX-FileCopyrightText: 2026 Vector Informatik GmbH
#
# SPDX-License-Identifier: MIT
#
# Build image for the Debian 11 (bullseye) packages (.deb and .tar.gz).
# Package list follows containers/ubuntu-2004.
# The base image is pinned by digest, apt reads archive.debian.org (bullseye has left the
# regular mirrors, see utils/use-debian-archive.sh). A rebuild of this image can therefore
# install newer package versions; the installed versions
# are recorded in /etc/sil-kit-pkg-image-packages.txt, and reproducibility of the
# packages comes from pinning this image by digest in release/packages.json.

# debian:11
FROM docker.io/library/debian@sha256:6f519a81440354a85eb592c5f32109ab80605f6b892455983a6f618bf87fabe9

ARG CMAKE_VERSION=4.3.4

ENV LC_ALL=C.UTF-8
ENV LANG=C.UTF-8
ENV DEBIAN_FRONTEND=noninteractive

COPY --from=utils install-cmake.sh /tmp/install-cmake.sh
COPY --from=utils use-debian-archive.sh /tmp/use-debian-archive.sh

RUN sh /tmp/use-debian-archive.sh \
&&  apt-get update \
&&  apt-get install --no-install-recommends --no-install-suggests -y \
      binutils \
      build-essential \
      ca-certificates \
      clang \
      curl \
      debhelper \
      devscripts \
      dh-make \
      dpkg-dev \
      doxygen \
      dwz \
      g++ \
      gcc \
      git \
      gpg-agent \
      locales \
      ninja-build \
      python3 \
      python3-pip \
      python3-venv \
      software-properties-common \
      tzdata \
      wget \
      zip \
&&  sh /tmp/install-cmake.sh \
&&  dpkg-query -W -f '${Package} ${Version}\n' > /etc/sil-kit-pkg-image-packages.txt \
&&  apt-get clean \
&&  rm -rf /var/lib/apt/lists/* /tmp/install-cmake.sh /tmp/use-debian-archive.sh

ENV PATH="/opt/cmake/bin:${PATH}"

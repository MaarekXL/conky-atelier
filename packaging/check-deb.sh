#!/bin/sh
# Run from the checkout on a GitHub runner or a workstation with Docker.
set -eu
cd "$(dirname "$0")/.."
set --
if [ -n "${ATELIER_REPORT_DIR:-}" ]; then
    mkdir -p "$ATELIER_REPORT_DIR"
    reports=$(CDPATH= cd -- "$ATELIER_REPORT_DIR" && pwd -P)
    set -- --mount "type=bind,src=$reports,dst=/reports"
fi
docker run --rm -v "$PWD:/src:ro" "$@" -w /src debian:13-slim sh -eu -c '
    export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
    apt-get update -qq
    ./packaging/build-deb.sh /tmp/packages
    apt-get install -y --no-install-recommends /tmp/packages/*.deb fonts-dejavu-core xvfb xauth
    ./harness installed --out /reports
    cd /tmp/packages
    set -- *.deb
    test "$#" -eq 1
    dpkg-deb --info "$1"
    sha256sum "$1" > /reports/package.sha256
    cd /src/packages
    sha256sum -c /reports/package.sha256
    # The checks above ran on a new installation. Now upgrade the 1.2.5 package.
    apt-get purge -y conky-atelier
    test ! -e /usr/share/conky-atelier
    apt-get install -y --no-install-recommends ./conky-atelier_1.2.5-1_all.deb
    test ! -e /usr/share/conky-atelier/scene_player.py
    apt-get install -y --no-install-recommends /tmp/packages/*.deb
    dpkg --verify conky-atelier
    dpkg-query -W conky-atelier | tee /reports/upgrade.txt
'

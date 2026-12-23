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
'

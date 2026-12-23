#!/bin/sh
# Run from the checkout on a GitHub runner or a workstation with Docker.
set -eu
cd "$(dirname "$0")/.."
docker run --rm -v "$PWD:/src:ro" -w /src debian:13-slim sh -eu -c '
    export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
    apt-get update -qq
    apt-get install -y --no-install-recommends python3-pyqt6 conky-all fonts-dejavu-core
    PYTHONPATH=atelier QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest discover -s tests -v
    ./packaging/build-deb.sh /tmp/packages
    cd /tmp/packages
    set -- *.deb
    test "$#" -eq 1
    dpkg-deb --info "$1"
    sha256sum "$1" > package.sha256
    cd /src/packages
    sha256sum -c /tmp/packages/package.sha256
'

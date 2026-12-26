#!/bin/sh
# Run from the checkout on a GitHub runner or a workstation with Docker.
# ATELIER_IMAGE=ubuntu:26.04 checks another distribution.
set -eu
cd "$(dirname "$0")/.."
set --
if [ -n "${ATELIER_REPORT_DIR:-}" ]; then
    mkdir -p "$ATELIER_REPORT_DIR"
    reports=$(CDPATH= cd -- "$ATELIER_REPORT_DIR" && pwd -P)
    set -- --mount "type=bind,src=$reports,dst=/reports"
fi
docker run --rm -v "$PWD:/src:ro" "$@" -w /src "${ATELIER_IMAGE:-debian:13-slim}" sh -eu -c '
    export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
    apt-get update -qq
    ./packaging/build-deb.sh /tmp/packages
    # Another folder, time zone and umask must give the same bytes.
    mkdir "/tmp/other folder"
    cp -r atelier packaging conky.conf dashboard.lua materiel.lua apercu-conky.png "/tmp/other folder"
    (umask 077; TZ=Asia/Tokyo "/tmp/other folder/packaging/build-deb.sh" "/tmp/other folder/out")
    cmp /tmp/packages/*.deb "/tmp/other folder/out/"*.deb
    apt-get install -y --no-install-recommends /tmp/packages/*.deb fonts-dejavu-core xvfb xauth \
        qml6-module-org-kde-layershell qt6-wayland sway weston grim xdotool picom x11-xserver-utils
    export ATELIER_WAYLAND=1
    ./harness installed --timeout 900 --out /reports
    cd /tmp/packages
    set -- *.deb
    test "$#" -eq 1
    dpkg-deb --info "$1"
    sha256sum "$1" > /reports/package.sha256
    # Other distributions compress the same content differently.
    cd /src/packages
    if grep -qx "ID=debian" /etc/os-release; then
        sha256sum -c /reports/package.sha256
    fi
    # The checks above ran on a new installation. Now upgrade the plan reference and the last releases.
    for old in 1.2.5 1.2.8 1.3.0 1.3.1 1.3.2 1.4.0 1.5.0 1.6.0 1.7.0 1.8.0 1.9.0 1.10.0 1.11.0 1.12.0 1.12.1 1.13.0; do
        apt-get purge -y conky-atelier
        test ! -e /usr/share/conky-atelier
        apt-get install -y --no-install-recommends ./conky-atelier_$old-1_all.deb
        dpkg-query -W conky-atelier | grep -qF "$old-1"
        # An administrator leaves compiled code behind. The new version must not run it.
        python3 -m compileall -q /usr/share/conky-atelier
        apt-get install -y --no-install-recommends /tmp/packages/*.deb
        dpkg --verify conky-atelier
        loaded=$(cd /usr/share/conky-atelier && python3 -c "import portable; print(portable.VERSION)")
        dpkg-query -W conky-atelier | grep -qF "$loaded-1"
        echo "$old → $(dpkg-query -W conky-atelier)" | tee -a /reports/upgrade.txt
    done
'

#!/bin/sh
# Build a local Flatpak bundle: build-flatpak.sh [folder]. Nothing is published or installed.
# The folder needs several gigabytes and a Linux file system.
set -eu
id=io.github.MaarekXL.ConkyAtelier
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
work=${1:-"${XDG_CACHE_HOME:-$HOME/.cache}/conky-atelier-flatpak"}
version=$(sed -n 's/^Version: \(.*\)-.*/\1/p' "$root/packaging/control")
bundle=conky-atelier_${version}_$(flatpak --default-arch).flatpak
mkdir -p "$work"
cd "$work"
flatpak-builder --user --install-deps-from=flathub --force-clean --disable-rofiles-fuse \
    --state-dir="$work/state" --repo="$work/repo" "$work/build" "$root/packaging/flatpak/$id.yml"
flatpak build-bundle "$work/repo" "$work/$bundle" "$id" stable \
    --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo
sha256sum "$bundle"

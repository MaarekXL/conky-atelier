#!/bin/sh
set -eu
umask 022  # same permissions and checksum for every builder
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
output=${1:-"$root/packages"}
stage=$(mktemp -d)
trap 'rm -r -- "$stage"' EXIT
cd "$root"
install -d "$stage/DEBIAN" "$stage/etc/xdg/autostart" "$output"
install -m 644 packaging/control "$stage/DEBIAN/control"
packaging/install-files.sh "$stage" /usr
sed '/^MimeType=/d; s/^Exec=.*/Exec=conky-atelier --session/' packaging/conky-atelier.desktop > "$stage/etc/xdg/autostart/conky-atelier.desktop"
version=$(sed -n 's/^Version: //p' packaging/control)
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-0}
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$stage" "$output/conky-atelier_${version}_all.deb"

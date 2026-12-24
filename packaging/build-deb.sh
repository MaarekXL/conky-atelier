#!/bin/sh
set -eu
umask 022  # same permissions and checksum for every builder
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
output=${1:-"$root/packages"}
stage=$(mktemp -d)
trap 'rm -r -- "$stage"' EXIT
cd "$root"
install -d "$stage/DEBIAN" "$stage/usr/share/conky-atelier/dashboard" "$stage/usr/share/conky-atelier/examples/gallery" "$stage/usr/bin" "$stage/etc/xdg/autostart" "$output"
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 644 atelier/*.py atelier/Reactor.qml atelier/ModelView.qml atelier/Studio.qml atelier/Layer.qml atelier/plasma.vert atelier/plasma.frag atelier/conky-atelier.png "$stage/usr/share/conky-atelier/"
install -m 644 atelier/examples/Ventilateur.glb "$stage/usr/share/conky-atelier/examples/"
install -m 644 atelier/examples/gallery/*.jpg "$stage/usr/share/conky-atelier/examples/gallery/"
install -m 644 conky.conf dashboard.lua materiel.lua apercu-conky.png "$stage/usr/share/conky-atelier/dashboard/"
install -Dm 644 atelier/conky-atelier.png "$stage/usr/share/icons/hicolor/256x256/apps/conky-atelier.png"
install -Dm 644 packaging/conky-atelier.desktop "$stage/usr/share/applications/conky-atelier.desktop"
install -Dm 644 packaging/conky-atelier.xml "$stage/usr/share/mime/packages/conky-atelier.xml"
sed '/^MimeType=/d; s/^Exec=.*/Exec=conky-atelier --session/' packaging/conky-atelier.desktop > "$stage/etc/xdg/autostart/conky-atelier.desktop"
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/python3 /usr/share/conky-atelier/app.py "$@"' > "$stage/usr/bin/conky-atelier"
chmod 755 "$stage/usr/bin/conky-atelier"
version=$(sed -n 's/^Version: //p' packaging/control)
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-0}
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$stage" "$output/conky-atelier_${version}_all.deb"

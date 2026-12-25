#!/bin/sh
# Copy the application below a prefix: install-files.sh DESTINATION PREFIX. Shared by the Debian package and the Flatpak.
set -eu
umask 022
cd "$(dirname "$0")/.."
target=$1$2
install -d "$target/share/conky-atelier/dashboard" "$target/share/conky-atelier/examples/gallery" "$target/bin"
install -m 644 atelier/*.py atelier/Reactor.qml atelier/ModelView.qml atelier/Studio.qml atelier/Veil.qml atelier/veil.frag atelier/Widgets.js atelier/Layer.qml atelier/plasma.vert atelier/plasma.frag atelier/effect.vert atelier/glass.frag atelier/hologram.frag atelier/energy.frag atelier/lava.frag atelier/shader.vert atelier/shader.frag atelier/Pixel.ttf atelier/conky-atelier.png "$target/share/conky-atelier/"
install -m 644 atelier/examples/Ventilateur.glb "$target/share/conky-atelier/examples/"
install -m 644 atelier/examples/gallery/*.jpg "$target/share/conky-atelier/examples/gallery/"
install -m 644 conky.conf dashboard.lua materiel.lua apercu-conky.png "$target/share/conky-atelier/dashboard/"
install -Dm 644 atelier/conky-atelier.png "$target/share/icons/hicolor/256x256/apps/conky-atelier.png"
install -Dm 644 packaging/conky-atelier.desktop "$target/share/applications/conky-atelier.desktop"
install -Dm 644 packaging/conky-atelier.xml "$target/share/mime/packages/conky-atelier.xml"
printf '%s\n' '#!/bin/sh' "exec /usr/bin/python3 $2/share/conky-atelier/app.py \"\$@\"" > "$target/bin/conky-atelier"
chmod 755 "$target/bin/conky-atelier"

#!/bin/sh
# Add the Flatpak built by build-flatpak.sh to a signed repository that any web server can host:
#   flatpak-repo.sh <site folder> <site address> <GPG key> [build folder]
# Run it again on the same folder for each version. Nothing is published.
set -eu
[ $# -ge 3 ] || { sed -n '2,4s/^# //p' "$0"; exit 2; }
id=io.github.MaarekXL.ConkyAtelier
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p "$1"
site=$(CDPATH= cd -- "$1" && pwd)
url=${2%/}
key=$3
work=${4:-"${XDG_CACHE_HOME:-$HOME/.cache}/conky-atelier-flatpak"}
version=$(sed -n 's/^Version: \(.*\)-.*/\1/p' "$root/packaging/control")
arch=$(flatpak --default-arch)
ref=app/$id/$arch/stable

fingerprint=$(gpg --batch --with-colons --list-secret-keys "$key" | sed -n 's/^fpr:*\([0-9A-F]*\):$/\1/p' | head -1)
[ -n "$fingerprint" ] || { echo "No secret key for $key" >&2; exit 1; }
built=$(ostree --repo="$work/repo" cat "$ref" "/files/share/metainfo/$id.metainfo.xml" |
    sed -n 's/.*<release version="\([^"]*\)".*/\1/p' | head -1)
[ "$built" = "$version" ] || { echo "The build is $built, not $version: run build-flatpak.sh first" >&2; exit 1; }

ostree --repo="$site/repo" init --mode=archive-z2
mkdir -p "$site/repo/refs/remotes" "$site/repo/refs/mirrors" "$site/repo/extensions"  # Git drops empty folders
flatpak build-commit-from --src-repo="$work/repo" --src-ref="$ref" --gpg-sign="$fingerprint" \
    --no-update-summary --subject="Conky Atelier $version" "$site/repo" "$ref"
flatpak build-update-repo --title="Conky Atelier" --homepage="$url/" --default-branch=stable \
    --gpg-sign="$fingerprint" --generate-static-deltas --prune --prune-depth=1 "$site/repo"

public=$(gpg --batch --export "$fingerprint" | base64 -w0)
cat > "$site/conky-atelier.flatpakref" <<EOF
[Flatpak Ref]
Name=$id
Branch=stable
Title=Conky Atelier
Homepage=https://github.com/MaarekXL/conky-atelier
Url=$url/repo/
SuggestRemoteName=conky-atelier
RuntimeRepo=https://dl.flathub.org/repo/flathub.flatpakrepo
IsRuntime=false
GPGKey=$public
EOF
cat > "$site/conky-atelier.flatpakrepo" <<EOF
[Flatpak Repo]
Title=Conky Atelier
Comment=Animated desktop dashboards
Homepage=https://github.com/MaarekXL/conky-atelier
Url=$url/repo/
DefaultBranch=stable
GPGKey=$public
EOF
sed -e "s|@URL@|$url|g" -e "s|@VERSION@|$version|g" -e "s|@FINGERPRINT@|$fingerprint|g" \
    "$root/packaging/flatpak/index.html" > "$site/index.html"
install -m 644 "$root/docs/images/demo-en.webp" "$site/demo.webp"
touch "$site/.nojekyll"  # GitHub Pages would leave files out
printf '%s\n' /repo/.lock /repo/state/ /repo/tmp/ > "$site/.gitignore"
echo "Conky Atelier $version, $arch, signed by $fingerprint: $site"

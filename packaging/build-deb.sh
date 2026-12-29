#!/usr/bin/env bash
set -euo pipefail
umask 022
cd "$(dirname "$0")/.."

version=${1:?Informe a versão Debian sem o prefixo v}
dpkg --validate-version "$version"
[[ $version =~ ^[0-9][0-9a-zA-Z.+~-]*$ ]] || exit 1

root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
chmod 0755 "$root"
lib="$root/usr/lib/private-cli"
doc="$root/usr/share/doc/private-cli"
install -d "$root/DEBIAN" "$root/usr/bin" "$lib/private_cli" "$doc" dist
install -m 0644 private.py "$lib/private"
install -m 0644 private_cli/*.py "$lib/private_cli/"
install -m 0644 LICENSE "$doc/copyright"
install -m 0755 send.sh "$lib/"

# Use o Python do Ubuntu mesmo quando houver um ambiente virtual ativo.
cat > "$lib/private.sh" <<'LAUNCHER'
#!/bin/sh
exec /usr/bin/python3 -E -s -B -X utf8 /usr/lib/private-cli/private "$@"
LAUNCHER
chmod 0755 "$lib/private.sh"
ln -s ../lib/private-cli/private.sh "$root/usr/bin/private"
ln -s ../lib/private-cli/send.sh "$root/usr/bin/private-send"

cat > "$root/DEBIAN/control" <<CONTROL
Package: private-cli
Version: $version
Section: utils
Priority: optional
Architecture: all
Maintainer: Malnati <35036961+Malnati@users.noreply.github.com>
Depends: python3 (>= 3.10), ca-certificates
Suggests: python3-qrcode
Homepage: https://github.com/Malnati/private-cli
Description: Command-line client for Private Topic
 Manage providers, topics, devices and integrations and publish messages.
CONTROL

cd dist
deb="private-cli_${version}_all.deb"
dpkg-deb -Zxz --root-owner-group --build "$root" "$deb"
sha256sum "$deb" > SHA256SUMS

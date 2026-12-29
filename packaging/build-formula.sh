#!/usr/bin/env bash
# Gere a fórmula a partir do commit testado e do arquivo público do GitHub.
set -euo pipefail
cd "$(dirname "$0")/.."
version=${1:?Informe a versão sem o prefixo v}
[[ $version =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]] || exit 1
commit=$(git rev-parse HEAD)
url="https://github.com/Malnati/private-cli/archive/$commit.tar.gz"
digest=$(curl -fsSL --retry 3 "$url" | shasum -a 256 | cut -d' ' -f1)
mkdir -p dist
sed -e "s|@URL@|$url|" -e "s/@VERSION@/$version/" -e "s/@SHA256@/$digest/" \
    packaging/private-cli.rb.in > dist/private-cli.rb

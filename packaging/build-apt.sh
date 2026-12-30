#!/usr/bin/env bash
# Reconstrói o Pages apenas com arquivos públicos. Nunca lê o chaveiro pessoal.
set -euo pipefail
umask 022
here=$(cd "$(dirname "$0")" && pwd)
source_dir=$here/apt
site=${1:?Informe um diretório de saída novo}
verify=$(mktemp -d)
trap 'rm -rf -- "$verify"' EXIT
mkdir "$site"
install -m 0644 "$source_dir/index.html" "$site/index.html"
install -Dm 0644 "$here/../docs/setup.html" "$site/docs/setup.html"
mkdir "$site/apt"
cd "$site/apt"
install -m 0644 "$source_dir/redirect.html" index.html
install -m 0644 "$here/private-cli.asc" "$source_dir/InRelease" "$source_dir/Release.gpg" .
echo '3cc7a7ce40bd2efb28ae231a8087faa62bdae7e7daef323c20d2913c186d1d87  private-cli.asc' | sha256sum -c -
gpg=(gpg --batch --homedir "$verify" --no-auto-key-retrieve)
"${gpg[@]}" --import private-cli.asc
"${gpg[@]}" --list-keys 966A471AC9C8E05D60CF5747B5557784DFED9CAD >/dev/null
# O texto recuperado de InRelease deve coincidir com a assinatura destacada.
"${gpg[@]}" --decrypt InRelease > Release
"${gpg[@]}" --verify Release.gpg Release
"$here/apt-index.sh" "$source_dir/pool.sha256"
for file in Packages Packages.gz; do
    grep -Fx " $(sha256sum "$file" | cut -d' ' -f1) $(stat -c %s "$file") $file" Release
done

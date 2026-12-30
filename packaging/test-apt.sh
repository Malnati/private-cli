#!/usr/bin/env bash
# Valida com o APT real, sem alterar fontes, pacotes ou caches do sistema.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
site=${1:?Informe o diretório do site ou a URL do Pages}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
site=${site%/}
if [[ $site != https://* ]]; then
    site=file://$(realpath "$site")
fi
fetch() {
    if [[ $site == https://* ]]; then
        curl -fsSL --retry 3 --max-time 60 "$site/apt/$1" -o "$2"
    else
        cp "${site#file://}/apt/$1" "$2"
    fi
}
fetch private-cli.asc "$work/key.asc"
fetch InRelease "$work/InRelease"
fetch Release.gpg "$work/Release.gpg"
cmp "$here/private-cli.asc" "$work/key.asc"
cmp "$here/apt/InRelease" "$work/InRelease"
cmp "$here/apt/Release.gpg" "$work/Release.gpg"
cd "$work"
mkdir -p lists/partial archives/partial empty
touch status
echo "deb [signed-by=$work/key.asc] $site/apt/ ./" > sources.list
cat > apt.conf <<CONF
Dir::Etc::Parts "$work/empty";
Dir::Etc::Main "/dev/null";
Dir::Etc::sourcelist "$work/sources.list";
Dir::Etc::sourceparts "$work/empty";
Dir::State::lists "$work/lists/";
Dir::State::status "$work/status";
Dir::Cache "$work/";
Dir::Cache::archives "$work/archives/";
Acquire::Languages "none";
APT::Update::Error-Mode "any";
CONF
export APT_CONFIG="$work/apt.conf" LC_ALL=C
apt-get update
apt-cache policy private-cli
read -r digest path < <(tail -n 1 "$here/apt/pool.sha256")
deb=${path#pool/}
version=${deb#private-cli_}
version=${version%_all.deb}
[[ $(apt-cache policy private-cli | awk '/Candidate:/ {print $2}') == "$version" ]]
apt-get download private-cli
printf '%s  %s\n' "$digest" "$deb" | sha256sum -c -
# Um cliente com índice em cache ainda pode solicitar uma versão anterior.
while read -r hash package; do
    [[ $package == "$path" ]] && continue
    [[ $package =~ ^pool/private-cli_[0-9]+\.[0-9]+\.[0-9]+_all\.deb$ ]]
    fetch "$package" "${package#pool/}"
    printf '%s  %s\n' "$hash" "${package#pool/}" | sha256sum -c -
done < "$here/apt/pool.sha256"
dpkg-deb -x "$deb" extract
# O lançador Debian usa /usr/lib absoluto. Teste o módulo extraído sem instalar.
cli=extract/usr/lib/private-cli/private
[[ $(python3 -E -B "$cli" --version) == "private-cli $version" ]]
[[ $(python3 -E -B "$cli" send --version) == "private-cli $version" ]]
echo "OK · Private CLI $version via APT"

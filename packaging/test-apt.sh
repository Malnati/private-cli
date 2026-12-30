#!/usr/bin/env bash
# Valida com o APT real, sem alterar fontes, pacotes ou caches do sistema.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
site=${1:?Informe o diretório do site ou a URL do Pages}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
if [[ $site == https://* ]]; then
    site=${site%/}
    curl -fsSL --retry 3 "$site/apt/private-cli.asc" -o "$work/key.asc"
    curl -fsSL --retry 3 "$site/apt/InRelease" -o "$work/InRelease"
else
    site=file://$(realpath "$site")
    cp "${site#file://}/apt/private-cli.asc" "$work/key.asc"
    cp "${site#file://}/apt/InRelease" "$work/InRelease"
fi
cmp "$here/private-cli.asc" "$work/key.asc"
cmp "$here/apt/InRelease" "$work/InRelease"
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
dpkg-deb -x "$deb" extract
# O lançador Debian usa /usr/lib absoluto. Teste o módulo extraído sem instalar.
cli=extract/usr/lib/private-cli/private
[[ $(python3 -E -B "$cli" --version) == "private-cli $version" ]]
[[ $(python3 -E -B "$cli" send --version) == "private-cli $version" ]]
echo "OK · Private CLI $version via APT"

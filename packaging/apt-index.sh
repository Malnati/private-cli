#!/usr/bin/env bash
# Execute em um diretório vazio. O manifesto inclui pacotes de índices anteriores.
set -euo pipefail
manifest=${1:?Informe o caminho de pool.sha256}
mkdir pool
previous=
while read -r digest path extra; do
    [[ $digest =~ ^[0-9a-f]{64}$ && -z $extra ]]
    [[ $path =~ ^pool/private-cli_([0-9]+\.[0-9]+\.[0-9]+)_all\.deb$ ]]
    version=${BASH_REMATCH[1]}
    [[ -z $previous ]] || dpkg --compare-versions "$version" gt "$previous"
    previous=$version
    gh release download "v$version" --repo Malnati/private-cli --pattern "${path#pool/}" --dir pool
    printf '%s  %s\n' "$digest" "$path" | sha256sum -c -
    [[ $(dpkg-deb -f "$path" Package) == private-cli ]]
    [[ $(dpkg-deb -f "$path" Version) == "$version" ]]
    [[ $(dpkg-deb -f "$path" Architecture) == all ]]
done < "$manifest"
[[ -n $previous ]]
dpkg-scanpackages --hash sha256 pool /dev/null > Packages
grep -Fx "Filename: pool/private-cli_${previous}_all.deb" Packages
gzip -n -9 -c Packages > Packages.gz

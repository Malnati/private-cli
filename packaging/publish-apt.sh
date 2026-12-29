#!/usr/bin/env bash
# Execute na máquina de assinatura depois da publicação no GitHub Releases.
set -euo pipefail
umask 022
repo=Malnati/private-cli
key=966A471AC9C8E05D60CF5747B5557784DFED9CAD
public_key="$(cd "$(dirname "$0")" && pwd)/private-cli.asc"
tag=${1:?Uso: packaging/publish-apt.sh vMAJOR.MINOR.PATCH}
[[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || exit 1
version=${tag#v}
deb="private-cli_${version}_all.deb"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"

# Importe só a chave pública em um chaveiro separado para validar o resultado.
mkdir -m 700 verify
gpg --homedir "$work/verify" --batch --import "$public_key"
gpg --homedir "$work/verify" --batch --list-keys "$key" >/dev/null
[[ $(gh api "repos/$repo/releases/latest" --jq .tag_name) == "$tag" ]] || {
    echo "Use a tag da release estável mais recente." >&2
    exit 1
}
gh release download "$tag" --repo "$repo" --pattern "$deb" --pattern SHA256SUMS
[[ $(sha256sum "$deb") == "$(cat SHA256SUMS)" ]]
[[ $(dpkg-deb -f "$deb" Package) == private-cli ]]
[[ $(dpkg-deb -f "$deb" Version) == "$version" ]]
[[ $(dpkg-deb -f "$deb" Architecture) == all ]]

git clone --quiet --depth 1 --single-branch --branch gh-pages "https://github.com/$repo.git" site
mkdir -p site/apt/pool
cd site/apt
if [[ -f Packages ]]; then
    previous=$(awk '/^Version: / { print $2; exit }' Packages)
    dpkg --compare-versions "$version" ge "$previous"
fi
if [[ -f pool/$deb ]]; then
    cmp "$work/$deb" "pool/$deb"
fi
install -m 0644 "$work/$deb" pool/
install -m 0644 "$public_key" private-cli.asc

# O índice aponta para a versão mais recente. Mantenha os pacotes antigos
# disponíveis para clientes com uma cópia anterior do índice.
dpkg-scanpackages --hash sha256 pool /dev/null > Packages
grep -Fx "Filename: pool/$deb" Packages
gzip -n -9 -c Packages > Packages.gz
{
    echo 'Origin: Malnati'
    echo 'Label: Private CLI'
    echo "Date: $(LC_ALL=C date -Ru)"
    echo 'Description: Private CLI for Ubuntu'
    echo 'SHA256:'
    for file in Packages Packages.gz; do
        printf ' %s %s %s\n' "$(sha256sum "$file" | cut -d' ' -f1)" "$(stat -c %s "$file")" "$file"
    done
} > Release

sign=(gpg --batch --yes --local-user "$key" --digest-algo SHA256)
"${sign[@]}" --clearsign --output InRelease Release
"${sign[@]}" --armor --detach-sign --output Release.gpg Release
gpg --homedir "$work/verify" --batch --verify InRelease
gpg --homedir "$work/verify" --batch --verify Release.gpg Release

git add -- pool/"$deb" private-cli.asc Packages Packages.gz Release Release.gpg InRelease
git commit -m "Publicar private-cli $tag no repositório APT"
git push origin HEAD:gh-pages

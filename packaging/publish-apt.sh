#!/usr/bin/env bash
# Na máquina de assinatura, prepare a atualização para revisão em main.
set -euo pipefail
umask 022
repo=Malnati/private-cli
key=966A471AC9C8E05D60CF5747B5557784DFED9CAD
here=$(cd "$(dirname "$0")" && pwd)
tag=${1:?Uso: packaging/publish-apt.sh vMAJOR.MINOR.PATCH}
[[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || exit 1
version=${tag#v}
deb="private-cli_${version}_all.deb"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"

[[ $(gh api "repos/$repo/releases/latest" --jq .tag_name) == "$tag" ]] || {
    echo "Use a tag da release estável mais recente." >&2
    exit 1
}
gh release download "$tag" --repo "$repo" --pattern SHA256SUMS
read -r digest name extra < SHA256SUMS
[[ $name == "$deb" && $digest =~ ^[0-9a-f]{64}$ && -z $extra ]]
cp "$here/apt/pool.sha256" pool.sha256
printf '%s  pool/%s\n' "$digest" "$deb" >> pool.sha256
"$here/apt-index.sh" "$work/pool.sha256"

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

sign=(gpg --batch --local-user "$key" --digest-algo SHA256)
"${sign[@]}" --clearsign --output InRelease Release
"${sign[@]}" --armor --detach-sign --output Release.gpg Release
mkdir -m 700 verify
gpg --homedir "$work/verify" --batch --import "$here/private-cli.asc"
gpg --homedir "$work/verify" --batch --verify InRelease
gpg --homedir "$work/verify" --batch --verify Release.gpg Release
install -m 0644 InRelease Release.gpg pool.sha256 "$here/apt/"
echo "Índice assinado para $tag. Revise os três arquivos de packaging/apt e abra um PR para main."

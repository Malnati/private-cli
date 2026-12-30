#!/usr/bin/env bash
# Execute em um runner macOS descartável.
set -euo pipefail
tap=local/private-cli
formula=$tap/private-cli
brew tap-new "$tap"
cp dist/private-cli.rb "$(brew --repository "$tap")/Formula/private-cli.rb"
brew install --formula "$formula"
brew test "$formula"
cd "$(mktemp -d)"
export XDG_CONFIG_HOME="$PWD/config"
private --help
private-send --help
private provider list
private provider link default --qr
prefix=$(brew --prefix)
brew uninstall "$formula"
for cmd in private private-send; do
    test ! -e "$prefix/bin/$cmd"
    test ! -L "$prefix/bin/$cmd"
done

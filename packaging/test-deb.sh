#!/bin/sh
# Execute apenas em um contêiner Ubuntu descartável, com dist montado em /pkg.
set -eu
cd /pkg
sha256sum -c SHA256SUMS
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
read -r _ deb < SHA256SUMS
apt-get install -y --no-install-recommends "./$deb"
cd /tmp
python3 -V
version=$(dpkg-query -W -f='${Version}' private-cli)
test "$(private --version)" = "private-cli $version"
test "$(private-send --version)" = "private-cli $version"
private --help > help.txt
private-send --help > send-help.txt
grep -F 'Uso private ' help.txt
grep -F 'Uso private send ' send-help.txt
private provider list
apt-get remove -y private-cli
test ! -e /usr/lib/private-cli
test ! -L /usr/bin/private
test ! -L /usr/bin/private-send

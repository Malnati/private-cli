#!/bin/sh
set -eu
path=$(readlink -f -- "$0" 2>/dev/null) || {
    echo 'ERRO · Caminho inválido. Restaure o link para test.sh e confira as permissões.' >&2
    exit 1
}
if ! command -v python3 >/dev/null 2>&1 || [ ! -r "${path%/*}/run_tests.py" ]; then
    echo 'ERRO · Testes indisponíveis. Instale Python 3.10+ e restaure run_tests.py.' >&2
    exit 1
fi
exec python3 -E -X utf8 "${path%/*}/run_tests.py"

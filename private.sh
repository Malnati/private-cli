#!/bin/sh
set -eu
path=$(readlink -f -- "$0" 2>/dev/null) || {
    echo 'ERRO · Caminho inválido. Restaure o link para private.sh e confira as permissões.' >&2
    exit 1
}
if ! command -v python3 >/dev/null 2>&1 || [ ! -r "${path%/*}/private.py" ]; then
    echo 'ERRO · Instalação incompleta. Instale Python 3.10+ e confira private.py no repositório.' >&2
    exit 1
fi
exec python3 -E -X utf8 "${path%/*}/private.py" "$@"

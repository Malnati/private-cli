#!/bin/sh
set -eu
path=$(readlink -f -- "$0" 2>/dev/null) || {
    echo 'ERRO · Caminho inválido. Restaure o link para send.sh e confira as permissões.' >&2
    exit 1
}
if [ ! -x "${path%/*}/private.sh" ]; then
    echo 'ERRO · Lançador indisponível. Restaure private.sh e conceda permissão de execução.' >&2
    exit 1
fi
exec "${path%/*}/private.sh" send "$@"

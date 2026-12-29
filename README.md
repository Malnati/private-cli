<h1 align="center"><img src="docs/capa.svg" alt="Private CLI — Tópicos e aparelhos no terminal" width="100%"></h1>

<p align="center">
  <a href="https://github.com/Malnati/private-cli/actions/workflows/test.yml"><img alt="Testes no Ubuntu" src="https://github.com/Malnati/private-cli/actions/workflows/test.yml/badge.svg"></a>
  <a href="#instalação-no-ubuntu"><img alt="Python 3.10 ou superior" src="https://img.shields.io/badge/Python-3.10%2B-286699?logo=python&amp;logoColor=white"></a>
  <a href="send.sh"><img alt="Bash e sh" src="https://img.shields.io/badge/Terminal-Bash%20%2F%20sh-13775a?logo=gnubash&amp;logoColor=white"></a>
  <a href="LICENSE"><img alt="Licença MIT" src="https://img.shields.io/badge/Licen%C3%A7a-MIT-475569"></a>
</p>

<p align="center">
  <a href="docs/operacao.md#provedores"><strong>Provedores</strong></a> ·
  <a href="docs/operacao.md#tópicos">Tópicos</a> ·
  <a href="docs/operacao.md#pareamento">Pareamento</a> ·
  <a href="docs/integracoes.md">Integrações</a> ·
  <a href="docs/operacao.md#automação">Automação</a> ·
  <a href="docs/operacao.md#diagnóstico">Diagnóstico</a>
</p>

Administre o [Private Topic](https://github.com/Malnati/private-topic) e envie mensagens pelo terminal. O CLI segue os fluxos do [Private Dashboard](https://github.com/Malnati/private-dashboard) e acessa diretamente a API HTTPS de cada provedor. Os perfis e apelidos ficam no computador do operador. Tópicos, permissões, aparelhos e entregas ficam no servidor.

## Instalação no Ubuntu

Use Ubuntu 22.04 ou posterior, Git e Python 3.10+. Os lançadores funcionam em Bash e em `sh`. Para exibir QR Codes, instale também o pacote opcional `python3-qrcode`.

```bash
git clone --quiet https://github.com/Malnati/private-cli.git
cd private-cli
./test.sh
./private.sh --help
./private.sh provider list
```

Para chamar o CLI de outros diretórios, crie links em um diretório do seu `PATH`.

```bash
mkdir -p "$HOME/.local/bin"
ln -s "$PWD/private.sh" "$HOME/.local/bin/private"
ln -s "$PWD/send.sh" "$HOME/.local/bin/private-send"
```

## Primeira publicação

Use o perfil `default` se sua caixa estiver em `private-topic.aneety.com`. Para outro servidor, [cadastre um perfil](docs/operacao.md#provedores). Confirme que o tópico está ativo, o ID do publicador foi autorizado e pelo menos um aparelho foi aprovado.

No Bash, carregue apenas a chave de publicação. O exemplo lê o segredo sem gravá-lo no histórico. O perfil padrão usa `PUBLISHER_TOKEN` para enviar e `ADMIN_TOKEN` para administrar.

```bash
read -rsp 'Informe a chave de publicação e pressione Enter. ' PUBLISHER_TOKEN
export PUBLISHER_TOKEN
printf 'Deploy concluído' | ./send.sh ci
unset PUBLISHER_TOKEN
```

O servidor confirma a aceitação com ID e vencimento. Para verificar a abertura em um aparelho, use [o teste com recibo](docs/operacao.md#pareamento).

## Uma integração por aplicação

Associe um programa a um tópico e a um publicador. O operador pode conferir o destino antes de salvar. A aplicação usa apenas a chave de publicação atribuída à integração.

```bash
./private.sh integration add build --topic ci --publisher bot --dry-run
./private.sh integration add build --topic ci --publisher bot
./private.sh integration check build
```

Depois de definir `PRIVATE_CLI_DEFAULT_BUILD_APP_TOKEN` no ambiente da aplicação, execute

```bash
./send.sh --integration build --exec git log -1 --format=%s
```

Consulte o [guia de integrações](docs/integracoes.md) para publicar texto, eventos de deploy e grupos de alertas do Grafana.

## Comandos

| Objetivo | Exemplo |
| --- | --- |
| Conferir a visão geral | `./private.sh overview --all` |
| Configurar o PWA | `./private.sh provider link default --qr` |
| Localizar um tópico | `./private.sh topic list --all --search ci` |
| Autorizar um publicador | `./private.sh topic create ci --publishers bot --ttl 900` |
| Registrar um aparelho | `./private.sh pwa pair --qr` |
| Publicar a saída de um programa | `./send.sh ci --exec git log -1 --format=%s` |
| Produzir JSON para outro sistema | `./private.sh --json --provider lab topic list` |

Consulte `./private.sh COMANDO --help` para ver as opções. **`topic remove` desativa o tópico e retira os publicadores.** A API preserva o registro e as entregas existentes. **`pwa remove` revoga o aparelho**, apaga suas cópias e cancela os convites e cadastros pendentes da caixa.

## Desenvolvimento

Execute `./test.sh` para receber um relatório final. Os [testes unitários](tests) usam respostas HTTPS simuladas, processos controlados e diretórios temporários. Nenhuma credencial ou conta remota é necessária. O [workflow](.github/workflows/test.yml) executa a suíte no Ubuntu 22.04 e 24.04.

Veja [como validar mudanças e interpretar falhas](docs/operacao.md#validação).

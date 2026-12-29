<h1 align="center"><img src="docs/capa.svg" alt="Private CLI — Tópicos e aparelhos no terminal" width="100%"></h1>

<p align="center">
  <a href="https://github.com/Malnati/private-cli/actions/workflows/test.yml"><img alt="Testes no Ubuntu" src="https://github.com/Malnati/private-cli/actions/workflows/test.yml/badge.svg"></a>
  <a href="https://github.com/Malnati/private-cli/releases/latest"><img alt="Última versão" src="https://img.shields.io/github/v/release/Malnati/private-cli?label=Ubuntu%20.deb"></a>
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

Baixe o [pacote da versão 0.1.0](https://github.com/Malnati/private-cli/releases/download/v0.1.0/private-cli_0.1.0_all.deb) e o [arquivo SHA256SUMS](https://github.com/Malnati/private-cli/releases/download/v0.1.0/SHA256SUMS) para a mesma pasta. O pacote foi testado no Ubuntu 22.04 e 24.04. O APT instala o Python 3.10+ e os certificados necessários.

No terminal, entre na pasta dos downloads e execute

```bash
sha256sum -c SHA256SUMS && sudo apt install ./private-cli_0.1.0_all.deb
```

Para baixar e instalar diretamente pelo terminal com `curl`, use

```bash
versao=0.1.0
base="https://github.com/Malnati/private-cli/releases/download/v$versao"
pacote="private-cli_${versao}_all.deb"
curl -fLO "$base/$pacote" &&
  curl -fLO "$base/SHA256SUMS" &&
  sha256sum -c SHA256SUMS &&
  sudo apt install "./$pacote"
```

Confira a instalação em qualquer diretório, sem credenciais.

```bash
private --help
private-send --help
private provider list
```

- **QR Codes** são opcionais. Para exibi-los, execute `sudo apt install python3-qrcode`.
- **Migração** de uma instalação por links simbólicos em `~/.local/bin` pode exigir atenção ao `PATH`. Use `type -a private private-send` para verificar se os comandos em `/usr/bin` têm prioridade.
- **Atualização** exige baixar o novo pacote em [Releases](https://github.com/Malnati/private-cli/releases/latest) e repetir a instalação com a nova versão. O arquivo local não cadastra um repositório APT.
- **Remoção** com `sudo apt remove private-cli` preserva os perfis e as integrações em `${XDG_CONFIG_HOME:-$HOME/.config}/private-cli/`.

## Primeira publicação

Use o perfil `default` se sua caixa estiver em `private-topic.aneety.com`. Para outro servidor, [cadastre um perfil](docs/operacao.md#provedores). Confirme que o tópico está ativo, o ID do publicador foi autorizado e pelo menos um aparelho foi aprovado.

No Bash, carregue apenas a chave de publicação. O exemplo lê o segredo sem gravá-lo no histórico. O perfil padrão usa `PUBLISHER_TOKEN` para enviar e `ADMIN_TOKEN` para administrar.

```bash
read -rsp 'Informe a chave de publicação e pressione Enter. ' PUBLISHER_TOKEN
export PUBLISHER_TOKEN
printf 'Deploy concluído' | private-send ci
unset PUBLISHER_TOKEN
```

O servidor confirma a aceitação com ID e vencimento. Para verificar a abertura em um aparelho, use [o teste com recibo](docs/operacao.md#pareamento).

## Uma integração por aplicação

Associe um programa a um tópico e a um publicador. O operador pode conferir o destino antes de salvar. A aplicação usa apenas a chave de publicação atribuída à integração.

```bash
private integration add build --topic ci --publisher bot --dry-run
private integration add build --topic ci --publisher bot
private integration check build
```

Depois de definir `PRIVATE_CLI_DEFAULT_BUILD_APP_TOKEN` no ambiente da aplicação, execute

```bash
private-send --integration build --exec git log -1 --format=%s
```

Consulte o [guia de integrações](docs/integracoes.md) para publicar texto, eventos de deploy e grupos de alertas do Grafana.

## Comandos

| Objetivo | Exemplo |
| --- | --- |
| Conferir a visão geral | `private overview --all` |
| Configurar o PWA | `private provider link default --qr` |
| Localizar um tópico | `private topic list --all --search ci` |
| Autorizar um publicador | `private topic create ci --publishers bot --ttl 900` |
| Registrar um aparelho | `private pwa pair --qr` |
| Publicar a saída de um programa | `private-send ci --exec git log -1 --format=%s` |
| Produzir JSON para outro sistema | `private --json --provider lab topic list` |

Consulte `private COMANDO --help` para ver as opções. **`topic remove` desativa o tópico e retira os publicadores.** A API preserva o registro e as entregas existentes. **`pwa remove` revoga o aparelho**, apaga suas cópias e cancela os convites e cadastros pendentes da caixa.

## Desenvolvimento

Para executar a partir do código-fonte, use Git e Python 3.10+. Na raiz do projeto, substitua `private` por `./private.sh` e `private-send` por `./send.sh` nos exemplos.

```bash
git clone https://github.com/Malnati/private-cli.git
cd private-cli
./test.sh
./private.sh --help
```

Execute `./test.sh` para receber um relatório final. Os [testes unitários](tests) usam respostas HTTPS simuladas, processos controlados e diretórios temporários. Nenhuma credencial ou conta remota é necessária. O [workflow](.github/workflows/test.yml) executa a suíte no Ubuntu 22.04 e 24.04.

Veja [como validar mudanças e interpretar falhas](docs/operacao.md#validação) e [como gerar e publicar o pacote Ubuntu](docs/release.md).

<h1 align="center"><img src="docs/capa.svg" alt="Private CLI — Tópicos e aparelhos no terminal" width="100%"></h1>

<p align="center">
  <a href="https://github.com/Malnati/private-cli/actions/workflows/test.yml"><img alt="Testes no macOS e Ubuntu" src="https://github.com/Malnati/private-cli/actions/workflows/test.yml/badge.svg"></a>
  <a href="https://github.com/Malnati/private-cli/releases/latest"><img alt="Última versão" src="https://img.shields.io/github/v/release/Malnati/private-cli?label=Release"></a>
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

## Do terminal ao PWA

Configure os dois Workers na Cloudflare, vincule o iPhone e envie a primeira mensagem pelo Ubuntu.

**[Abrir o guia interativo](https://malnati.github.io/private-cli/docs/setup.html)** · [Ler o guia em Markdown](docs/setup.md)

## Instalação no macOS

Com o [Homebrew](https://brew.sh/pt-br/), instale o Private CLI pelo [tap público](https://github.com/Malnati/homebrew-tap). A fórmula inclui Python 3.13 e suporte a QR Codes em Macs Apple Silicon e Intel.

```bash
brew install malnati/tap/private-cli
```

Confira a instalação sem credenciais.

```bash
private --version
private-send --help
private provider list
```

Para atualizar, execute `brew update` e depois `brew upgrade malnati/tap/private-cli`. O tap verifica novas releases a cada seis horas.

Se você instalou a fórmula da release em um tap local, execute `brew uninstall local/private-cli/private-cli` antes de instalar pelo tap público. A remoção preserva os perfis e integrações em `${XDG_CONFIG_HOME:-$HOME/.config}/private-cli/`.

Para desinstalar a versão do tap público, use `brew uninstall malnati/tap/private-cli`.

<details>
<summary>Instalar uma versão específica diretamente da release</summary>

Escolha este método apenas se precisar de uma versão específica. Crie um tap local uma única vez e baixe a fórmula da [versão 0.2.0](https://github.com/Malnati/private-cli/releases/tag/v0.2.0).

```bash
brew tap-new local/private-cli
curl -fL https://github.com/Malnati/private-cli/releases/download/v0.2.0/private-cli.rb \
  -o "$(brew --repository local/private-cli)/Formula/private-cli.rb" &&
  brew install local/private-cli/private-cli
```

Para atualizar a cópia local, baixe a nova fórmula no mesmo destino e execute `brew upgrade local/private-cli/private-cli`.

</details>

## Instalação no Ubuntu

### Instalar pelo APT

O [repositório APT assinado](https://malnati.github.io/private-cli/) distribui o Private CLI para Ubuntu 22.04 e 24.04. Cadastre a fonte uma vez, inclusive se já instalou o `.deb` manualmente e quer receber as próximas versões pelo APT.

Os comandos abaixo verificam o SHA-256 da [chave pública](packaging/private-cli.asc) antes de instalá-la. A opção `signed-by` restringe o uso dessa chave à fonte do Private CLI.

```bash
sudo apt update
sudo apt install ca-certificates curl
(
  set -e
  chave=$(mktemp)
  trap 'rm -f "$chave"' EXIT
  curl -fsSL https://malnati.github.io/private-cli/apt/private-cli.asc -o "$chave"
  echo "3cc7a7ce40bd2efb28ae231a8087faa62bdae7e7daef323c20d2913c186d1d87  $chave" | sha256sum -c -
  sudo install -d -m 0755 /etc/apt/keyrings
  sudo install -m 0644 "$chave" /etc/apt/keyrings/private-cli.asc
  echo 'deb [signed-by=/etc/apt/keyrings/private-cli.asc] https://malnati.github.io/private-cli/apt/ ./' |
    sudo tee /etc/apt/sources.list.d/private-cli.list >/dev/null
  sudo apt update
  sudo apt install private-cli
)
```

A impressão digital da chave principal é `966A 471A C9C8 E05D 60CF 5747 B555 7784 DFED 9CAD`. Se a verificação falhar, interrompa a instalação e confira a chave no repositório do projeto.

Confira a origem do pacote e execute os comandos em qualquer diretório, sem credenciais.

```bash
apt-cache policy private-cli
private --version
private --help
private-send --help
private provider list
```

Para exibir QR Codes, instale também `sudo apt install python3-qrcode`. Se usava links simbólicos em `~/.local/bin`, confira com `type -a private private-send` se os comandos em `/usr/bin` têm prioridade.

### Atualizar

Depois do cadastro, `sudo apt update` e `sudo apt upgrade` incluem as novas versões publicadas no repositório APT. Para atualizar apenas o Private CLI, execute

```bash
sudo apt update
sudo apt install --only-upgrade private-cli
private --version
```

A partir da versão 0.1.1, `private --version` e `private-send --version` mostram a versão local sem acessar a rede. A versão candidata do APT depende do [último índice assinado](docs/release.md#publicar-no-apt) e pode ser anterior à release do GitHub. Na versão 0.1.0, consulte `apt-cache policy private-cli` antes de atualizar.

### Instalar o pacote avulso

Se preferir instalar uma versão específica sem cadastrar a fonte APT, baixe o [pacote 0.2.0](https://github.com/Malnati/private-cli/releases/download/v0.2.0/private-cli_0.2.0_all.deb) e o [SHA256SUMS](https://github.com/Malnati/private-cli/releases/download/v0.2.0/SHA256SUMS) na mesma pasta. Nessa pasta, execute

```bash
sha256sum -c SHA256SUMS && sudo apt install ./private-cli_0.2.0_all.deb
```

Nesse caso, baixe as atualizações em [Releases](https://github.com/Malnati/private-cli/releases/latest).

### Remover

`sudo apt remove private-cli` remove o programa e preserva os perfis e integrações em `${XDG_CONFIG_HOME:-$HOME/.config}/private-cli/`. Para remover também a fonte e a chave do APT, execute

```bash
sudo rm -f /etc/apt/sources.list.d/private-cli.list /etc/apt/keyrings/private-cli.asc
sudo apt update
```

## Primeira publicação

Use o perfil `default` se sua caixa estiver em `private-topic.aneety.com`. Para outro servidor, [cadastre um perfil](docs/operacao.md#provedores). Confirme que o tópico está ativo, o ID do publicador foi autorizado e pelo menos um aparelho foi aprovado.

No Bash (no macOS, abra uma sessão com `bash`), carregue apenas a chave de publicação. O exemplo lê o segredo sem gravá-lo no histórico. O perfil padrão usa `PUBLISHER_TOKEN` para enviar e `ADMIN_TOKEN` para administrar.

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
| Consultar a versão instalada | `private --version` |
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
./private.sh --version
./private.sh --help
```

Execute `./test.sh` para receber um relatório final. Os [testes unitários](tests) usam respostas HTTPS simuladas, processos controlados e diretórios temporários. Nenhuma credencial ou conta remota é necessária. O [workflow](.github/workflows/test.yml) executa a suíte no Ubuntu 22.04 e 24.04 e no macOS 26 em Apple Silicon. No macOS, também testa a instalação e a remoção pelo Homebrew.

Veja [como validar mudanças e interpretar falhas](docs/operacao.md#validação) e [como publicar uma release para macOS e Ubuntu](docs/release.md).

## Comunidade

Conheça a comunidade na [mensagem de boas-vindas](https://github.com/Malnati/private-cli/discussions/14). Use o [GitHub Discussions](https://github.com/Malnati/private-cli/discussions) para [tirar dúvidas](https://github.com/Malnati/private-cli/discussions/categories/q-a) ou [debater ideias](https://github.com/Malnati/private-cli/discussions/categories/ideas).

Consulte o [guia de suporte](SUPPORT.md) e a [declaração de acessibilidade](ACCESSIBILITY.md). Se uma barreira dificultar uma tarefa, [relate o problema](https://github.com/Malnati/private-cli/issues/new?template=acessibilidade.yml).

Para propor mudanças, leia [como contribuir](CONTRIBUTING.md) e o [código de conduta](CODE_OF_CONDUCT.md).

**Suspeita de vulnerabilidade?** Siga a [política de segurança](SECURITY.md) antes de abrir uma issue.

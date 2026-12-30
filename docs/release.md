[Private CLI](../README.md) / Publicação

# Publicar para macOS e Ubuntu

O [workflow de release](../.github/workflows/release.yml) publica uma versão estável quando alguém envia uma tag no formato `vMAJOR.MINOR.PATCH`. A versão do pacote vem da tag sem o prefixo `v`.

## Validar o pacote Ubuntu

Na raiz do projeto, com Bash, Python 3.10+, dpkg e Docker, execute os testes e gere o pacote. Antes de gerar o pacote, atualize `__version__` em [private_cli/__init__.py](../private_cli/__init__.py). O teste de instalação exige que os dois comandos exibam a versão do pacote Debian.

```bash
./test.sh
./packaging/build-deb.sh 0.2.0
```

O script gera `dist/private-cli_0.2.0_all.deb` e substitui `dist/SHA256SUMS` pela soma do pacote atual. O pacote usa o Python do sistema. Ao adicionar dependências ou arquivos de dados, atualize [o script de empacotamento](../packaging/build-deb.sh).

Teste a instalação e a remoção em contêineres descartáveis. O script de teste altera os pacotes do sistema e deve rodar dentro do contêiner.

```bash
for ver in 22.04 24.04; do
  docker run --rm -i -v "$PWD/dist:/pkg:ro" "ubuntu:$ver" sh -s < packaging/test-deb.sh || break
done
```

## Validar a fórmula Homebrew

No macOS com Homebrew, use um commit já enviado ao GitHub. O [gerador](../packaging/build-formula.sh) usa o arquivo público do commit atual, calcula o SHA-256 e preenche [o modelo](../packaging/private-cli.rb.in). Mudanças locais sem commit não entram no pacote.

```bash
./test.sh
./packaging/build-formula.sh 0.2.0
```

O [workflow do macOS](../.github/workflows/macos.yml) executa [o teste de instalação](../packaging/test-brew.sh) no macOS 26 em Apple Silicon. A versão da fórmula vem de `private_cli.__version__` e precisa corresponder à tag de publicação. A validação inclui `brew test`, os dois comandos fora do checkout, um QR Code local e a remoção.

No Apple Silicon, o Homebrew gerencia o Python 3.13. A instalação em Intel fica fora da suíte automatizada. Nesses Macs, a fórmula inclui [Python Build Standalone](https://github.com/astral-sh/python-build-standalone/releases) no diretório privado do pacote e usa os certificados do macOS por padrão. Ao atualizar o Python do Intel, revise a versão e o SHA-256 do arquivo `x86_64-apple-darwin-install_only_stripped.tar.gz` no modelo e publique uma nova versão do CLI. Isso também se aplica a correções de segurança do interpretador.

## Enviar a tag

Atualize a versão e os links de instalação no README. Confirme que as mudanças estão em `main`, que os testes passaram e que o commit está correto. O exemplo abaixo usa a versão 0.2.0. Para as próximas, escolha uma nova tag.

```bash
git switch main
git pull --ff-only origin main
git log -1 --oneline
git tag -a v0.2.0 -m "Private CLI 0.2.0"
git push origin v0.2.0
```

Acompanhe a execução em [Actions](https://github.com/Malnati/private-cli/actions/workflows/release.yml). O workflow executa a suíte, gera um único pacote e testa esse mesmo arquivo no Ubuntu 22.04 e 24.04. A publicação também depende do teste do Homebrew em Apple Silicon. Só a etapa de publicação recebe permissão de escrita. Ela verifica o SHA-256 do pacote e anexa o `.deb`, `SHA256SUMS` e a fórmula testada `private-cli.rb` à [release](https://github.com/Malnati/private-cli/releases). O arquivo de somas cobre apenas o pacote Ubuntu. A fórmula contém as somas do código-fonte e da biblioteca de QR Codes.

## Atualizar o Homebrew

O [tap](https://github.com/Malnati/homebrew-tap) consulta a release estável periodicamente. Para antecipar a atualização, execute o workflow de sincronização no tap. Cada workflow usa o token do próprio repositório. Confirme a versão com `brew update` e `brew info malnati/tap/private-cli`.

## Publicar no APT

O [workflow do Pages](../.github/workflows/apt.yml) publica a fonte assinada em `https://malnati.github.io/private-cli/apt/`. A chave pública e o cadastro dos clientes permanecem iguais. A [release](https://github.com/Malnati/private-cli/releases/latest) pode ser mais recente que o índice. O APT só oferece versões que passaram pela assinatura local.

### Preparar uma atualização

Na máquina de assinatura, use Bash, Git, GitHub CLI autenticado, GnuPG, dpkg-dev e gzip. O chaveiro deve conter a subchave privada correspondente a [private-cli.asc](../packaging/private-cli.asc). Se o chaveiro for dedicado, defina `GNUPGHOME` com seu caminho absoluto. Mantenha a chave privada fora do Git e do Actions.

Depois de publicar a release estável, execute o exemplo abaixo, ajustando a versão. O [script de assinatura](../packaging/publish-apt.sh) aceita a última release estável e exige uma versão maior que a anterior. Ele preserva os hashes antigos, verifica os pacotes, gera as assinaturas e modifica somente três arquivos públicos. Revise o resultado antes de enviar.

```bash
git switch main
git pull --ff-only origin main
git switch -c apt/v0.2.0
./packaging/publish-apt.sh v0.2.0
git diff -- packaging/apt
git add -- packaging/apt/{InRelease,Release.gpg,pool.sha256}
git commit -m "Publicar o índice APT da versão 0.2.0"
git push -u origin HEAD
gh pr create --base main --fill
```

O PR reconstrói o site sem acesso à chave privada. [apt-index.sh](../packaging/apt-index.sh) baixa os pacotes de GitHub Releases e verifica versão, nome, arquitetura e os hashes registrados em [pool.sha256](../packaging/apt/pool.sha256). Preserve os arquivos das releases antigas para clientes com índices em cache. O índice oferece só a versão mais recente. Se o conteúdo reconstruído divergir dos metadados assinados, o deploy fica bloqueado.

### Validar e publicar

Para repetir os testes localmente, execute na raiz do projeto. Os testes usam o cliente APT com fontes, chave e caches temporários. Não exigem sudo nem instalam o pacote no sistema.

```bash
site=$(mktemp -d)/site
./packaging/build-apt.sh "$site"
./packaging/test-apt.sh "$site"
```

Em **Settings → Pages**, selecione **GitHub Actions** como fonte. Em **Settings → Environments → github-pages**, autorize a branch `main` para deploy. Após o merge, acompanhe [APT no GitHub Pages](https://github.com/Malnati/private-cli/actions/workflows/apt.yml). Para republicar o mesmo índice, use **Run workflow** na `main`. Somente o job de deploy recebe permissões de escrita no Pages e de emissão do token OIDC.

O job final confere o commit em `deployment.txt` e verifica a fonte pública com APT, inclusive o download e o hash do pacote. Confira também na máquina do usuário com a [fonte cadastrada](../README.md#instalar-pelo-apt).

```bash
./packaging/test-apt.sh https://malnati.github.io/private-cli
sudo apt update
apt-cache policy private-cli
sudo apt install --only-upgrade private-cli
private --version
```

Em caso de falha, confira o log da etapa, os arquivos da release e as assinaturas. Corrija a causa antes de repetir o deploy. Para restaurar o último índice válido, reverta a alteração dos três arquivos em um PR. Não desative a verificação de assinaturas.

### Custódia da chave

Mantenha o chaveiro privado fora do projeto, com acesso restrito ao responsável pela publicação. Faça um backup criptografado da chave principal, da subchave e do certificado de revogação em armazenamento seguro. Nunca envie material privado ao Git, aos logs ou ao Pages.

A subchave atual vence em **28 de dezembro de 2029**. Antes dessa data, renove a subchave ou adicione uma nova à chave principal. Exporte novamente a chave pública, atualize `packaging/private-cli.asc` e o SHA-256 no README e em `packaging/build-apt.sh` e publique o novo certificado. Oriente os usuários a repetir o cadastro antes de passar a assinar com uma nova subchave.

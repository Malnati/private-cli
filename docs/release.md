[Private CLI](../README.md) / Publicação

# Publicar o pacote para Ubuntu

O [workflow de release](../.github/workflows/release.yml) publica uma versão estável quando alguém envia uma tag no formato `vMAJOR.MINOR.PATCH`. A versão do pacote vem da tag sem o prefixo `v`.

## Validar localmente

Na raiz do projeto, com Bash, Python 3.10+, dpkg e Docker, execute os testes e gere o pacote. Use a versão que pretende publicar.

```bash
./test.sh
./packaging/build-deb.sh 0.1.0
```

O script gera `dist/private-cli_0.1.0_all.deb` e substitui `dist/SHA256SUMS` pela soma do pacote atual. O pacote usa o Python do sistema. Ao adicionar dependências ou arquivos de dados, atualize [o script de empacotamento](../packaging/build-deb.sh).

Teste a instalação e a remoção em contêineres descartáveis. O script de teste altera os pacotes do sistema e deve rodar dentro do contêiner.

```bash
for ver in 22.04 24.04; do
  docker run --rm -i -v "$PWD/dist:/pkg:ro" "ubuntu:$ver" sh -s < packaging/test-deb.sh || break
done
```

## Enviar a tag

Atualize a versão e os links de instalação no README. Confirme que as mudanças estão em `main`, que os testes passaram e que o commit está correto. O exemplo abaixo publica a primeira versão. Para as próximas, escolha uma nova tag.

```bash
git switch main
git pull --ff-only origin main
git log -1 --oneline
git tag -a v0.1.0 -m "Private CLI 0.1.0"
git push origin v0.1.0
```

Acompanhe a execução em [Actions](https://github.com/Malnati/private-cli/actions/workflows/release.yml). O workflow executa a suíte, gera um único pacote e testa esse mesmo arquivo no Ubuntu 22.04 e 24.04. Só a etapa de publicação recebe permissão de escrita. Ela verifica o SHA-256 e anexa o pacote e `SHA256SUMS` à [release](https://github.com/Malnati/private-cli/releases).

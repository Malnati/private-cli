# Como contribuir com o Private CLI

Comece pelo [código de conduta](CODE_OF_CONDUCT.md). Para discutir uma ideia antes de implementar, use [Ideias](https://github.com/Malnati/private-cli/discussions/categories/ideas). Para uma correção ou proposta definida, pesquise nas [issues](https://github.com/Malnati/private-cli/issues) e descreva a mudança desejada ou o erro com um exemplo mínimo. Se houver risco de exposição de dados ou acesso indevido, siga a [política de segurança](SECURITY.md).

## Preparar e testar

Crie uma branch a partir de `main` no seu fork ou no repositório, se tiver permissão. Execute os comandos na raiz do projeto.

Use Python 3.10 ou posterior, Bash e sh. A suíte usa diretórios temporários e simula o HTTPS. Você pode executá-la sem instalar pacotes Python.

```sh
./test.sh
./private.sh --help
```

Para cada comando alterado, cubra o sucesso e pelo menos duas exceções. Verifique o código de saída, a separação entre stdout e stderr e o formato de `--json`. Se mudar o empacotamento, consulte o [guia de release](docs/release.md). Consulte também o [guia de validação](docs/operacao.md#validação).

## Enviar a mudança

1. Mantenha o pull request focado em um problema. Para corrigir um erro, adicione um teste que o reproduza e mostre que passa com a correção.
2. Atualize os exemplos afetados. Para mudanças visíveis, siga as [verificações de acessibilidade](ACCESSIBILITY.md) e descreva o resultado em texto.
3. Revise o diff e remova dados reais, inclusive de capturas e logs. Não é preciso publicar uma versão nem usar credenciais de produção.
4. Abra o pull request para `main`, explique o impacto e informe os comandos executados, os resultados e o que ficou sem teste. Para alterações só de documentação, verifique os links e a precisão das instruções.

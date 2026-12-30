# Acessibilidade no Private CLI

## Nosso compromisso

Queremos que pessoas com deficiência possam executar comandos, interpretar erros e obter links e convites pelo teclado, inclusive com um leitor de tela. A documentação e os canais de contribuição também devem ser acessíveis.

Usamos as [WCAG 2.2, nível AA](https://www.w3.org/TR/WCAG22/) como meta para o conteúdo web. Ainda não há uma avaliação completa de conformidade.

## Encontrou uma barreira?

[Abra um relato de acessibilidade](https://github.com/Malnati/private-cli/issues/new?template=acessibilidade.yml) e conte qual tarefa tentou fazer, onde encontrou dificuldade e o que ajudaria. Se quiser, inclua a versão do aplicativo, o sistema, o navegador ou terminal e a tecnologia assistiva utilizada. Basta uma descrição em texto. Imagens são opcionais e você não precisa informar deficiência ou diagnóstico.

A issue é pública. Use dados fictícios. Se a barreira também expuser informações privadas, siga a [política de segurança](SECURITY.md).

A manutenção prioriza barreiras que impedem a tarefa e considera as alternativas disponíveis. Acompanhe o andamento na própria issue e, se puder, confirme se a correção resolveu o problema.

## Ambientes de uso e testes

O CLI funciona a partir do código-fonte com Python 3.10 ou posterior. Há instruções para [macOS](README.md#instalação-no-macos) e [Ubuntu](README.md#instalação-no-ubuntu). A suíte testa os comandos e os lançadores nos dois sistemas com serviços simulados. A leitura da saída depende também do terminal e do leitor de tela.

Os testes automatizados verificam o funcionamento do projeto. A compatibilidade com leitores de tela precisa de verificação manual em cada ambiente.

## Limitações conhecidas e alternativas

- O desenho de um QR Code pode ser difícil de interpretar por voz. Use `private provider link default` sem `--qr` para obter o link em texto.
- O convite privado exige um terminal interativo e vale por 60 segundos. Prepare o aplicativo antes de executar `private pwa pair` e digite o código no aparelho. Se o tempo acabar, gere outro. Não grave a sessão.

## Como verificar mudanças

Em um terminal estreito, execute `./private.sh --help` e confira a ordem de leitura e a quebra das linhas. Com um leitor de tela, provoque um erro de sintaxe local e verifique se é possível identificar a opção e a ação corretiva sem depender de cores ou símbolos.

Use títulos em ordem lógica, links descritivos e alternativas em texto para imagens e diagramas. Confira se a informação continua compreensível sem cor. Registre no pull request o ambiente, as etapas verificadas e as limitações do teste. Ao mudar os requisitos ou resolver uma barreira, atualize esta declaração com a manutenção do projeto.

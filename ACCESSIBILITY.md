# Acessibilidade no Private CLI

## Encontrou uma barreira?

[Abra um relato de acessibilidade](https://github.com/Malnati/private-cli/issues/new?template=acessibilidade.yml) e conte qual tarefa tentou fazer, onde encontrou dificuldade e o que ajudaria. Se quiser, inclua o ambiente e a tecnologia assistiva utilizada. Você pode enviar apenas texto, sem informar deficiência ou diagnóstico.

A issue é pública. Use dados fictícios. Se a barreira também expuser informações privadas, siga a [política de segurança](SECURITY.md).

## Como verificar mudanças

Em um terminal estreito, execute `./private.sh --help` e confira a ordem de leitura e a quebra das linhas. Com um leitor de tela, provoque um erro de sintaxe local e verifique se é possível identificar a opção e a ação corretiva sem depender de cores ou símbolos.

Preserve a saída textual ao lado das opções de QR Code e a saída estruturada de `--json` para automação. Um desenho em caracteres pode ser difícil de ouvir. Omita `--qr` para obter o texto.

Na documentação, dê nomes descritivos aos links e forneça texto alternativo para imagens informativas. Registre no pull request as etapas verificadas, o ambiente e os limites do teste manual.

## Acompanhamento

A manutenção considera o impacto na tarefa e a existência de alternativas ao priorizar os relatos. Acompanhe a issue para discutir ajustes e conferir a correção. As [WCAG 2.2, nível AA](https://www.w3.org/TR/WCAG22/) orientam o conteúdo web. Este guia não certifica conformidade.

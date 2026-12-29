[Private CLI](../README.md) / [Operação](operacao.md) / Integrações

# Integrações por aplicação

Uma integração reúne o tópico, o ID do publicador e o formato de entrada em um perfil local. O operador configura o vínculo. O processo que envia mensagens recebe apenas sua própria chave de publicação. O servidor continua responsável por autorizar cada envio.

## Preparar a rota

Considere o perfil `default`, o tópico `ci` e o publicador `bot` já provisionado no servidor. Com `ADMIN_TOKEN` disponível no ambiente do operador, examine a configuração antes de salvar.

```bash
./private.sh integration add build --topic ci --publisher bot --dry-run
./private.sh integration add build --topic ci --publisher bot
./private.sh integration list
./private.sh --json integration check build
```

O primeiro comando faz duas consultas administrativas. Confere se o tópico está ativo, se o ID tem permissão para publicar e se há um aparelho aprovado. A simulação e o comando `check` preservam o cadastro e não enviam mensagens. O relatório inclui o número de aparelhos ativos, o tempo das consultas em milissegundos e o nome da variável de ambiente.

O provedor só valida a chave de publicação quando recebe uma mensagem. Restrinja a chave ao tópico necessário nas políticas do servidor. A verificação administrativa confirma a permissão do ID informado, sem atestar que uma chave pertence a ele.

## Enviar pelo terminal

Use um nome de integração com até 32 letras minúsculas e dígitos, começando por uma letra. O CLI mostra a variável em `tokenEnv`. No perfil `default`, a integração `build` usa `PRIVATE_CLI_DEFAULT_BUILD_APP_TOKEN`. No perfil `lab`, a mesma integração usa `PRIVATE_CLI_LAB_BUILD_APP_TOKEN`. O nome deriva dos IDs locais de perfil e integração, independentemente de `--prefix`.

Disponibilize a chave pelo gerenciador de segredos no ambiente do programa. A conta que executa o CLI precisa ter acesso ao cadastro local. Proteja a integridade do arquivo e evite passar a chave administrativa para aplicações. Se faltar a variável da integração, a execução termina antes de iniciar o programa ou contatar o provedor.

```bash
printf '%s' 'Compilação concluída' | ./send.sh --integration build
./send.sh --integration build --file resumo.txt
./send.sh --json --integration build --exec git log -1 --format=%s
```

A entrada padrão é texto UTF-8. O CLI preserva o conteúdo e as quebras de linha. Os limites de [automação](operacao.md#automação) também valem para integrações. O tópico fica fixado no cadastro. Não combine `--integration` com um tópico na mesma chamada.

## Eventos de deploy

Cadastre o formato `deploy` para receber um objeto JSON. Informe quatro strings de uma linha. O campo `status` aceita `started`, `success` e `failure`.

```bash
./private.sh integration add release --topic ci --publisher bot --format deploy
```

Depois de fornecer `PRIVATE_CLI_DEFAULT_RELEASE_APP_TOKEN` à automação, publique com

```bash
./send.sh --integration release <<'JSON'
{"service":"site","environment":"produção","version":"2.4","status":"success"}
JSON
```

O aparelho recebe “Deploy concluído · site · produção · 2.4”. Apenas os quatro campos selecionados compõem a mensagem.

## Grupos de alertas do Grafana

Crie o vínculo com o ID permitido no tópico de monitoramento. O exemplo pressupõe o tópico `alertas` e o publicador `monitor`.

```bash
./private.sh integration add plantao --topic alertas --publisher monitor --format grafana
```

O CLI lê o JSON de um grupo pela entrada padrão, por arquivo ou pela saída de um programa. Para receber webhooks HTTP, use um receptor existente que valide a origem e encaminhe o corpo ao comando. O CLI não abre portas. No ambiente do receptor, configure `PRIVATE_CLI_DEFAULT_PLANTAO_APP_TOKEN`.

```bash
./send.sh --integration plantao <<'JSON'
{
  "alerts": [
    {"status":"firing","labels":{"alertname":"Fila cheia","severity":"critical"},
     "annotations":{"summary":"Verifique os consumidores."}},
    {"status":"resolved","labels":{"alertname":"Disco"}}
  ]
}
JSON
```

Cada grupo gera uma publicação com os totais de alertas ativos e resolvidos. Cada item precisa de `status` e `labels.alertname`. Os campos `labels.severity` e `annotations.summary` são opcionais. Use textos de uma linha. Campos extras são ignorados. Se um item for inválido, o CLI recusa o grupo inteiro. Revise o resumo na origem para evitar a divulgação de segredos.

## Manutenção

```bash
./private.sh integration edit build --topic homologacao --dry-run
./private.sh integration edit build --topic homologacao
./private.sh integration remove build --yes
```

A edição verifica o destino antes da gravação e mantém os campos omitidos. A remoção é local. Revogue a autorização no servidor e descarte a chave no ambiente se a aplicação for desativada. Ao trocar o domínio de um perfil, o CLI remove as integrações antigas. Limpe as variáveis antigas e configure chaves exclusivas do novo servidor antes de cadastrar os vínculos novamente.

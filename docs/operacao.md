[Private CLI](../README.md) / Guia de operação

# Operar uma caixa pelo terminal

Use `./private.sh` na raiz do projeto. O lançador `./send.sh` equivale a `./private.sh send`. Os exemplos com `read -s` usam Bash. Em automações, forneça as credenciais pelo gerenciador de segredos do serviço.

## Provedores

O perfil protegido `default` usa o servidor `https://private-topic.aneety.com` e o PWA `https://private-subscriber.aneety.com`. O CLI mantém um cadastro próprio, independente da sessão e do registro de provedores do Dashboard. Para administrar o perfil padrão em um terminal privado, execute

```bash
read -rsp 'Informe a chave administrativa e pressione Enter. ' ADMIN_TOKEN
export ADMIN_TOKEN
./private.sh overview
```

Escolha um ID local como `lab`. Substitua os domínios fictícios pelos dois endereços HTTPS verificados. Use credenciais exclusivas para cada servidor. A chave administrativa será enviada ao domínio de `--server` para conferir o acesso. Confirme a propriedade dos domínios antes de prosseguir.

```bash
read -rsp 'Informe a chave administrativa do laboratório e pressione Enter. ' LAB_ADMIN_TOKEN
export LAB_ADMIN_TOKEN
./private.sh provider add lab --name Laboratório \
  --server https://api.example.org --pwa https://app.example.org
./private.sh provider list
./private.sh provider link lab --qr
./private.sh --provider lab overview
./private.sh provider edit lab --name Homologação
```

- O cadastro verifica o cabeçalho `X-Private-Topic-Server`, a origem, o domínio WebAuthn e o armazenamento anunciados em `/reader.json`. Depois consulta tópicos e aparelhos. Se alguma etapa falhar, o cadastro anterior permanece.
- A opção `--prefix NOVO` seleciona `NOVO_ADMIN_TOKEN` e `NOVO_PUBLISHER_TOKEN`. Uma mudança de servidor exige outro prefixo e limpa os apelidos e as integrações do perfil. Para rotacionar uma chave no mesmo servidor, atualize a variável de ambiente.
- O arquivo `${XDG_CONFIG_HOME:-$HOME/.config}/private-cli/config.json` guarda endereços, apelidos, integrações e prefixos, com permissão `0600`. A gravação é atômica e detecta edições simultâneas. Mantenha o diretório sob controle do operador. A alteração de um domínio pode redirecionar credenciais.
- `./private.sh provider remove lab --yes` apaga somente o perfil local. Descarte também as variáveis com `unset LAB_ADMIN_TOKEN LAB_PUBLISHER_TOKEN`.

Os comandos abaixo usam o perfil padrão. Para outra caixa, inclua `--provider lab` antes do grupo de comandos. A visão geral conta tópicos ativos, publicadores distintos autorizados nesses tópicos, aparelhos ativos e cadastros pendentes por servidor.

## Tópicos

```bash
./private.sh topic list --all --search private
./private.sh topic edit private --publishers principal
./private.sh topic create ci --ttl 900 --once --publishers bot,deploy
./private.sh topic edit ci --ttl 3600 --no-once
./private.sh topic disable ci
./private.sh topic enable ci
```

O nome é fixo, começa com letra minúscula e aceita até 64 letras minúsculas, dígitos, hífens e sublinhados. `admin` e `vault` são reservados. Ao criar, o padrão é ativo, com releitura, validade de 86.400 segundos e nenhum publicador. Use `--no-enabled` para começar desativado. A validade aceita de 1 a 86.400 segundos. Com `--once`, a primeira abertura consome a mensagem para a caixa inteira.

A edição modifica apenas os campos informados. **`--publishers` substitui a lista completa** de IDs já provisionados no servidor. Use `--publishers ''` para retirar todos. A chave de publicação permanece com o serviço que envia as mensagens.

`./private.sh topic remove ci --yes` envia uma única atualização com `enabled=false` e `publisherIds=[]`. O [contrato de tópicos](https://github.com/Malnati/private-topic/blob/main/src/topics.js) mantém o registro. Para restaurar, use `./private.sh topic edit ci --enabled --publishers bot`. A política das entregas anteriores permanece.

## Pareamento

1. Abra o link de `./private.sh provider link default` no [Private Subscriber](https://github.com/Malnati/private-subscriber) ou leia o QR público com a câmera do PWA. Confira o servidor selecionado.
2. Em um terminal privado, rode `./private.sh pwa register --qr` ou `./private.sh pwa pair`. O convite privado dura **60 segundos** e substitui o anterior. O CLI exige saída em terminal. Evite gravar a sessão. Sem QR, digite o código no PWA.
3. Conclua a identificação no aparelho e consulte `./private.sh pwa list`. Aguarde “aguarda aprovação”. Compare os oito grupos de quatro caracteres com o destinatário por um canal confiável. A aprovação vence em cinco minutos.
4. Use o ID de 32 caracteres sem espaços em `./private.sh pwa approve ID --confirm ID`. Digite o identificador completo nas duas posições. Defina um apelido neste computador com `./private.sh pwa edit ID --name Celular`. O provedor identifica o aparelho pela chave e pelo ID.
5. Execute `./private.sh pwa test ID --wait` e abra o teste no aparelho em até 120 segundos. O único relatório aparece ao final. Para consultar separadamente, execute `./private.sh pwa test ID` e depois `./private.sh pwa receipt ID ENTREGA`. Um novo teste substitui o anterior nesse aparelho. O campo `opened` indica se houve confirmação dentro do prazo.

**Revogação** — confira o ID antes de executar `./private.sh pwa remove ID --confirm ID`. O servidor remove o aparelho e suas cópias e cancela convites e cadastros pendentes de toda a caixa. Para vincular novamente, gere outro convite e repita a aprovação.

## Automação

Para associar uma aplicação a um destino fixo com chave própria, consulte [Integrações por aplicação](integracoes.md).

Forneça somente a variável de publicação do perfil. Cada chamada aceita de 1 a 16.384 bytes UTF-8 e preserva as quebras de linha. Revise o conteúdo para evitar o envio de segredos.

```bash
printf '%s' 'Backup concluído' | ./send.sh --json ci
./send.sh --provider lab ci --file ./resumo.txt
./private.sh --json send ci --exec git log -1 --format=%s
```

Use `--exec` como última opção, seguida do programa e seus argumentos. O CLI executa o programa diretamente, sem interpretar sintaxe de shell. Remove as variáveis terminadas em `ADMIN_TOKEN` e `PUBLISHER_TOKEN` e as chaves `PRIVATE_CLI_*_APP_TOKEN` do ambiente filho, fecha stdin, descarta stderr e só envia stdout se o código de saída for zero. O limite é 30 segundos. Execute apenas aplicativos confiáveis. Eles conservam as permissões do usuário e acesso às demais variáveis de ambiente. Em um pipe comum o CLI recebe os bytes mesmo quando o produtor falha.

| Saída | Como consumir |
| --- | --- |
| Código 0 | Leia o relatório em stdout. Com `--json`, use `ok`, `message`, `action`, `provider` e `data`. Para envios, guarde `data.id` e `data.expires` em segundos Unix. |
| Código 1 | Leia o erro e a ação recomendada em stderr. Com `--json`, consulte `message` e `action`. |
| Consulta de recibo | O código 0 indica que a consulta foi aceita. Confira `data.opened` para saber se o aparelho abriu a mensagem. |

## Diagnóstico

| Sintoma | O que fazer |
| --- | --- |
| HTTP 400 ou 403 | Confira a variável do perfil com `provider list`, a validade do ID, as permissões e a confirmação no PWA. |
| HTTP 404 ou 409 | Consulte os tópicos e aparelhos. Confira duplicidade de nome, destino e presença de um aparelho ativo. |
| Falha de HTTPS ou resposta inválida | Confira domínio, DNS, certificado e estado remoto antes de repetir. O CLI recusa redirecionamentos e evita reenvios automáticos para prevenir duplicatas. |
| QR ilegível | Use uma fonte monoespaçada, amplie o terminal ou execute sem `--qr` e copie o link ou código. |
| Configuração alterada | Consulte `provider list`, confira o destino e reaplique a alteração sobre a versão atual. |

Ao encerrar a sessão administrativa, execute `unset ADMIN_TOKEN` e limpe também as variáveis de outros perfis.

## Validação

Rode `./test.sh` com Python 3.10+ para executar a suíte sem instalar dependências. Os testes interceptam a conexão HTTPS antes de qualquer requisição. A matriz de comandos verifica recusas, timeouts e respostas fora do contrato, além das validações de cada fluxo. Os testes de lançadores usam Bash e sh de outro diretório. Para medir linhas e desvios do pacote, instale `coverage` em um ambiente virtual e execute

```bash
python3 -m coverage run run_tests.py && python3 -m coverage report
```

Compare mudanças de protocolo com o [Dashboard](https://github.com/Malnati/private-dashboard/blob/main/src/worker.js) e o [Worker do Private Topic](https://github.com/Malnati/private-topic/blob/main/src/worker.js). Adicione primeiro o caso de sucesso e pelo menos duas exceções por fluxo, confirme a falha e execute a suíte após a implementação.

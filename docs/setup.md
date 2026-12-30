# Do terminal ao PWA

Envie uma mensagem do Ubuntu com o Private CLI e leia no iPhone. O GitHub guarda os dois projetos privados. A Cloudflare executa a API e o aplicativo instalado (PWA) em Workers separados.

![Private CLI enviando uma mensagem pelo terminal](https://raw.githubusercontent.com/Malnati/private-cli/main/docs/capa.svg)

[Baixar o guia HTML com comandos personalizados e QR Codes em SVG](https://github.com/Malnati/private-cli/raw/refs/heads/main/docs/setup.html)

**Antes de começar** — Use uma instalação nova, com o usuário dedicado `topic` já criado no Ubuntu, Bash interativo via SSH, Git, Node.js 22.19 ou superior com npm e [Private CLI instalado pelo APT](https://github.com/Malnati/private-cli/blob/main/README.md#instalação-no-ubuntu). Tenha uma conta GitHub conectada à Cloudflare, uma zona DNS ativa nessa conta e um iPhone com bloqueio de tela e iOS 16.4 ou superior.

## 01 · Definir os endereços

Na Cloudflare, confira se a zona do domínio está ativa e abra **Workers & Pages** na mesma conta. Use nomes livres para os dois Workers e reserve dois subdomínios na mesma zona. O domínio do PWA também identifica a chave de acesso do aparelho. Escolha o endereço definitivo antes do pareamento.

Troque `demo.example.com` pelo seu domínio em todos os passos. Use `demo` como nome de exemplo do projeto e do perfil local, `DEMO` como prefixo das credenciais e `ubuntu-topic` como ID do publicador. Mantenha os mesmos valores do início ao fim.

| Componente | Worker e repositório | Origem HTTPS |
| --- | --- | --- |
| Private Topic · API | `demo-private-topic` | `https://topic-topic.demo.example.com` |
| Private Subscriber · PWA | `demo-private-subscriber` | `https://topic-pwa.demo.example.com` |

O usuário do Ubuntu e o tópico se chamam `topic`. O perfil `demo` mantém o perfil `default` intacto.

## 02 · Preparar o Ubuntu

Entre no servidor Ubuntu por SSH como `topic`. Confira as versões e o perfil inicial `default`. Este fluxo foi validado com Node.js 22.24.0 e Private CLI 0.1.1.

```bash
git --version
node --version
npm --version
private --version
private --help
private-send --help
private provider list
```

Instale o suporte a QR Code com uma conta que tenha acesso a `sudo`. Execute os demais comandos como `topic`.

```bash
sudo apt update
sudo apt install -y python3-qrcode
```

Gere uma única vez os dois tokens independentes e o par de chaves VAPID para Web Push. O comando cria `~/.env` com acesso restrito ao usuário e recusa sobrescrever um arquivo existente.

```bash
node --input-type=commonjs <<'NODE'
const { randomBytes, generateKeyPairSync } = require('node:crypto')
const { writeFileSync } = require('node:fs')
const token = () => randomBytes(32).toString('hex')
const { privateKey } = generateKeyPairSync('ec', { namedCurve: 'prime256v1' })
const { x, y, d } = privateKey.export({ format: 'jwk' })
const publicKey = Buffer.concat([
  Buffer.of(4), Buffer.from(x, 'base64url'), Buffer.from(y, 'base64url')
]).toString('base64url')
const publishers = [{ id: 'ubuntu-topic', token: token() }]
const lines = [
  'ADMIN_TOKEN=' + token(),
  'PUBLISHERS=' + JSON.stringify(publishers),
  'VAPID_KEYS=' + JSON.stringify({ publicKey, privateKey: d })
]
writeFileSync(process.env.HOME + '/.env', lines.join('\n') + '\n',
  { flag: 'wx', mode: 0o600 })
NODE
```

Após a criação, restrinja e confira as permissões do arquivo.

```bash
chmod 600 ~/.env
stat -c '%a %U %n' ~/.env
```

**Confira** — O resultado deve ser `600 topic /home/topic/.env`. Guarde esse arquivo fora do Git. Nunca compartilhe os valores em capturas de tela ou conversas.

## 03 · Publicar a API

Abra [Deploy to Cloudflare · Private Topic](https://deploy.workers.cloudflare.com/?url=https://github.com/Malnati/private-topic). Selecione a conta que administra o domínio e, em **Git account**, a conta GitHub que receberá a cópia do projeto.

| Campo | Preenchimento |
| --- | --- |
| Project name | `demo-private-topic` |
| Create private Git repository | Ativado |
| READER_ORIGIN | `https://topic-pwa.demo.example.com` sem barra final |
| VAPID_SUBJECT | `mailto:` seguido do e-mail público de contato da sua equipe |
| ADMIN_TOKEN | Valor de `ADMIN_TOKEN` |
| PUBLISHERS | Lista JSON completa de `PUBLISHERS`, incluindo os colchetes |
| VAPID_KEYS | Objeto JSON completo de `VAPID_KEYS`, incluindo as chaves |

Em um terminal privado, abra o arquivo para copiar os três valores. Em cada linha, copie somente o conteúdo depois do primeiro `=`. Preserve as aspas duplas internas. Feche com **Ctrl+X**.

```bash
nano -v ~/.env
```

**Ajustes dos dois formulários de deploy**

| Campo | Valor |
| --- | --- |
| Build command | Vazio |
| Deploy command | `npm run deploy` |
| Preview command | Padrão do formulário |
| Enable Preview builds | Desativado |
| Protect with Cloudflare Access | Desativado |
| Advanced settings → Path | `/` |
| Advanced settings → API token | Token de build gerenciado pela Cloudflare |
| Variable name e Variable value | Vazios |

Clique em **Deploy** e aguarde o sucesso do build. No GitHub, confira `name`, `READER_ORIGIN` e o contato real de `VAPID_SUBJECT` em `demo-private-topic/wrangler.jsonc` na branch `main`. Cada commit nessa branch dispara um novo deploy.

Na Cloudflare, confira os três secrets em **Settings → Variables and Secrets** e o Durable Object `MAILBOX` em **Bindings**.

Em **Workers & Pages → demo-private-topic → Settings → Domains & Routes → Add → Custom Domain**, informe `topic-topic.demo.example.com` e clique em **Add Custom Domain**. A Cloudflare cria o registro DNS e emite o certificado para esse nome. Aguarde a ativação do HTTPS.

**Confira** — Ao abrir `https://topic-topic.demo.example.com`, a resposta esperada é HTTP 404 com `{"error":"Operação recusada."}`. A raiz da API recusa a leitura pública.

## 04 · Publicar o PWA

Abra [Deploy to Cloudflare · Private Subscriber](https://deploy.workers.cloudflare.com/?url=https://github.com/Malnati/private-subscriber). Use as mesmas contas e os ajustes de build do passo 03. Marque **Create private Git repository** para criar uma segunda cópia privada.

| Campo | Preenchimento |
| --- | --- |
| Project name | `demo-private-subscriber` |
| TOPIC_ORIGIN | `https://topic-topic.demo.example.com` sem barra final |

Em **Advanced settings → API token**, selecione o token de build criado no passo 03. Clique em **Deploy** e aguarde o sucesso do build. Os três secrets ficam exclusivamente na API. No Worker **demo-private-subscriber**, abra **Settings → Domains & Routes → Add → Custom Domain**. Adicione `topic-pwa.demo.example.com`.

**Confira** — Aguarde o HTTPS e abra `https://topic-pwa.demo.example.com`. A página de configuração pede a conexão com o Private Topic.

## 05 · Conectar o READER

No GitHub, abra **demo-private-subscriber → wrangler.jsonc → Edit**. Substitua apenas a linha `"services": [],` pelo trecho abaixo, com a vírgula final. O campo `service` recebe o nome do Worker da API.

```jsonc
"services": [
  {
    "binding": "READER",
    "service": "demo-private-topic",
    "entrypoint": "Reader"
  }
],
```

Confira se `vars.TOPIC_ORIGIN` contém `https://topic-topic.demo.example.com`. Clique em **Commit changes** na `main`. Aguarde o novo build terminar com sucesso na Cloudflare. O PWA agora consulta a API pela entrada privada `Reader`.

```bash
curl -fsSi https://topic-pwa.demo.example.com/reader.json
```

**Confira** — Prossiga apenas com HTTP 200 e estes três valores.

| Campo | Valor esperado |
| --- | --- |
| X-Private-Topic-Server | `https://topic-topic.demo.example.com` |
| origin | `https://topic-pwa.demo.example.com` |
| rpId | `topic-pwa.demo.example.com` |

## 06 · Carregar as credenciais no Bash

No Ubuntu, adicione este bloco uma vez ao `~/.bashrc` de `topic`. Ele lê o arquivo como dados, seleciona o publicador pelo ID e exporta só os dois tokens do perfil. Os processos iniciados nessa sessão herdam essas credenciais. Mantenha o arquivo fora do Git.

```bash
grep -qxF '# Private CLI · demo' ~/.bashrc || cat >> ~/.bashrc <<'BASH'

# Private CLI · demo
if read -r DEMO_ADMIN_TOKEN DEMO_PUBLISHER_TOKEN < <(
  node -e '
    try {
      const env = require("node:util").parseEnv(require("node:fs").readFileSync(0, "utf8"))
      const pub = JSON.parse(env.PUBLISHERS).find(p => p.id === "ubuntu-topic")
      const keys = [env.ADMIN_TOKEN, pub.token]
      if (keys.every(k => /^[a-f0-9]{64}$/.test(k))) console.log(...keys)
    } catch {}
  ' < "$HOME/.env"
); then
  export DEMO_ADMIN_TOKEN DEMO_PUBLISHER_TOKEN
else
  unset DEMO_ADMIN_TOKEN DEMO_PUBLISHER_TOKEN
  echo "Confira o Node.js e o arquivo ~/.env" >&2
fi
BASH
```

Carregue a configuração nesta sessão. O segundo comando mostra apenas os tamanhos dos tokens.

```bash
bash -n ~/.bashrc && source ~/.bashrc
echo "${#DEMO_ADMIN_TOKEN} ${#DEMO_PUBLISHER_TOKEN}"
```

**Confira** — O terminal deve mostrar `64 64`. O carregamento automático vale para as sessões SSH interativas do Bash que leem o `~/.bashrc`.

## 07 · Cadastrar o perfil e o tópico

Confirme que os dois endereços pertencem à sua instalação. O CLI envia a credencial administrativa para a API durante o cadastro.

```bash
private provider add demo --name Demo \
  --server https://topic-topic.demo.example.com \
  --pwa https://topic-pwa.demo.example.com
private provider list
```

Confira se a lista exibe `default` e `demo`. O novo perfil usa `DEMO_ADMIN_TOKEN` e `DEMO_PUBLISHER_TOKEN`.

Com o perfil `demo` salvo, crie o tópico `topic`. A política permite reler cada mensagem durante 24 horas e autoriza apenas o publicador `ubuntu-topic`.

```bash
private --provider demo topic create topic \
  --ttl 86400 --no-once --publishers ubuntu-topic
private --provider demo topic list
```

**Confira** — Na linha `topic`, procure `86400`, `once = não`, `enabled = sim` e `ubuntu-topic`. O tópico inicial `private` permanece sem publicador.

## 08 · Instalar no iPhone

1. No Safari, abra `https://topic-pwa.demo.example.com`. Toque em **Compartilhar → Adicionar à Tela de Início**. Dê ao app o nome **Demo Topic** e toque em **Adicionar**.
2. Abra o PWA pelo ícone da tela de início. Permita a câmera e confirme a criação da chave de acesso com Face ID, Touch ID ou o código do aparelho.
3. Entre em **Providers**. Exiba o QR Code público no Ubuntu e leia-o com a **Câmera** do próprio PWA.

```bash
private provider link demo --qr
```

**Confira** — O aviso **Servidor configurado** deve mostrar `https://topic-topic.demo.example.com`. Deixe o campo **Código do terminal** à vista. O QR público identifica o servidor e pode ser lido novamente.

## 09 · Parear e aprovar o aparelho

Leia as três ações antes de começar. Mantenha o PWA aberto e o terminal em uma sessão privada. O convite dá acesso ao pareamento. Nunca compartilhe o código ou a imagem do QR privado.

**1. Convite · 60 segundos** — Execute o comando, leia o novo QR pela câmera do PWA e toque em **Vincular Provider** dentro do prazo.

```bash
private --provider demo pwa register --qr
```

**2. Identificação** — Liste os aparelhos depois de tocar em **Vincular Provider**. Localize a linha **aguarda aprovação** e compare os oito grupos de quatro caracteres com o identificador exibido no iPhone. Pare se houver qualquer diferença.

```bash
private --provider demo pwa list
```

**3. Aprovação · 5 minutos** — Apenas após conferir os oito grupos, execute a linha abaixo. Quando solicitado, cole os 32 caracteres da coluna `id` sem espaços. Pressionar Enter aprova o aparelho. Use o ID do aparelho, que é diferente do código do convite.

```bash
read -rp "ID do aparelho conferido: " aparelho && private --provider demo pwa approve "$aparelho" --confirm "$aparelho"
```

Aguarde **Aparelho aprovado** e confirme o estado.

```bash
private --provider demo pwa list
```

**Confira** — O aparelho aparece como `ativo` e a caixa abre no PWA.

## 10 · Enviar e ler a primeira mensagem

No PWA, toque em **Topics**, permita as notificações do iPhone e confira **Avisos ativados neste aparelho** na seção **Avisos**. Bloqueie a tela para testar a notificação.

Na sessão atual do Ubuntu, envie uma mensagem para o tópico que você criou.

```bash
printf '%s\n' 'Primeira mensagem do Ubuntu!' | private --provider demo send topic
```

**Confira** — O CLI informa **Mensagem aceita pelo provedor** e um ID de entrega. No iPhone, o aviso **Nova atividade** oculta o texto da mensagem. Toque nele, autentique-se e abra a mensagem em **Topics → topic**.

## 11 · Confirmar em uma nova sessão SSH

Mantenha a primeira sessão aberta. Entre novamente por SSH como `topic` em outra janela. Deixe o Bash carregar o perfil automaticamente.

```bash
echo "${#DEMO_ADMIN_TOKEN} ${#DEMO_PUBLISHER_TOKEN}"
private --provider demo overview
```

Espere `64 64`. Em uma instalação nova, o resumo mostra dois tópicos, um publicador, um aparelho e zero pendências. Teste também o token de publicação nesta sessão.

```bash
printf '%s\n' 'Credenciais carregadas automaticamente via SSH!' | private --provider demo send topic
```

**Concluído** — Ao ler a segunda mensagem no PWA, você confirmou a autenticação automática, a publicação e a entrega na nova sessão SSH.

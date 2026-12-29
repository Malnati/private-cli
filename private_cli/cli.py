"""Command handlers. Only main writes the final report."""

import json
import os
import subprocess
import sys
import time

from . import api
from .api import Error, admin, require, valid_id
from .arguments import parser
from .profiles import Registry, describe, label


def qr_module():
    try:
        import qrcode

        return qrcode
    except ImportError:
        raise Error(
            "QR Code indisponível. Instale python3-qrcode ou execute sem --qr."
        ) from None


def qr_text(value):
    qr = qr_module().QRCode(border=4)
    qr.add_data(value)
    qr.make(fit=True)
    rows = qr.get_matrix()
    rows.append([False] * len(rows[0]))
    return "\n".join(
        "".join("█▄▀ "[2 * int(a) + int(b)] for a, b in zip(top, bottom))
        for top, bottom in zip(rows[::2], rows[1::2])
    )


def providers(args, registry):
    cmd = args.command
    if cmd == "list":
        rows = [describe(k, p) for k, p in registry.profiles.items()]
        return (
            "Perfis locais.",
            "Use --provider ID antes do comando para selecionar um servidor.",
            rows,
        )
    if cmd in ("add", "edit"):
        result = registry.update(args)
        return (
            "Conexão verificada e salva.",
            "Execute provider link ID para configurar o PWA.",
            result,
        )
    p = registry.get(args.id)
    if cmd == "link":
        return (
            "Link público de configuração.",
            "Abra o link no PWA e execute pwa pair em terminal privado.",
            {"url": p["pwa"] + "/?provider=" + p["server"] + "/"},
        )
    require(
        args.id != "default",
        "Perfil padrão protegido. Selecione outro com provider list.",
    )
    del registry.profiles[args.id]
    registry.save()
    return (
        "Perfil local removido. Dados remotos preservados.",
        "Remova do ambiente as credenciais sem uso.",
        {"id": args.id},
    )


def overview(args, registry):
    rows = []
    keys = registry.profiles if args.all else [args.provider]
    for key in keys:
        p = registry.get(key)
        active = [t for t in admin(p, "topics/list") if t["enabled"]]
        devices = admin(p, "list")
        pending = sum(d["pending"] is not None for d in devices)
        rows.append(
            dict(
                provider=key,
                topics=len(active),
                publishers=len({pub for t in active for pub in t["publisherIds"]}),
                devices=len(devices) - pending,
                pending=pending,
            )
        )
    return (
        "Visão geral.",
        "Consulte topic list e pwa list para conferir as permissões e pendências.",
        rows,
    )


def check_topic(name):
    require(
        api.valid_topic(name),
        "Tópico inválido. Use até 64 letras minúsculas, dígitos, - ou _, começando com letra. Evite admin e vault.",
    )


def topics(args, p):
    cmd = args.command
    if cmd == "list":
        found = admin(p, "topics/list")
        query = args.search.casefold()
        rows = [
            t
            for t in found
            if query
            in " ".join(
                [args.provider, p["name"], p["server"], t["name"], *t["publisherIds"]]
            ).casefold()
        ]
        return (
            "Políticas do provedor.",
            "Confira enabled e publisherIds antes de enviar.",
            rows,
        )
    check_topic(args.topic)
    body = dict(name=args.topic)
    action = "update"
    if cmd in ("create", "edit"):
        if cmd == "create":
            action = "create"
            body.update(ttlSeconds=86400, once=False, enabled=True, publisherIds=[])
        if args.ttl is not None:
            require(
                api.ttl(args.ttl),
                "Validade inválida. Informe --ttl entre 1 e 86400 segundos.",
            )
            body["ttlSeconds"] = args.ttl
        if args.publishers is not None:
            ids = (
                [v.strip() for v in args.publishers.split(",")]
                if args.publishers
                else []
            )
            require(
                api.valid_ids(ids),
                "Publicadores inválidos. Use IDs distintos separados por vírgulas ou '' para limpar.",
            )
            body["publisherIds"] = ids
        for name in ("enabled", "once"):
            if getattr(args, name) is not None:
                body[name] = getattr(args, name)
        require(
            len(body) > 1,
            "Edição vazia. Informe --ttl, --once, --enabled ou --publishers.",
        )
    elif cmd == "disable":
        action = "disable"
    elif cmd == "enable":
        body["enabled"] = True
    elif cmd == "remove":
        body.update(enabled=False, publisherIds=[])
    admin(p, "topics/" + action, body)
    message = (
        "Tópico desativado e permissões removidas. Registro preservado."
        if cmd == "remove"
        else "Política salva."
    )
    return message, "Confira a política resultante com topic list.", body


def test_delivery(p, device, wait):
    result = admin(p, "test", {"device": device})
    if not wait:
        return (
            "Teste enviado.",
            "Abra no aparelho em até 120 s e consulte pwa receipt APARELHO ENTREGA.",
            result,
        )
    deadline = min(time.time() + 120, result["expires"])
    while time.time() < deadline:
        if admin(p, "receipt", {"device": device, "id": result["id"]})["opened"]:
            return (
                "Abertura confirmada.",
                "Confira o ID da entrega antes de encerrar o teste.",
                dict(result, opened=True),
            )
        time.sleep(max(0, min(2, deadline - time.time())))
    raise Error(
        "Teste sem recibo no prazo. Confira a conexão do aparelho e repita pwa test."
    )


def devices(args, p, registry):
    cmd = args.command
    if cmd in ("pair", "register"):
        require(
            sys.stdout.isatty(),
            "Convite confidencial. Execute pwa pair em terminal privado sem redirecionar a saída.",
        )
        if args.qr:
            qr_module()
        result = admin(p, "pair")
        require(
            result["expires"] > time.time(),
            "Convite vencido. Ajuste o relógio e gere outro com pwa pair.",
        )
        return (
            "Convite privado criado.",
            "Leia no PWA em até 60 s. Execute pwa list e compare o ID antes de aprovar.",
            result,
        )
    labels = p["labels"]
    if cmd == "list":
        rows = admin(p, "list")
        for d in rows:
            d["name"] = labels.get(d["id"], "")
            d["status"] = (
                "ativo"
                if d["pending"] is None
                else ("aguarda aprovação" if d["confirmed"] else "aguarda confirmação")
            )
        return (
            "Aparelhos do provedor.",
            "Compare o ID completo com o destinatário antes de aprovar ou revogar.",
            rows,
        )
    key = args.device
    require(
        valid_id(key), "ID inválido. Copie os 32 caracteres hexadecimais de pwa list."
    )
    body = dict(device=key)
    if cmd in ("approve", "remove"):
        require(
            args.confirm == key,
            "Confirmação divergente. Compare o ID completo e repita com --confirm ID.",
        )
    if cmd in ("approve", "edit"):
        row = next((d for d in admin(p, "list") if d["id"] == key), None)
        require(
            row,
            "Aparelho ausente. Consulte pwa list ou gere outro convite com pwa pair.",
        )
        if cmd == "approve":
            require(
                row["pending"] and row["pending"] > time.time() and row["confirmed"],
                "Aprovação indisponível. Confirme o vínculo no aparelho e confira o prazo em pwa list.",
            )
            admin(p, "approve", body)
            return (
                "Aparelho aprovado.",
                "Execute pwa test ID para verificar a entrega.",
                body,
            )
        require(
            label(args.name),
            "Apelido inválido. Use até 64 caracteres e comece com uma letra ou número.",
        )
        labels[key] = args.name
        registry.save()
        return "Apelido local salvo.", "Confira a identificação com pwa list.", body
    if cmd == "remove":
        admin(p, "revoke", body)
        if key in labels:
            del labels[key]
            try:
                registry.save()
            except (OSError, Error):
                raise Error(
                    "Aparelho revogado, mas o apelido local permaneceu. Revise config.json e gere novos convites para os pendentes."
                ) from None
        return (
            "Aparelho revogado e pendências canceladas.",
            "Gere novos convites para os demais cadastros pendentes.",
            body,
        )
    if cmd == "test":
        return test_delivery(p, key, args.wait)
    require(
        valid_id(args.delivery), "Entrega inválida. Use o ID retornado por pwa test."
    )
    result = admin(p, "receipt", dict(body, id=args.delivery))
    if result["opened"]:
        return (
            "Abertura confirmada.",
            "Confira o identificador antes de encerrar o teste.",
            result,
        )
    return (
        "Sem confirmação de leitura.",
        "Abra a mensagem no PWA e consulte novamente antes do vencimento.",
        result,
    )


def message(args):
    if args.program is not None:
        require(
            args.program, "Programa ausente. Informe --exec PROGRAMA e seus argumentos."
        )
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.endswith(("ADMIN_TOKEN", "PUBLISHER_TOKEN"))
        }
        try:
            body = subprocess.run(
                args.program,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                check=True,
                timeout=30,
            ).stdout
        except (OSError, subprocess.SubprocessError):
            raise Error(
                "Programa sem sucesso em 30 s. Verifique o executável, os argumentos e a duração antes de reenviar."
            ) from None
    elif args.file is not None:
        try:
            with open(args.file, "rb") as source:
                body = source.read(api.LIMIT + 1)
        except OSError:
            raise Error(
                "Arquivo indisponível. Confira o caminho e a permissão de leitura."
            ) from None
    else:
        require(
            not sys.stdin.isatty(),
            "Entrada ausente. Encaminhe texto por pipe ou informe --file ou --exec.",
        )
        body = sys.stdin.buffer.read(api.LIMIT + 1)
    require(
        0 < len(body) <= api.LIMIT, "Tamanho inválido. Envie de 1 a 16.384 bytes UTF-8."
    )
    try:
        body.decode("utf-8")
    except UnicodeError:
        raise Error(
            "Codificação inválida. Converta o texto para UTF-8 e repita."
        ) from None
    return body


def dispatch(args):
    registry = Registry()
    group = getattr(args, "group", args.command)
    if group == "provider":
        return providers(args, registry)
    if group == "overview":
        return overview(args, registry)
    p = registry.get(args.provider)
    if group == "topic":
        return topics(args, p)
    if group == "pwa":
        return devices(args, p, registry)
    check_topic(args.topic)
    api.credential(p, True)
    result = api.publish(p, args.topic, message(args))
    return (
        "Mensagem aceita pelo provedor.",
        "Guarde o ID da entrega e confira o vencimento.",
        result,
    )


def format_rows(data):
    rows = data if isinstance(data, list) else [data]
    if not rows:
        return "0 registros"

    def show(value):
        if isinstance(value, list):
            return ", ".join(value) or "—"
        if isinstance(value, bool):
            return "sim" if value else "não"
        return str(value) if value is not None and value != "" else "—"

    fields = list(rows[0])
    matrix = [fields] + [[show(row[k]) for k in fields] for row in rows]
    widths = [max(map(len, column)) for column in zip(*matrix)]
    return "\n".join(
        "  ".join(cell.ljust(w) for cell, w in zip(row, widths)).rstrip()
        for row in matrix
    )


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    machine = "--json" in argv[: argv.index("--exec") if "--exec" in argv else None]
    try:
        args = parser().parse_args(argv)
        machine = args.json
        qr = getattr(args, "qr", False)
        require(not (qr and machine), "Formatos incompatíveis. Escolha --qr ou --json.")
        summary, action, data = dispatch(args)
        if machine:
            output = json.dumps(
                dict(
                    ok=True,
                    message=summary,
                    action=action,
                    data=data,
                    provider=args.provider,
                ),
                ensure_ascii=False,
            )
        else:
            scope = ""
            if getattr(args,"group",None) in ("topic","pwa") or args.command=="send":
                scope = f" · {args.provider}"
            output = f"OK{scope} · {summary}  {action}\n{format_rows(data)}"
            if qr:
                output += "\n" + qr_text(data.get("code") or data["url"])
        print(output)
        return 0
    except Error as exc:
        detail = str(exc)
    except KeyboardInterrupt:
        detail = "Operação interrompida. Confira o estado remoto antes de repetir."
    except OSError:
        detail = "Falha de entrada ou saída. Confira o diretório de configuração, o espaço livre e as permissões."
    except Exception:
        detail = "Falha interna. Confira o estado da operação e execute ./test.sh antes de reportar o problema."
    summary, _, action = detail.partition(". ")
    print(
        json.dumps(dict(ok=False, message=summary, action=action), ensure_ascii=False)
        if machine
        else "ERRO · " + detail,
        file=sys.stderr,
    )
    return 1

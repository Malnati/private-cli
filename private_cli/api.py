"""Private Topic over HTTPS. Never follow redirects or relay upstream error bodies."""

import http.client
import json
import os
import re

LIMIT = 16384
RESPONSE_LIMIT = 1024 * 1024
BAD_REPLY = "Resposta inválida. Confira o provedor e consulte o estado antes de repetir a operação."


class Error(Exception):
    """A safe, actionable report for the operator."""


def require(condition, message):
    if not condition:
        raise Error(message)


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def valid_id(value):
    return matches("[a-f0-9]{32}", value)


def valid_topic(value):
    return matches("[a-z][a-z0-9_-]{0,63}", value) and value not in ("admin", "vault")


def valid_ids(values):
    return (
        isinstance(values, list)
        and all(matches("[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}", v) for v in values)
        and len(values) == len(set(values))
    )


def ttl(value):
    return type(value) is int and 1 <= value <= 86400


def timestamp(value):
    return type(value) is int and 0 < value < 2**53


def policy(row):
    return (
        isinstance(row, dict)
        and set(row) == {"name", "ttlSeconds", "once", "enabled", "publisherIds"}
        and valid_topic(row["name"])
        and ttl(row["ttlSeconds"])
        and type(row["once"]) is bool
        and type(row["enabled"]) is bool
        and valid_ids(row["publisherIds"])
    )


def device(row):
    return (
        isinstance(row, dict)
        and set(row) == {"id", "confirmed", "pending"}
        and valid_id(row["id"])
        and type(row["confirmed"]) is int
        and row["confirmed"] in (0, 1)
        and (row["pending"] is None or timestamp(row["pending"]))
    )


def project(action, data):
    if action in ("topics/list", "list"):
        key, validate = (
            ("topics", policy) if action == "topics/list" else ("devices", device)
        )
        rows = data.get(key)
        require(isinstance(rows, list) and all(map(validate, rows)), BAD_REPLY)
        return rows
    if action in ("pair", "test", "publish"):
        key = "code" if action == "pair" else "id"
        value = data.get(key)
        valid = (
            matches("[a-zA-Z0-9_-]{32}", value) if key == "code" else valid_id(value)
        )
        require(valid and timestamp(data.get("expires")), BAD_REPLY)
        return {key: value, "expires": data["expires"]}
    if action == "receipt":
        require(type(data.get("opened")) is bool, BAD_REPLY)
        return {"opened": data["opened"]}
    require(data.get("ok") is True, BAD_REPLY)
    return {"ok": True}


def credential(profile, publish):
    name = profile["prefix"] + ("PUBLISHER_TOKEN" if publish else "ADMIN_TOKEN")
    token = os.environ.get(name)
    require(
        matches("[!-~]{32,256}", token),
        f"Credencial ausente ou inválida. Defina {name} com 32 a 256 caracteres ASCII sem espaços.",
    )
    return token


def request(origin, path, body=None, headers=None, status=200):
    if body is not None:
        require(
            len(body) <= LIMIT,
            "Conteúdo extenso. Reduza a requisição para até 16.384 bytes.",
        )
    connection = http.client.HTTPSConnection(
        origin.removeprefix("https://"), timeout=12
    )
    try:
        connection.request(
            "GET" if body is None else "POST", path, body=body, headers=headers or {}
        )
        response = connection.getresponse()
        if response.status != status:
            hint = {
                400: "Confira os campos e os IDs dos publicadores.",
                401: "Renove a credencial do perfil selecionado.",
                403: "Confira o token, as permissões do tópico e o estado do aparelho.",
                404: "Confira o domínio, a rota e o cadastro com o comando list.",
                409: "Confira se o tópico já existe ou se há aparelhos aprovados para o envio.",
                413: "Reduza a requisição para até 16.384 bytes.",
                429: "Aguarde o limite do provedor e confira o estado antes de repetir.",
            }.get(
                response.status,
                "Confira o endereço HTTPS e o estado da operação antes de repetir.",
            )
            raise Error(f"HTTP {response.status} inesperado. {hint}")
        raw = response.read(RESPONSE_LIMIT + 1)
        require(len(raw) <= RESPONSE_LIMIT, BAD_REPLY)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError):
            raise Error(BAD_REPLY) from None
        require(isinstance(data, dict), BAD_REPLY)
        return data, response.getheader("X-Private-Topic-Server")
    except (OSError, http.client.HTTPException):
        raise Error(
            "Sem confirmação HTTPS. Verifique rede, DNS, certificado e estado remoto antes de repetir."
        ) from None
    finally:
        connection.close()


def admin(profile, action, body=None):
    headers = {
        "Authorization": "Bearer " + credential(profile, False),
        "Content-Type": "application/json",
    }
    data, _ = request(
        profile["server"],
        "/admin/" + action,
        json.dumps(body or {}).encode(),
        headers,
        201 if action in ("test", "topics/create") else 200,
    )
    return project(action, data)


def publish(profile, topic, body):
    headers = {
        "Authorization": "Bearer " + credential(profile, True),
        "Content-Type": "text/plain",
    }
    data, _ = request(profile["server"], "/" + topic, body, headers, 201)
    return project("publish", data)


def verify(profile):
    pwa = profile["pwa"]
    reader, server = request(pwa, "/reader.json")
    require(
        server == profile["server"]
        and reader.get("origin") == pwa
        and reader.get("rpId") == pwa.removeprefix("https://")
        and isinstance(reader.get("storage"), str)
        and reader["storage"],
        "PWA incompatível. Confira /reader.json e o cabeçalho X-Private-Topic-Server antes de cadastrar.",
    )
    admin(profile, "topics/list")
    admin(profile, "list")

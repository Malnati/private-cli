"""Local provider registry and device labels. Credentials live in the environment."""

import fcntl
import json
import os
import tempfile
from pathlib import Path

from . import api, integrations
from .api import Error, matches, require, valid_id

DEFAULT = dict(
    name="Private Topic",
    server="https://private-topic.aneety.com",
    pwa="https://private-subscriber.aneety.com",
    prefix="",
    labels={},
    integrations={},
)
INVALID = "Configuração inválida. Restaure o arquivo private-cli/config.json a partir de uma cópia confiável."
HOST = r"https://(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}"


def origin(value):
    return (
        matches(HOST, value)
        and len(value) <= 261
        and value.split(".")[-1]
        not in {"localhost", "internal", "local", "lan", "home", "arpa"}
    )


def label(value):
    return (
        isinstance(value, str)
        and 1 <= len(value) <= 64
        and value[0].isalnum()
        and all(c.isalnum() or c in " ._()-" for c in value)
    )


def validate(key, p):
    require(
        matches("[a-z][a-z0-9_]{0,31}", key),
        "Perfil inválido. Use até 32 letras minúsculas, dígitos ou _ e comece com letra.",
    )
    require(isinstance(p, dict) and set(p) == set(DEFAULT), INVALID)
    require(
        label(p["name"]),
        "Nome inválido. Use até 64 caracteres e comece com uma letra ou número.",
    )
    require(
        origin(p["server"]) and origin(p["pwa"]) and p["server"] != p["pwa"],
        "Origens inválidas. Use dois domínios HTTPS distintos sem porta, caminho ou parâmetros.",
    )
    if key == "default":
        require(
            all(
                p[k] == v
                for k, v in DEFAULT.items()
                if k not in ("labels", "integrations")
            ),
            INVALID,
        )
    else:
        require(
            matches("[A-Z][A-Z0-9_]{0,31}_", p["prefix"]),
            "Prefixo inválido. Use letras maiúsculas, dígitos e _ e comece com letra.",
        )
    require(
        isinstance(p["labels"], dict)
        and all(valid_id(k) and label(v) for k, v in p["labels"].items()),
        INVALID,
    )
    require(isinstance(p["integrations"], dict), INVALID)
    for name, binding in p["integrations"].items():
        integrations.validate(name, binding)


class Registry:
    def __init__(self):
        root = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        self.path = root / "private-cli/config.json"
        self.snapshot = self.read()
        if self.snapshot is None:
            self.profiles = {"default": dict(DEFAULT, labels={}, integrations={})}
        else:
            try:
                self.profiles = json.loads(self.snapshot)
            except (ValueError, RecursionError):
                raise Error(INVALID) from None
            require(
                isinstance(self.profiles, dict) and "default" in self.profiles, INVALID
            )
            for key, p in self.profiles.items():
                require(isinstance(p, dict), INVALID)
                p.setdefault("integrations", {})  # Older profiles have no bindings.
                validate(key, p)
                self.unique(key, p)

    def read(self):
        try:
            return self.path.read_bytes()
        except FileNotFoundError:
            return None

    def get(self, key):
        require(
            key in self.profiles,
            "Perfil desconhecido. Consulte provider list e selecione um ID válido.",
        )
        return self.profiles[key]

    def unique(self, key, p):
        for other, record in self.profiles.items():
            if key != other:
                require(
                    isinstance(record, dict)
                    and p["server"] != record.get("server")
                    and p["prefix"] != record.get("prefix"),
                    "Servidor ou prefixo duplicado. Consulte provider list e use valores exclusivos.",
                )

    def save(self):
        directory = self.path.parent
        directory.mkdir(parents=True, mode=0o700, exist_ok=True)
        with (directory / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            require(
                self.read() == self.snapshot,
                "Cadastro alterado por outro processo. Confira provider list antes de repetir.",
            )
            with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
                try:
                    tmp.write(
                        json.dumps(self.profiles, ensure_ascii=False, indent=2).encode()
                    )
                    tmp.flush()
                    os.fsync(tmp.fileno())
                    os.replace(tmp.name, self.path)
                finally:
                    Path(tmp.name).unlink(missing_ok=True)

    def update(self, args):
        key = args.id
        require(
            key != "default",
            "Perfil padrão protegido. Cadastre outro com provider add.",
        )
        if args.command == "add":
            require(
                key not in self.profiles,
                "Perfil existente. Use provider edit ou escolha outro ID.",
            )
            p = dict(name=key, prefix=key.upper() + "_", labels={}, integrations={})
        else:
            p = self.get(key).copy()
            require(
                any(
                    v is not None
                    for v in (args.name, args.server, args.pwa, args.prefix)
                ),
                "Edição vazia. Informe --name, --server, --pwa ou --prefix.",
            )
        if args.name is not None:
            p["name"] = args.name.strip()
        if args.prefix is not None:
            p["prefix"] = args.prefix + "_"
        for field in ("server", "pwa"):
            value = getattr(args, field)
            if value is not None:
                p[field] = value.lower().removesuffix("/")
        validate(key, p)
        self.unique(key, p)
        previous = self.profiles.get(key)
        if previous and previous["server"] != p["server"]:
            require(
                previous["prefix"] != p["prefix"],
                "Mudança de servidor. Defina outro --prefix e credenciais exclusivas do destino.",
            )
            p["labels"] = {}
            p["integrations"] = {}
        api.verify(p)
        self.profiles[key] = p
        self.save()
        return describe(key, p)


def describe(key, p):
    return dict(
        id=key,
        name=p["name"],
        server=p["server"],
        pwa=p["pwa"],
        admin=p["prefix"] + "ADMIN_TOKEN",
        publisher=p["prefix"] + "PUBLISHER_TOKEN",
    )

"""Local bindings for terminal applications. Only the operator checks remote policy."""

import time

from .api import admin, matches, require, valid_ids, valid_topic
from .events import FORMATS

FIELDS = ("topic", "publisher", "format")


def validate(name, binding):
    require(
        matches("[a-z][a-z0-9]{0,31}", name),
        "Nome de integração inválido. Comece com letra e use até 32 letras minúsculas ou dígitos.",
    )
    require(
        isinstance(binding, dict)
        and set(binding) == set(FIELDS)
        and binding["format"] in FORMATS
        and valid_topic(binding["topic"])
        and valid_ids([binding["publisher"]]),
        "Integração inválida. Confira o tópico, o ID de um publicador e o formato text, deploy ou grafana.",
    )


def lookup(profile, name):
    bindings = profile["integrations"]
    require(
        name in bindings,
        "Integração ausente. Consulte integration list no perfil de destino.",
    )
    return bindings[name]


def token_env(provider, name):
    return f"PRIVATE_CLI_{provider.upper()}_{name.upper()}_APP_TOKEN"


def describe(provider, name, binding):
    return {"id": name, **binding, "tokenEnv": token_env(provider, name)}


def readiness(profile, binding):
    start = time.monotonic()
    topics = admin(profile, "topics/list")
    policy = next((t for t in topics if t["name"] == binding["topic"]), None)
    require(
        policy, "Tópico ausente. Consulte topic list e cadastre ou corrija o destino."
    )
    require(
        policy["enabled"],
        "Tópico inativo. Verifique a política antes de usar topic enable.",
    )
    require(
        binding["publisher"] in policy["publisherIds"],
        "Publicador sem permissão. Confira a lista completa de IDs antes de usar topic edit --publishers.",
    )
    active = sum(d["pending"] is None for d in admin(profile, "list"))
    require(
        active,
        "Nenhum aparelho ativo. Consulte pwa list e conclua o pareamento antes de enviar.",
    )
    return {
        "activeDevices": active,
        "latencyMs": round((time.monotonic() - start) * 1000),
    }


def manage(args, profile, registry):
    bindings = profile["integrations"]
    cmd = args.command
    if cmd == "list":
        rows = [describe(args.provider, k, v) for k, v in bindings.items()]
        return (
            "Integrações do perfil.",
            "Confira o destino e a variável de publicação antes de enviar.",
            rows,
        )
    name = args.id
    if cmd == "add":
        require(
            name not in bindings,
            "Integração existente. Escolha outro nome ou use integration edit.",
        )
        binding = {"format": "text"}
    else:
        binding = lookup(profile, name).copy()
    if cmd == "remove":
        del bindings[name]
        registry.save()
        return (
            "Integração local removida.",
            "Retire a chave do ambiente e revise as permissões no provedor.",
            {"id": name},
        )
    if cmd in ("add", "edit"):
        changes = {
            key: getattr(args, key) for key in FIELDS if getattr(args, key) is not None
        }
        require(changes, "Edição vazia. Informe --topic, --publisher ou --format.")
        binding.update(changes)
        validate(name, binding)
    result = describe(args.provider, name, binding)
    result.update(readiness(profile, binding))
    if cmd == "check" or args.dry_run:
        return (
            "Destino verificado sem gravação ou envio.",
            "Confira a variável de publicação e valide a chave no primeiro envio.",
            result,
        )
    bindings[name] = binding
    registry.save()
    return (
        "Integração salva.",
        "Forneça a chave indicada em tokenEnv e execute send --integration ID.",
        result,
    )

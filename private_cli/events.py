"""Convert only the selected fields of a local event to a Private Topic message."""

import json

from .api import Error, require

FORMATS = ("text", "deploy", "grafana")
DEPLOY = {"started": "iniciado", "success": "concluído", "failure": "falhou"}
INVALID_DEPLOY = "Evento de deploy inválido. Informe service, environment, version e status started, success ou failure."
INVALID_ALERT = "Alerta inválido. Confira alerts, status firing ou resolved e labels.alertname de cada alerta."


def field(data, key, hint):
    value = data.get(key)
    require(isinstance(value, str) and value.strip() and value.isprintable(), hint)
    return value.strip()


def deploy(data):
    status = field(data, "status", INVALID_DEPLOY)
    require(status in DEPLOY, INVALID_DEPLOY)
    fields = [
        field(data, key, INVALID_DEPLOY)
        for key in ("service", "environment", "version")
    ]
    return " · ".join([f"Deploy {DEPLOY[status]}", *fields])


def grafana(data):
    alerts = data.get("alerts")
    require(isinstance(alerts, list) and alerts, INVALID_ALERT)
    active = 0
    lines = []
    for alert in alerts:
        require(isinstance(alert, dict), INVALID_ALERT)
        labels = alert.get("labels")
        annotations = alert.get("annotations", {})
        require(
            isinstance(labels, dict) and isinstance(annotations, dict), INVALID_ALERT
        )
        status = alert.get("status")
        require(status in ("firing", "resolved"), INVALID_ALERT)
        active += status == "firing"
        line = "ATIVO" if status == "firing" else "RESOLVIDO"
        if "severity" in labels:
            line += " [" + field(labels, "severity", INVALID_ALERT) + "]"
        line += " " + field(labels, "alertname", INVALID_ALERT)
        if "summary" in annotations:
            line += " — " + field(annotations, "summary", INVALID_ALERT)
        lines.append(line)
    return "\n".join(
        [f"Grafana · ativos {active} · resolvidos {len(alerts) - active}", *lines]
    )


def render(kind, body):
    if kind == "text":
        return body
    hint = "JSON inválido. Envie um objeto UTF-8 no formato da integração."
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, RecursionError):
        raise Error(hint) from None
    require(isinstance(data, dict), hint)
    return (deploy(data) if kind == "deploy" else grafana(data)).encode()

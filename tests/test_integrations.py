"""Operator workflows and isolated senders. All provider calls are simulated."""

import json
import os
from unittest.mock import patch

from tests.test_commands import (
    DELIVERY,
    DEVICES,
    PENDING,
    READER,
    TOPIC,
    TOPICS,
    Terminal,
)

CREATE = "integration add build --topic ci --publisher bot"
SEND = "send --integration build"
VARIABLE = "PRIVATE_CLI_DEFAULT_BUILD_APP_TOKEN"
SECRET = "z" * 42
DEPLOY = {
    "service": "site",
    "version": "2.4",
    "environment": "produção",
    "status": "success",
}
ALERT = {
    "status": "firing",
    "labels": {"alertname": "Fila cheia", "severity": "critical"},
    "annotations": {"summary": "Verifique os consumidores.", "private": "SENSITIVE"},
}


def encoded(value):
    return json.dumps(value).encode()


class Integrations(Terminal):
    def setUp(self):
        super().setUp()
        self.start(patch.dict(os.environ, {VARIABLE: SECRET}))

    def test_setup_check_update_and_remove(self):
        self.assertEqual(self.run_cli("integration list"), [])
        for mode in (" --dry-run", ""):
            result = self.run_cli(CREATE + mode, TOPICS, DEVICES)
            self.assertEqual(self.config.exists(), not mode)
            self.check_post("/admin/topics/list", {}, index=0)
            self.check_post("/admin/list", {})
            self.assertEqual(self.connection.request.call_count, 2)
            self.assertEqual(result["activeDevices"], 1)
            self.assertEqual(result["tokenEnv"], VARIABLE)
        self.assertNotIn(SECRET, self.config.read_text())
        original = self.config.read_bytes()
        result = self.run_cli("integration check build", TOPICS, DEVICES)
        self.assertEqual(result["topic"], "ci")
        self.assertEqual(result["publisher"], "bot")
        self.assertGreaterEqual(result["latencyMs"], 0)
        self.assertEqual(self.config.read_bytes(), original)
        next_topic = {"topics": [dict(TOPIC, name="live")]}
        for mode in (" --dry-run", ""):
            self.run_cli(
                "integration edit build --topic live --format deploy" + mode,
                next_topic,
                DEVICES,
            )
            (row,) = self.run_cli("integration list")
            self.assertEqual(row["topic"], "ci" if mode else "live")
            self.assertEqual(row["format"], "text" if mode else "deploy")
        self.run_cli("integration remove build --yes")
        self.http.assert_not_called()
        self.assertEqual(self.run_cli("integration list"), [])
        self.fail_cli(SEND)
        self.http.assert_not_called()

    def test_invalid_local_operations(self):
        for command in [
            "integration remove build --yes",
            "integration check build",
            "integration edit build --topic ci",
            CREATE.replace("build", "bad/id"),
            CREATE.replace(" ci", " vault"),
            CREATE.replace("bot", "bad,id"),
            CREATE + " --format invalid",
            CREATE.replace("build", "BUILD"),
        ]:
            with self.subTest(command=command):
                self.fail_cli(command)
                self.http.assert_not_called()
        self.run_cli(CREATE, TOPICS, DEVICES)
        before = self.config.read_bytes()
        for command in [
            CREATE,
            "integration edit build",
            "integration remove build",
            "integration edit build --publisher 'bad id'",
            SEND + " another",
        ]:
            self.fail_cli(command)
            self.http.assert_not_called()
        with patch("os.replace", side_effect=OSError()):
            self.fail_cli("integration remove build --yes")
        self.assertEqual(before, self.config.read_bytes())
        for bad in [
            [],
            {"build": {"format": "text"}},
            {"zzz": {"topic": "../admin", "publisher": "bot", "format": "deploy"}},
        ]:
            data = json.loads(before)
            data["default"]["integrations"] = bad
            self.config.write_bytes(encoded(data))
            for command in ["integration list", SEND]:
                self.fail_cli(command)
                self.http.assert_not_called()

    def test_readiness_errors_do_not_publish_or_save(self):
        for command in [
            CREATE,
            CREATE + " --dry-run",
            "integration check build",
            "integration edit build --format grafana",
            "integration edit build --format deploy --dry-run",
        ]:
            if command.startswith("integration check"):
                self.run_cli(CREATE, TOPICS, DEVICES)
            before = self.config.read_bytes() if self.config.exists() else None
            for replies in [
                ((403, {}),),
                (TimeoutError(),),
                ({"topics": []},),
                ({"topics": [dict(TOPIC, enabled=False)]},),
                ({"topics": [dict(TOPIC, publisherIds=[])]},),
                (TOPICS, PENDING),
                (TOPICS, {"devices": []}),
                (TOPICS, TimeoutError()),
            ]:
                with self.subTest(command=command, replies=replies):
                    self.fail_cli(command, *replies)
                    self.assertEqual(
                        self.config.read_bytes() if self.config.exists() else None,
                        before,
                    )
                    for call in self.connection.request.call_args_list:
                        self.assertIn(
                            call.args[1], ["/admin/topics/list", "/admin/list"]
                        )

    def test_profile_isolation_and_legacy_config(self):
        self.register()
        data = json.loads(self.config.read_bytes())
        for p in data.values():
            p.pop("integrations", None)
        self.config.write_bytes(encoded(data))
        self.run_cli("--provider lab " + CREATE, TOPICS, DEVICES)
        self.fail_cli(SEND)
        self.fail_cli("--provider lab " + SEND)
        self.http.assert_not_called()
        with patch.dict(os.environ, PRIVATE_CLI_LAB_BUILD_APP_TOKEN=SECRET):
            self.run_cli("--provider lab " + SEND, (201, DELIVERY))
            self.assertEqual(self.http.call_args.args[0], "api.example.org")
            self.check_post("/ci", b"Build OK", SECRET)
        with (
            patch.dict(os.environ, NEW_ADMIN_TOKEN="n" * 40),
            patch(
                "private_cli.api.request",
                side_effect=[
                    (READER, "https://new.example.org"),
                    (TOPICS, None),
                    (DEVICES, None),
                ],
            ),
        ):
            self.run_cli(
                "provider edit lab --server https://new.example.org --prefix NEW"
            )
        self.assertEqual(self.run_cli("--provider lab integration list"), [])

    def test_application_never_falls_back_to_other_credentials(self):
        self.run_cli(CREATE, TOPICS, DEVICES)
        for value in ["", "short"]:
            with (
                patch.dict(os.environ, {VARIABLE: value}),
                patch("private_cli.cli.capture") as capture,
            ):
                self.fail_cli(SEND + " --exec command")
                capture.assert_not_called()
                self.http.assert_not_called()
        with patch.dict(
            os.environ,
            {VARIABLE: SECRET, "XDG_CONFIG_HOME": str(self.home)},
            clear=True,
        ):
            self.assertEqual(self.run_cli(SEND, (201, DELIVERY)), DELIVERY)
            self.check_post("/ci", b"Build OK", SECRET)
            self.assertEqual(self.connection.request.call_count, 1)
            for failure in [(403, {}), TimeoutError(), (201, {"id": "bad"})]:
                self.fail_cli(SEND, failure)
                self.assertEqual(self.connection.request.call_count, 1)
            with patch("private_cli.cli.capture", return_value=b"output") as capture:
                self.run_cli(SEND + " --exec build --json", (201, DELIVERY))
                capture.assert_called_once_with(["build", "--json"])
                self.check_post("/ci", b"output", SECRET)

    def test_deploy_events(self):
        self.run_cli(CREATE + " --format deploy", TOPICS, DEVICES)
        for status, word in [
            ("success", "concluído"),
            ("failure", "falhou"),
            ("started", "iniciado"),
        ]:
            self.run_cli(
                SEND,
                (201, DELIVERY),
                stdin=encoded(
                    dict(DEPLOY, status=status, topic="other", token="SENSITIVE")
                ),
            )
            self.check_post(
                "/ci", f"Deploy {word} · site · produção · 2.4".encode(), SECRET
            )
        for invalid in [
            b"{",
            b"[]",
            encoded({}),
            encoded(dict(DEPLOY, status="test")),
            encoded(dict(DEPLOY, service="A\nB")),
            encoded(dict(DEPLOY, version=None)),
        ]:
            self.fail_cli(SEND, stdin=invalid)
            self.http.assert_not_called()

    def test_grafana_groups(self):
        self.run_cli(CREATE + " --format grafana", TOPICS, DEVICES)
        resolved = {"status": "resolved", "labels": {"alertname": "Disco"}}
        event = {
            "status": "firing",
            "alerts": [ALERT, resolved],
            "receiver": "other",
            "token": "SENSITIVE",
        }
        self.run_cli(SEND, (201, DELIVERY), stdin=encoded(event))
        self.check_post(
            "/ci",
            (
                "Grafana · ativos 1 · resolvidos 1\n"
                "ATIVO [critical] Fila cheia — Verifique os consumidores.\nRESOLVIDO Disco"
            ).encode(),
            SECRET,
        )
        self.assertEqual(self.connection.request.call_count, 1)
        self.run_cli(SEND, (201, DELIVERY), stdin=encoded({"alerts": [resolved]}))
        self.check_post(
            "/ci", "Grafana · ativos 0 · resolvidos 1\nRESOLVIDO Disco".encode(), SECRET
        )
        for alerts in [
            None,
            [],
            [1],
            [{}],
            [dict(ALERT, status="unknown")],
            [ALERT, dict(ALERT, labels={})],
            [dict(ALERT, annotations=[])],
            [dict(ALERT, labels={"alertname": "\ud800"})],
        ]:
            with self.subTest(alerts=alerts):
                self.fail_cli(SEND, stdin=encoded({"alerts": alerts}))
                self.http.assert_not_called()

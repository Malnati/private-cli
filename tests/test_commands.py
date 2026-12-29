"""Exercise the real parser, configuration and HTTP protocol with a fake network."""

import io
import json
import os
import shlex
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from private_cli.cli import main

DEVICE = "a1b2" * 8
MID = "cdef" * 8
INVITE = "A-b_" * 8
ADMIN, PUBLISHER = "a" * 40, "b" * 40
OK = {"ok": True}
DELIVERY = {"id": MID, "expires": 2000000000}
TOPIC = dict(
    name="ci", enabled=True, once=False, ttlSeconds=86400, publisherIds=["bot"]
)
TOPICS = {"topics": [TOPIC]}
ACTIVE = dict(id=DEVICE, confirmed=1, pending=None)
DEVICES = {"devices": [ACTIVE]}
PENDING = {"devices": [dict(ACTIVE, pending=2000000000)]}
SERVER = "https://api.example.org"
PWA = "https://app.example.org"
READER = dict(origin=PWA, rpId="app.example.org", storage="db")
ADD = f"provider add lab --server {SERVER} --pwa {PWA} --name Laboratório"


class Terminal(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.config = self.home / "private-cli/config.json"
        self.start(
            patch.dict(
                os.environ,
                dict(
                    XDG_CONFIG_HOME=temp.name,
                    ADMIN_TOKEN=ADMIN,
                    PUBLISHER_TOKEN=PUBLISHER,
                    LAB_ADMIN_TOKEN="c" * 40,
                    LAB_PUBLISHER_TOKEN="d" * 40,
                ),
                clear=True,
            )
        )
        self.http = self.start(patch("http.client.HTTPSConnection"))
        self.connection = self.http.return_value
        self.reply = self.connection.getresponse

    def start(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def run_cli(
        self,
        command,
        *replies,
        stdin=b"Build OK",
        tty=True,
        success=True,
        human=False,
        internal_error=False,
    ):
        self.http.reset_mock()
        responses = []
        for result in replies:
            if isinstance(result, BaseException):
                responses.append(result)
                continue
            status, data = result if isinstance(result, tuple) else (200, result)
            response = Mock(status=status)
            response.read.return_value = (
                data if isinstance(data, bytes) else json.dumps(data).encode()
            )
            response.getheader.return_value = SERVER
            responses.append(response)
        self.reply.side_effect = responses
        out, err = io.StringIO(), io.StringIO()
        out.isatty = lambda: tty
        with (
            patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin))),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            status = main(([] if human else ["--json"]) + shlex.split(command))
        report = out.getvalue() if success else err.getvalue()
        self.assertEqual(
            status == 0, success, (command, out.getvalue(), err.getvalue())
        )
        self.assertFalse(err.getvalue() if success else out.getvalue())
        for forbidden in ("Traceback", ADMIN, PUBLISHER, "SENSITIVE"):
            self.assertNotIn(forbidden, report)
        if not internal_error:
            self.assertNotIn("Falha interna", report)
        if human:
            return report
        parsed = json.loads(report)
        self.assertIs(parsed["ok"], success)
        self.assertTrue(parsed["message"])
        self.assertGreater(len(parsed["action"]), 10)
        return parsed["data"] if success else parsed["message"]

    def fail_cli(self, command, *replies, **kwargs):
        return self.run_cli(command, *replies, success=False, **kwargs)

    def request(self, index=-1):
        args, kwargs = self.connection.request.call_args_list[index]
        return args[0], args[1], kwargs["body"], kwargs["headers"]

    def check_post(self, path, body, token=ADMIN, index=-1):
        method, route, sent, headers = self.request(index)
        self.assertEqual((method, route), ("POST", path))
        self.assertEqual(headers["Authorization"], "Bearer " + token)
        if isinstance(body, bytes):
            self.assertEqual(headers["Content-Type"], "text/plain")
            self.assertEqual(sent, body)
        else:
            self.assertEqual(headers["Content-Type"], "application/json")
            self.assertEqual(json.loads(sent), body)

    def register(self):
        return self.run_cli(ADD, READER, TOPICS, DEVICES)


class Commands(Terminal):
    def test_topics(self):
        for command, path, body in [
            ("create ci --publishers bot", "create", TOPIC),
            (
                "edit ci --ttl 1 --once --no-enabled --publishers bot,ci",
                "update",
                dict(
                    TOPIC,
                    ttlSeconds=1,
                    once=True,
                    enabled=False,
                    publisherIds=["bot", "ci"],
                ),
            ),
            ("edit ci --no-once", "update", dict(name="ci", once=False)),
            ("edit ci --publishers ''", "update", dict(name="ci", publisherIds=[])),
            ("disable ci", "disable", dict(name="ci")),
            ("enable ci", "update", dict(name="ci", enabled=True)),
            (
                "remove ci --yes",
                "update",
                dict(name="ci", enabled=False, publisherIds=[]),
            ),
        ]:
            with self.subTest(command=command):
                self.run_cli("topic " + command, (201 if path == "create" else 200, OK))
                self.check_post("/admin/topics/" + path, body)
        self.assertEqual(self.run_cli("topic list --search CI", TOPICS), [TOPIC])
        self.check_post("/admin/topics/list", {})
        self.assertEqual(self.run_cli("topic list --search outra", TOPICS), [])

    def test_invalid_inputs_do_not_connect(self):
        for command in [
            "topic create admin",
            "topic create vault",
            "topic create 0foo",
            "topic create ../list",
            "topic create ci --ttl 0",
            "topic edit ci --ttl 86401",
            "topic edit ci --ttl abc",
            "topic edit ci --publishers a,a",
            "topic edit ci --publishers a,",
            "topic edit ci",
            "topic remove ci",
            "topic disable VAULT",
            "topic enable !",
            "send ../admin",
            "pwa edit xx --name A",
            f"pwa approve {DEVICE} --confirm {MID}",
            f"pwa remove {DEVICE}",
            f"pwa receipt {DEVICE} invalid",
            "pwa test abc",
            "--provider missing topic list",
            "provider delete",
            "provider remove default --yes",
            "provider edit default --name Test",
            "provider edit missing --name Test",
            "provider remove missing --yes",
            "provider link missing",
            "provider add lab",
        ]:
            with self.subTest(command=command):
                self.fail_cli(command)
                self.http.assert_not_called()

    def test_overview(self):
        entries = [
            TOPIC,
            dict(TOPIC, name="foo"),
            dict(TOPIC, name="bar", enabled=False, publisherIds=["other"]),
        ]
        devices = [ACTIVE, dict(ACTIVE, id=MID, pending=2000000000)]
        data = self.run_cli("overview", {"topics": entries}, {"devices": devices})
        self.assertEqual(
            data,
            [dict(provider="default", topics=2, publishers=1, devices=1, pending=1)],
        )

    def test_pair_and_approve(self):
        for command in ["pwa register", "pwa pair"]:
            result = self.run_cli(command, dict(code=INVITE, expires=2000000000))
            self.assertEqual(result["code"], INVITE)
            self.check_post("/admin/pair", {})
            self.fail_cli(command, tty=False)
            self.http.assert_not_called()
        self.run_cli(f"pwa approve {DEVICE} --confirm {DEVICE}", PENDING, OK)
        self.check_post("/admin/list", {}, index=0)
        self.check_post("/admin/approve", dict(device=DEVICE))
        for devices in [
            DEVICES,
            {"devices": []},
            {"devices": [dict(ACTIVE, pending=1)]},
            {"devices": [dict(ACTIVE, pending=2000000000, confirmed=0)]},
        ]:
            self.fail_cli(f"pwa approve {DEVICE} --confirm {DEVICE}", devices)
            self.assertEqual(self.connection.request.call_count, 1)

    def test_alias_and_revocation(self):
        self.run_cli(f"pwa edit {DEVICE} --name Celular", DEVICES)
        self.assertEqual(self.run_cli("pwa list", DEVICES)[0]["name"], "Celular")
        self.fail_cli(f"pwa remove {DEVICE} --confirm {DEVICE}", (403, {}))
        self.assertEqual(self.run_cli("pwa list", DEVICES)[0]["name"], "Celular")
        self.run_cli(f"pwa remove {DEVICE} --confirm {DEVICE}", OK)
        self.check_post("/admin/revoke", dict(device=DEVICE))
        self.assertNotIn("Celular", self.config.read_text())
        self.fail_cli(f"pwa edit {DEVICE} --name Celular", {"devices": []})

    def test_test_and_receipt(self):
        self.assertEqual(self.run_cli(f"pwa test {DEVICE}", (201, DELIVERY)), DELIVERY)
        self.check_post("/admin/test", dict(device=DEVICE))
        for state in [True, False]:
            self.assertEqual(
                self.run_cli(f"pwa receipt {DEVICE} {MID}", dict(opened=state)),
                dict(opened=state),
            )
            self.check_post("/admin/receipt", dict(device=DEVICE, id=MID))
        with patch("time.sleep"):
            result = self.run_cli(
                f"pwa test {DEVICE} --wait",
                (201, DELIVERY),
                dict(opened=False),
                dict(opened=True),
            )
            self.assertTrue(result["opened"])
            self.fail_cli(f"pwa test {DEVICE} --wait", (201, dict(DELIVERY, expires=1)))
            self.fail_cli(f"pwa test {DEVICE} --wait", (201, DELIVERY), TimeoutError())

    def test_every_remote_command_handles_denial_timeout_and_bad_schema(self):
        commands = [
            "topic list",
            "topic create ci",
            "topic edit ci --once",
            "topic enable ci",
            "topic disable ci",
            "topic remove ci --yes",
            "pwa pair",
            "pwa register",
            "pwa list",
            f"pwa approve {DEVICE} --confirm {DEVICE}",
            f"pwa edit {DEVICE} --name Nome",
            f"pwa remove {DEVICE} --confirm {DEVICE}",
            f"pwa test {DEVICE}",
            f"pwa receipt {DEVICE} {MID}",
            "send ci",
            "overview",
            ADD,
        ]
        for command in commands:
            for failure in [
                (403, {"error": "SENSITIVE"}),
                TimeoutError("SENSITIVE"),
                {"error": "SENSITIVE"},
            ]:
                with self.subTest(command=command, failure=failure):
                    self.fail_cli(command, failure)
                    self.assertEqual(self.connection.request.call_count, 1)
                    self.connection.close.assert_called()
                    self.assertFalse(self.config.exists())

    def test_all_topics(self):
        self.register()
        rows = self.run_cli("topic list --all", TOPICS, TOPICS)
        self.assertEqual(
            rows, [dict(provider="default", **TOPIC), dict(provider="lab", **TOPIC)]
        )
        rows = self.run_cli("topic list --all --search api.example", TOPICS, TOPICS)
        self.assertEqual(rows, [dict(provider="lab", **TOPIC)])
        for failure in [TimeoutError(), (403, {})]:
            self.fail_cli("topic list --all", TOPICS, failure)
            self.fail_cli("overview --all", TOPICS, DEVICES, failure)

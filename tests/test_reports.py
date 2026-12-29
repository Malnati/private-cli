import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, patch

from private_cli import __version__
from private_cli.api import Error
from private_cli.profiles import Registry
from tests.test_commands import (
    ACTIVE,
    DEVICE,
    DEVICES,
    INVITE,
    OK,
    READER,
    TOPIC,
    TOPICS,
    Terminal,
)

ROOT = Path(__file__).resolve().parents[1]


class Reports(Terminal):
    def launcher_env(self):
        return dict(
            PATH=os.pathsep.join([str(Path(sys.executable).parent), os.defpath]),
            XDG_CONFIG_HOME=str(self.home),
        )

    def test_help(self):
        from private_cli.arguments import parser

        root = parser()
        self.assertIn("Uso private.sh", root.format_usage())
        self.assertIn("Opções", root.format_help())
        for bad in ["--wat", "pwa unknown", "topic list --unsupported"]:
            self.fail_cli(bad)
            self.http.assert_not_called()

    def test_version(self):
        for script in ("private.sh", "send.sh"):
            with self.subTest(script=script):
                result = subprocess.run(
                    [str(ROOT / script), "--version"],
                    cwd=self.home,
                    env=self.launcher_env(),
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=5,
                )
                self.assertEqual(result.stdout, f"private-cli {__version__}\n")
                self.assertEqual(result.stderr, "")

    def test_human_output(self):
        self.assertIn(
            "0 registros", self.run_cli("topic list", {"topics": []}, human=True)
        )
        for state in (True, False):
            output = self.run_cli(
                "topic list", {"topics": [dict(TOPIC, enabled=state)]}, human=True
            )
            self.assertIn("sim" if state else "não", output)
            self.assertIn("bot", output)
            self.assertIn("default", output)
        for confirmed in (0, 1):
            rows = self.run_cli(
                "pwa list",
                {"devices": [dict(ACTIVE, confirmed=confirmed, pending=2000000000)]},
            )
            self.assertIn(
                "aprovação" if confirmed else "confirmação", rows[0]["status"]
            )
        self.run_cli("topic edit ci --enabled", OK)
        self.assertIn("ERRO", self.fail_cli("topic edit ci", human=True))
        self.assertIn("ERRO", self.fail_cli("pwa list", b"invalid", human=True))

    def test_private_qr(self):
        fake = Mock()
        fake.QRCode.return_value.get_matrix.return_value = [
            [True, False],
            [False, True],
        ]
        with patch.dict(sys.modules, qrcode=fake):
            output = self.run_cli(
                "pwa pair --qr", dict(code=INVITE, expires=2000000000), human=True
            )
            fake.QRCode.return_value.add_data.assert_called_once_with(INVITE)
            self.assertIn("▄▀", output)
            self.fail_cli("pwa pair --qr", dict(code=INVITE, expires=1), human=True)
            self.fail_cli("pwa pair --qr", tty=False, human=True)
        with patch.dict(sys.modules, qrcode=None):
            self.fail_cli("pwa pair --qr", human=True)
            self.http.assert_not_called()

    def test_conflicts(self):
        first = Registry()
        self.register()
        with self.assertRaises(Error):
            first.save()
        self.run_cli(f"pwa remove {DEVICE} --confirm {DEVICE}", OK)
        self.run_cli(f"pwa edit {DEVICE} --name Nome", DEVICES)
        with patch("os.replace", side_effect=PermissionError()):
            self.assertIn(
                "revogado", self.fail_cli(f"pwa remove {DEVICE} --confirm {DEVICE}", OK)
            )
        for failure in [KeyboardInterrupt(), ConnectionError()]:
            self.fail_cli("topic list", failure)
        with patch("private_cli.cli.dispatch", side_effect=RuntimeError("SENSITIVE")):
            self.assertIn(
                "interna", self.fail_cli("provider list", internal_error=True)
            )

    def test_change_server(self):
        self.register()
        command = "provider edit lab --server https://other.example.org --prefix NEW"
        with patch.dict(os.environ, NEW_ADMIN_TOKEN="n" * 40):
            with patch(
                "private_cli.api.request",
                side_effect=[
                    (READER, "https://other.example.org"),
                    (TOPICS, None),
                    (DEVICES, None),
                ],
            ) as request:
                result = self.run_cli(command)
                self.assertEqual(result["admin"], "NEW_ADMIN_TOKEN")
                self.assertEqual(
                    request.call_args.args[3]["Authorization"], "Bearer " + "n" * 40
                )
            self.fail_cli(command.replace("NEW", "!"))
            self.fail_cli(command.replace("NEW", "LAB"), READER)

    def test_shell_launchers(self):
        for shell in ("bash", "sh"):
            for script, parameters, expected in [
                ("private.sh", ["provider", "list"], 0),
                ("private.sh", ["provider", "link", "missing"], 1),
                ("private.sh", ["bad"], 1),
                ("send.sh", ["--help"], 0),
                ("send.sh", ["--json", "bad/route"], 1),
                ("send.sh", ["--provider", "unknown", "ci"], 1),
            ]:
                with self.subTest(shell=shell, script=script, parameters=parameters):
                    result = subprocess.run(
                        [shell, str(ROOT / script), *parameters],
                        cwd=self.home,
                        env=self.launcher_env(),
                        capture_output=True,
                        check=False,
                        timeout=5,
                    )
                    self.assertEqual(result.returncode, expected)
                    report = (result.stdout + result.stderr).decode()
                    self.assertTrue(report)
                    self.assertNotIn("Traceback", report)
                    if expected:
                        self.assertFalse(result.stdout)

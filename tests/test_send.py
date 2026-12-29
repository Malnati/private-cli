import os
import subprocess
from unittest.mock import patch

from tests.test_commands import DELIVERY, PUBLISHER, Terminal


class Send(Terminal):
    def test_stdin_and_file(self):
        for body in ["Olá\n".encode(), b"x" * 16384]:
            self.assertEqual(
                self.run_cli("send ci", (201, DELIVERY), stdin=body), DELIVERY
            )
            self.check_post("/ci", body, PUBLISHER)
        file = self.home / "input"
        file.write_bytes(b"arquivo")
        self.run_cli(f"send ci --file {file}", (201, DELIVERY))
        self.check_post("/ci", b"arquivo", PUBLISHER)
        self.fail_cli(f"send ci --file {self.home}")
        file.write_bytes(b"")
        self.fail_cli(f"send ci --file {file}")
        for bad in [b"", b"x" * 16385, b"\xff"]:
            self.fail_cli("send ci", stdin=bad)
            self.http.assert_not_called()

    @patch.dict(os.environ, PRIVATE_CLI_LAB_BUILD_APP_TOKEN="x" * 40)
    def test_exec(self):
        with (
            patch("subprocess.Popen") as launch,
            patch("select.select") as ready,
            patch("os.killpg") as kill,
        ):
            ready.return_value = ([1], [], [])
            child = launch.return_value
            child.wait.return_value = 0
            child.stdout.read1.side_effect = [b"resu", b"mo", b""]
            self.run_cli("send ci --exec build --report 'a b'", (201, DELIVERY))
            self.check_post("/ci", b"resumo", PUBLISHER)
            self.assertEqual(launch.call_args.args[0], ["build", "--report", "a b"])
            options = launch.call_args.kwargs
            self.assertFalse(options.get("shell"))
            self.assertTrue(options["start_new_session"])
            self.assertNotIn("PRIVATE_CLI_LAB_BUILD_APP_TOKEN", options["env"])
            self.assertNotIn("ADMIN_TOKEN", options["env"])
            self.assertNotIn("PUBLISHER_TOKEN", options["env"])
            child.wait.return_value = 1
            child.stdout.read1.side_effect = [b"partial", b""]
            self.fail_cli("send ci --exec build")
            child.stdout.read1.side_effect = [b"x" * 16385]
            self.fail_cli("send ci --exec build")
            kill.assert_called_once()
            ready.return_value = ([], [], [])
            self.fail_cli("send ci --exec build")
            self.assertEqual(kill.call_count, 2)
            ready.return_value = ([1], [], [])
            child.stdout.read1.side_effect = [b""]
            child.wait.side_effect = [subprocess.TimeoutExpired("SENSITIVE", 30), 0]
            self.fail_cli("send ci --exec build")
            launch.side_effect = FileNotFoundError()
            self.fail_cli("send ci --exec build")
            self.http.assert_not_called()
        self.fail_cli("send ci --exec")

    def test_exec_forwards_version(self):
        with patch("private_cli.cli.capture", return_value=b"build 1.0") as capture:
            self.run_cli("send ci --exec build --version", (201, DELIVERY))
            self.assertEqual(capture.call_args.args[0], ["build", "--version"])
            self.check_post("/ci", b"build 1.0", PUBLISHER)

    def test_credentials_and_transport(self):
        for name, command in [
            ("ADMIN_TOKEN", "topic list"),
            ("PUBLISHER_TOKEN", "send ci"),
        ]:
            for token in ["", "short", "x" * 257, "a" * 40 + "\n"]:
                with patch.dict(os.environ, {name: token}):
                    self.fail_cli(command)
                    self.http.assert_not_called()
        for response in [
            (301, {}),
            (401, {}),
            (404, {}),
            (409, {}),
            (500, {}),
            b"SENSITIVE",
            (201, {"id": "SENSITIVE"}),
            (201, b"x" * 1100000),
            (200, DELIVERY),
        ]:
            self.fail_cli("send ci", response)
            self.assertEqual(self.connection.request.call_count, 1)
        self.register()
        self.run_cli("--provider lab send ci", (201, DELIVERY))
        self.check_post("/ci", b"Build OK", "d" * 40)

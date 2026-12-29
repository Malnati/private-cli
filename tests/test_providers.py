from unittest.mock import patch

from tests.test_commands import ADD, DEVICES, PWA, READER, SERVER, TOPICS, Terminal


class Providers(Terminal):
    def test_lifecycle(self):
        self.assertEqual([x["id"] for x in self.run_cli("provider list")], ["default"])
        self.register()
        self.assertEqual(self.request(0)[:2], ("GET", "/reader.json"))
        self.assertNotIn("Authorization", self.request(0)[3])
        self.check_post("/admin/topics/list", {}, "c" * 40, 1)
        self.check_post("/admin/list", {}, "c" * 40)
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("c" * 40, self.config.read_text())
        self.assertEqual(
            self.run_cli("provider link lab")["url"], PWA + "/?provider=" + SERVER + "/"
        )
        self.run_cli("provider edit lab --name Produção", READER, TOPICS, DEVICES)
        self.assertEqual(self.run_cli("provider list")[1]["name"], "Produção")
        self.run_cli("--provider lab topic list", TOPICS)
        self.assertEqual(self.http.call_args.args[0], "api.example.org")
        self.check_post("/admin/topics/list", {}, "c" * 40)
        data = self.run_cli("overview --all", TOPICS, DEVICES, TOPICS, DEVICES)
        self.assertEqual([d["provider"] for d in data], ["default", "lab"])
        self.run_cli("provider remove lab --yes")
        self.http.assert_not_called()
        self.assertEqual(len(self.run_cli("provider list")), 1)

    def test_validation(self):
        for server in (
            "http://api.test",
            "https://user@api.test",
            "https://api.test/path",
            "https://api.test?foo",
            "https://api.local",
            "https://127.0.0.1",
            PWA,
        ):
            self.fail_cli(ADD.replace(SERVER, server))
            self.http.assert_not_called()
        for reply in [
            dict(READER, storage=""),
            dict(READER, origin=SERVER),
            dict(READER, rpId="wrong"),
        ]:
            self.fail_cli(ADD, reply)
            self.assertEqual(self.connection.request.call_count, 1)
        for failures in [(READER, (401, {})), (READER, TOPICS, TimeoutError())]:
            self.fail_cli(ADD, *failures)
            self.assertFalse(self.config.exists())

    def test_update_is_atomic_and_never_reuses_credentials_across_hosts(self):
        self.register()
        before = self.config.read_bytes()
        for command in [
            ADD,
            "provider edit lab",
            "provider edit lab --server https://other.example.org",
            "provider remove lab",
            ADD.replace("add lab", "add dup"),
        ]:
            self.fail_cli(command)
            self.http.assert_not_called()
        for failure in [(403, {}), TimeoutError(), {}]:
            self.fail_cli("provider edit lab --name Novo", READER, failure)
            self.assertEqual(before, self.config.read_bytes())
        with patch("os.replace", side_effect=OSError("SENSITIVE")):
            self.fail_cli("provider remove lab --yes")
        self.assertEqual(before, self.config.read_bytes())

    def test_unreadable_configuration(self):
        self.register()
        for raw in ["[]", "SENSITIVE", "{}"]:
            self.config.write_text(raw)
            for cmd in [
                "provider link lab",
                "provider list",
                "provider remove lab --yes",
                "overview --all",
            ]:
                self.fail_cli(cmd)
                self.http.assert_not_called()

    def test_qr(self):
        with patch("private_cli.cli.qr_text", return_value="██") as qr:
            output = self.run_cli("provider link default --qr", human=True)
            self.assertIn("██", output)
            qr.assert_called_once_with(
                "https://private-subscriber.aneety.com/?provider=https://private-topic.aneety.com/"
            )
        self.fail_cli("provider link default --qr")
        with patch.dict("sys.modules", qrcode=None):
            self.assertIn(
                "qrcode", self.fail_cli("provider link default --qr", human=True)
            )

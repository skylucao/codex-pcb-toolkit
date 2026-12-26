"""Offline-only tests. Run python -B -m unittest -v test_pcb_chat from this directory."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import pcb_chat


class ChatTests(unittest.TestCase):
    def setUp(self):
        def fake(target, **kwargs):
            helper = patch(target, **kwargs)
            self.addCleanup(helper.stop)
            return helper.start()

        self.net = fake("pcb_chat.HTTPSConnection")
        self.conn = self.net.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "请核对电源输入。"}}]
        }).encode("utf-8")
        self.env = fake("pcb_chat.os").environ
        self.env.get.return_value = "dummy-not-a-key"
        fake("pcb_chat.Path.is_file", return_value=True)
        self.read = fake("pcb_chat.Path.read_text", return_value="中文系统指引")
        self.deep = ["--provider", "deepseek", "--model", "deepseek-flash", "--question", "保密问题"]

    def run_cli(self, *args):
        out = StringIO()
        err = StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                rc = pcb_chat.main(list(args))
            except SystemExit as exc:
                rc = exc.code
        output = out.getvalue() + err.getvalue()
        self.assertNotIn("dummy-not-a-key", output)
        self.assertNotIn("保密问题", output)
        self.assertNotIn("中文系统指引", output)
        return rc, output

    def test_default_and_dry_mode_never_connect_or_read_environment(self):
        self.assertEqual(pcb_chat.GUIDE, Path(__file__).resolve().with_name("PCB-AI.txt"))
        for args in (self.deep, [*self.deep, "--dry-run"]):
            rc, text = self.run_cli(*args)
            self.assertEqual(rc, 0)
            self.assertIn("未调用 API", text)
        self.read.assert_called_with(encoding="utf-8-sig")
        self.env.get.assert_not_called()
        self.net.assert_not_called()

    def test_deepseek_utf8_body_headers_and_timeout(self):
        rc, text = self.run_cli(*self.deep, "--send", "--timeout", "33")
        self.assertEqual(rc, 0)
        self.assertIn("请核对电源输入。", text)
        self.net.assert_called_once_with("api.deepseek.com", timeout=33)
        self.env.get.assert_called_once_with("DEEPSEEK_API_KEY", "")
        method, path, body = self.conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/chat/completions"))
        self.assertIn("保密问题".encode("utf-8"), body)
        self.assertEqual(json.loads(body), {
            "model": "deepseek-flash", "stream": False,
            "messages": [{"role": "system", "content": "中文系统指引"},
                         {"role": "user", "content": "保密问题"}],
        })
        self.assertEqual(self.conn.request.call_args.kwargs["headers"]["Authorization"],
                         "Bearer dummy-not-a-key")
        self.conn.close.assert_called_once()

    def test_doubao_endpoint_with_user_supplied_files(self):
        self.read.side_effect = ["自定义指引", "审核这块样板"]
        rc, text = self.run_cli("--provider", "doubao", "--model", "ep-test",
                               "--input", "question.txt", "--guide", "guide.txt", "--send")
        self.assertEqual(rc, 0)
        self.env.get.assert_called_once_with("ARK_API_KEY", "")
        self.net.assert_called_once_with("ark.cn-beijing.volces.com", timeout=120)
        method, path, body = self.conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/api/v3/chat/completions"))
        self.assertEqual(json.loads(body)["model"], "ep-test")
        self.assertEqual([m["content"] for m in json.loads(body)["messages"]], ["自定义指引", "审核这块样板"])

    def test_validation_stops_before_request(self):
        for args in (self.deep[:-2], self.deep + ["--input", "two.txt"],
                     self.deep + ["--send", "--dry-run"], self.deep + ["--se"],
                     self.deep + ["--api-key", "dummy-not-a-key"],
                     self.deep + ["--timeout", "0", "--send"]):
            self.assertNotEqual(self.run_cli(*args)[0], 0)
        self.read.return_value = ""
        self.assertEqual(self.run_cli(*self.deep, "--send")[0], 1)
        self.read.side_effect = OSError("保密问题")
        self.assertEqual(self.run_cli(*self.deep, "--send")[0], 1)
        self.net.assert_not_called()
        self.env.get.assert_not_called()

    def test_absent_key_or_control_characters(self):
        for dummy in ("", "x\ny"):
            self.env.get.return_value = dummy
            self.assertEqual(self.run_cli(*self.deep, "--send")[0], 1)
        self.net.assert_not_called()

    def test_redirect_and_errors_are_never_followed_or_echoed(self):
        for status in (301, 302, 307, 308, 401, 429, 500):
            self.net.reset_mock()
            self.response.status = status
            self.response.read.return_value = b"dummy-not-a-key"
            rc, text = self.run_cli(*self.deep, "--send")
            self.assertEqual(rc, 1)
            self.assertIn(str(status), text)
            self.net.assert_called_once()
            self.conn.request.assert_called_once()
            self.response.read.assert_not_called()
            self.conn.close.assert_called_once()

    def test_timeout_no_retry(self):
        self.conn.getresponse.side_effect = TimeoutError("dummy-not-a-key")
        rc, text = self.run_cli(*self.deep, "--send")
        self.assertEqual(rc, 1)
        self.assertIn("超时", text)
        self.conn.request.assert_called_once()
        self.conn.close.assert_called_once()

    def test_malformed_or_empty_response(self):
        for malformed in (b"dummy-not-a-key", b"{}", b'{"choices":[]}', b'{"choices":[{"message":{"content":null}}]}'):
            self.response.read.return_value = malformed
            self.assertEqual(self.run_cli(*self.deep, "--send")[0], 1)

    def test_length_warning_and_redaction(self):
        self.response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "dummy-not-a-key"}, "finish_reason": "length"}]
        }).encode("utf-8")
        rc, text = self.run_cli(*self.deep, "--send")
        self.assertEqual(rc, 0)
        self.assertIn("已隐藏", text)
        self.assertIn("不完整", text)


if __name__ == "__main__":
    unittest.main()

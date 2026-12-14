"""Claude local (CLI falso), erros do Gemini com troca de modelo e detecção do log do MangoHud."""
import asyncio
import importlib.util
import io
import json
import logging
import os
import stat
import sys
import tempfile
import types
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

FAKE = """#!/usr/bin/env python3
import json, os, sys, time
a = sys.argv[1:]
if "--version" in a:
    print("2.1.0 (Claude Code)"); sys.exit(0)
if a[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": os.environ.get("FAKE_LOGGED", "1") == "1", "email": "a@b.c"})); sys.exit(0)
msg = json.loads(sys.stdin.readline())
blocks = msg["message"]["content"]
mode = os.environ.get("FAKE_MODE", "ok")
if mode == "sleep":
    time.sleep(30)
if mode == "login":
    print(json.dumps({"type": "result", "is_error": True, "result": "Not logged in · Please run /login"})); sys.exit(1)
tools = a[a.index("--tools") + 1]
print(json.dumps({"type": "result", "is_error": False,
                  "result": "OK images=%d tools=%s" % (sum(b["type"] == "image" for b in blocks), tools or "none")}))
"""


def fake_home(mode="ok"):
    home = tempfile.mkdtemp()
    bin_dir = Path(home, ".local", "bin")
    bin_dir.mkdir(parents=True)
    path = bin_dir / "claude"
    path.write_text(FAKE)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    os.environ["FAKE_MODE"] = mode
    return home


def load_main(home=""):
    decky = types.ModuleType("decky")
    decky.logger = logging.getLogger("test")
    decky.DECKY_PLUGIN_SETTINGS_DIR = decky.DECKY_PLUGIN_RUNTIME_DIR = tempfile.mkdtemp()
    decky.DECKY_USER_HOME = home
    sys.modules["decky"] = decky
    spec = importlib.util.spec_from_file_location("plugin_claude_local", ROOT / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CONTENTS = [{"role": "user", "parts": [{"text": "oi"}, {"inlineData": {"mimeType": "image/jpeg", "data": "AA"}}]}]


class ClaudeLocalTest(unittest.TestCase):
    def run_claude(self, home, search=False, cancelled=lambda: False):
        import claude
        return asyncio.run(claude.run(CONTENTS, search, "sys", "claude-haiku-5-5", home, tempfile.mkdtemp(), cancelled))

    def test_text_and_image(self):
        reply = self.run_claude(fake_home())
        self.assertEqual(reply["text"], "OK images=1 tools=none")

    def test_search_enables_only_web_tools(self):
        self.assertEqual(self.run_claude(fake_home(), search=True)["text"], "OK images=1 tools=WebSearch,WebFetch")

    def test_missing(self):
        import claude
        with self.assertRaises(claude.ClaudeError) as ctx:
            self.run_claude(tempfile.mkdtemp())
        self.assertEqual(ctx.exception.code, "CLAUDE_MISSING")

    def test_login_error(self):
        import claude
        with self.assertRaises(claude.ClaudeError) as ctx:
            self.run_claude(fake_home("login"))
        self.assertEqual(ctx.exception.code, "CLAUDE_LOGIN")

    def test_timeout_and_cancel(self):
        import claude
        home = fake_home("sleep")
        with mock.patch.object(claude, "TIMEOUT", 1), self.assertRaises(claude.ClaudeError) as ctx:
            self.run_claude(home)
        self.assertEqual(ctx.exception.code, "TIMEOUT")
        with self.assertRaises(claude.ClaudeError) as ctx:
            self.run_claude(home, cancelled=lambda: True)
        self.assertEqual(ctx.exception.code, "CANCELLED")

    def test_status(self):
        import claude_setup
        info = asyncio.run(claude_setup.status(fake_home()))
        self.assertEqual((info["found"], info["logged_in"], info["email"]), (True, True, "a@b.c"))
        self.assertFalse(asyncio.run(claude_setup.status(tempfile.mkdtemp()))["found"])

    def test_ask_through_plugin(self):
        home = fake_home()
        plugin = load_main(home).Plugin()
        asyncio.run(plugin.install_provider("claude"))
        reply = asyncio.run(plugin.ask("oi"))
        self.assertTrue(reply["text"].startswith("OK"), reply)
        self.assertEqual(asyncio.run(plugin.test_key()), "")


class GeminiErrorsTest(unittest.TestCase):
    def setUp(self):
        self.main = load_main()
        self.plugin = self.main.Plugin()
        asyncio.run(self.plugin.set_key("g" * 30))
        self.main.DEAD.clear()

    @staticmethod
    def http(code):
        return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(b""))

    def test_503_switches_model(self):
        import gemini
        calls = []

        def fake(key, model, contents, search, tokens, system):
            calls.append(model)
            if len(calls) <= 3:  # 1 tentativa + 2 novas no modelo principal
                raise self.http(503)
            return {"text": "ok", "sources": []}

        with mock.patch.object(gemini, "call", fake), mock.patch("time.sleep"):
            reply = asyncio.run(self.plugin.ask("oi"))
        self.assertEqual(reply["text"], "ok")
        self.assertEqual(reply["switched"]["from"], calls[0])
        self.assertNotEqual(calls[-1], calls[0])

    def test_503_everywhere_reports_code(self):
        import gemini

        def fake(*args):
            raise self.http(503)

        with mock.patch.object(gemini, "call", fake), mock.patch("time.sleep"):
            reply = asyncio.run(self.plugin.ask("oi"))
        self.assertEqual((reply["error"], reply["code"]), ("BUSY", 503))

    def test_timeout_switches_model(self):
        import gemini
        calls = []

        def fake(key, model, *args):
            calls.append(model)
            if len(calls) == 1:
                raise urllib.error.URLError(TimeoutError("timed out"))
            return {"text": "ok", "sources": []}

        with mock.patch.object(gemini, "call", fake):
            reply = asyncio.run(self.plugin.ask("oi"))
        self.assertEqual(reply["text"], "ok")
        self.assertEqual(len(calls), 2)

    def test_timeout_without_autoswitch(self):
        import gemini
        asyncio.run(self.plugin.set_autoswitch(False))

        def fake(*args):
            raise urllib.error.URLError(TimeoutError("timed out"))

        with mock.patch.object(gemini, "call", fake):
            self.assertEqual(asyncio.run(self.plugin.ask("oi"))["error"], "TIMEOUT")

    def test_thinking_fallback_is_remembered(self):
        import gemini
        gemini.NOFAST.clear()
        seen = []

        class Res(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def urlopen(req, timeout, context):
            body = json.loads(req.data)
            seen.append("generationConfig" in body)
            if "generationConfig" in body:
                raise urllib.error.HTTPError("u", 400, "x", {}, io.BytesIO(b""))
            return Res(json.dumps({"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}).encode())

        with mock.patch("urllib.request.urlopen", urlopen):
            gemini.call("k" * 30, "m1", [], False, 100, "s")
            gemini.call("k" * 30, "m1", [], False, 100, "s")
        self.assertEqual(seen, [True, False, False])  # na segunda pergunta já vai direto sem o pensamento mínimo


class MangoTest(unittest.TestCase):
    def test_output_folder_from_conf(self):
        import metrics
        home = tempfile.mkdtemp()
        logs = Path(home, "Logs")
        logs.mkdir()
        Path(home, ".config", "MangoHud").mkdir(parents=True)
        Path(home, ".config", "MangoHud", "MangoHud.conf").write_text(f"fps\noutput_folder={logs}\n")
        m = metrics.Metrics()
        m.home = home
        self.assertFalse(m.mango_status()["found"])
        self.assertIn("mangohud %command%", m.mango_status()["cmd"])
        (logs / "jogo_2026.csv").write_text("fps,frametime,elapsed\n")
        (logs / "jogo_summary.csv").write_text("x\n")
        status = m.mango_status()
        self.assertTrue(status["found"])
        self.assertTrue(status["path"].endswith("jogo_2026.csv"))


if __name__ == "__main__":
    unittest.main()

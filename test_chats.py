import asyncio
import importlib.util
import logging
import sys
import tempfile
import types
import unittest
from pathlib import Path


def load_main():
    root = Path(__file__).resolve().parents[1]
    decky = types.ModuleType("decky")
    decky.logger = logging.getLogger("test")
    decky.DECKY_PLUGIN_SETTINGS_DIR = decky.DECKY_PLUGIN_RUNTIME_DIR = tempfile.mkdtemp()
    sys.modules["decky"] = decky
    spec = importlib.util.spec_from_file_location("plugin_main_chats", root / "main.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(root))
    spec.loader.exec_module(module)
    return module


class ChatsTest(unittest.TestCase):
    def test_one_chat_per_game_and_clear(self):
        m = load_main()
        p = m.Plugin()
        chats = p._chats()
        p._save_chat(chats, "100", [{"role": "user", "text": "x"}])
        p._save_chat(chats, "200", [{"role": "user", "text": "y"}])
        got = lambda k: asyncio.run(p.get_state(k))["history"]
        self.assertEqual(got("100")[0]["text"], "x")
        self.assertEqual(got("200")[0]["text"], "y")
        asyncio.run(p.clear_history("100"))
        self.assertEqual(got("100"), [])
        self.assertEqual(got("200")[0]["text"], "y")

    def test_old_list_becomes_general_chat(self):
        m = load_main()
        p = m.Plugin()
        p._save(p._hist(), [{"role": "user", "text": "old"}])
        self.assertEqual(p._chats()[""][0]["text"], "old")

    def test_compact_history_is_short(self):
        m = load_main()
        hist = [{"role": "user" if i % 2 == 0 else "model", "text": "a" * 2000} for i in range(30)]
        hist[-2]["ctx"] = "b" * 5000
        out = m.compact_history(hist)
        self.assertLess(len(out), 5500)
        self.assertIn("Assistant:", out)


if __name__ == "__main__":
    unittest.main()

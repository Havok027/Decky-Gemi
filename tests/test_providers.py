"""Instalação/remoção de IAs e conversão de mensagens do Claude."""
import asyncio
import importlib.util
import json
import logging
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_main():
    decky = types.ModuleType("decky")
    decky.logger = logging.getLogger("test")
    decky.DECKY_PLUGIN_SETTINGS_DIR = decky.DECKY_PLUGIN_RUNTIME_DIR = tempfile.mkdtemp()
    sys.modules["decky"] = decky
    spec = importlib.util.spec_from_file_location("plugin_providers", ROOT / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ProviderTest(unittest.TestCase):
    def test_install_and_uninstall(self):
        plugin = load_main().Plugin()
        run = asyncio.run
        run(plugin.set_key("g" * 30))
        run(plugin.install_provider("claude"))
        state = run(plugin.get_state())
        self.assertEqual((state["provider"], state["has_key"]), ("claude", False))
        run(plugin.set_key("c" * 30))
        run(plugin.uninstall_provider("claude"))
        state = run(plugin.get_state())
        self.assertEqual((state["provider"], state["has_key"]), ("google", True))
        with open(plugin._cfg(), encoding="utf-8") as fh:
            self.assertNotIn("c" * 30, json.dumps(json.load(fh)))

    def test_claude_messages(self):
        import claude

        messages = claude.to_messages([
            {"role": "model", "parts": [{"text": "solta"}]},
            {"role": "user", "parts": [{"text": "oi"}, {"inlineData": {"mimeType": "image/png", "data": "AA"}}]},
        ])
        self.assertEqual(len(messages), 1)
        self.assertEqual([b["type"] for b in messages[0]["content"]], ["text", "image"])


if __name__ == "__main__":
    unittest.main()

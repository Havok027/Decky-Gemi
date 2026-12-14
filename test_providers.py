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
        self.assertEqual(state["provider"], "claude")  # sem chave: o Claude é local
        run(plugin.uninstall_provider("claude"))
        state = run(plugin.get_state())
        self.assertEqual((state["provider"], state["has_key"]), ("google", True))
        with open(plugin._cfg(), encoding="utf-8") as fh:
            self.assertNotIn("claude", json.load(fh).get("installed", []))

    def test_claude_input(self):
        import claude

        blocks = claude.build_input([
            {"role": "user", "parts": [{"text": "oi"}]},
            {"role": "model", "parts": [{"text": "olá"}]},
            {"role": "user", "parts": [{"text": "e isto?"}, {"inlineData": {"mimeType": "image/png", "data": "AA"}}]},
        ])
        self.assertEqual([b["type"] for b in blocks], ["text", "text", "image"])
        self.assertIn("User: oi", blocks[0]["text"])


if __name__ == "__main__":
    unittest.main()

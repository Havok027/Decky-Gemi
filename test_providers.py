"""Instalação, ordem e conversão de mensagens."""
import asyncio
import importlib.util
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
    def test_install_order_uninstall(self):
        plugin, run = load_main().Plugin(), asyncio.run
        run(plugin.install_provider("groq"))
        run(plugin.move_provider("groq", -1))
        self.assertEqual(run(plugin.get_state())["providers"][0]["id"], "groq")
        run(plugin.uninstall_provider("groq"))
        self.assertEqual(run(plugin.get_state())["provider"], "google")

    def test_claude_removed(self):
        plugin = load_main().Plugin()
        plugin._save(plugin._cfg(), {"provider": "claude", "installed": ["claude"], "claude": {"model": "x"}})
        plugin._drop_claude()
        self.assertEqual(plugin._load(plugin._cfg(), {}), {"provider": "google", "installed": []})

    def test_image_message(self):
        import openai_compat

        out = openai_compat.messages([{"role": "user", "parts": [
            {"text": "isto?"}, {"inlineData": {"mimeType": "image/png", "data": "AA"}}]}], "s")
        self.assertEqual(out[1]["content"][1]["image_url"]["url"], "data:image/png;base64,AA")

    def test_openrouter_order(self):
        load_main()
        import openrouter as o

        live = ["x/novo:free", "google/gemma-4-31b-it:free", "openrouter/free", "nvidia/nemotron-3.5-super-vl:free"]
        self.assertEqual(o.ranked(live), ["nvidia/nemotron-3.5-super-vl:free", "google/gemma-4-31b-it:free", "x/novo:free"])
        o.CACHE.update(at=9e12, ids=live)
        self.assertEqual(o.options()[-1], ("openrouter/free", "auto"))
        self.assertEqual(o.options()[0][1], "best")
        self.assertEqual(o.queue(o.DEFAULT_MODEL)[-1], "openrouter/free")
        self.assertEqual(o.queue("openrouter/free")[0], "openrouter/free")
        self.assertEqual(o.queue("google/gemma-4-31b-it:free")[0], "google/gemma-4-31b-it:free")
        o.CACHE.update(at=0.0, ids=[])


if __name__ == "__main__":
    unittest.main()

"""Carrega o main.py como o Decky faz: sem a pasta do plugin no sys.path."""
import importlib.util
import logging
import sys
import tempfile
import types
import unittest
from pathlib import Path


class LoadTest(unittest.TestCase):
    def test_backend_loads(self):
        root = Path(__file__).resolve().parents[1]
        decky = types.ModuleType("decky")
        decky.logger = logging.getLogger("test")
        decky.DECKY_PLUGIN_SETTINGS_DIR = decky.DECKY_PLUGIN_RUNTIME_DIR = tempfile.mkdtemp()
        sys.modules["decky"] = decky
        sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != root]
        spec = importlib.util.spec_from_file_location("plugin_main", root / "main.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertIsNotNone(module.Plugin._recorder)
        self.assertIsNotNone(module.Plugin._shot)


if __name__ == "__main__":
    unittest.main()

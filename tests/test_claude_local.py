"""Cascata entre IAs e botão Parar (nome mantido para substituir o teste antigo no repositório)."""
import asyncio
import io
import unittest
import urllib.error
from unittest import mock

from test_providers import load_main


def http(code):
    return urllib.error.HTTPError("u", code, "e", None, io.BytesIO(b""))


class CascadeTest(unittest.TestCase):
    def setUp(self):
        self.main = load_main()
        self.plugin = self.main.Plugin()
        self.plugin._save(self.plugin._cfg(), {"key": "g" * 30, "installed": ["groq"], "groq": {"key": "q" * 30}, "search": True})

    def ask(self, gemini, groq):
        p = self.main.providers.PROVIDERS
        with mock.patch.object(p["google"].module, "call", gemini), mock.patch.object(p["groq"].module, "call", groq):
            return asyncio.run(self.plugin.ask("oi"))

    def test_fallback(self):
        reply = self.ask(mock.Mock(side_effect=http(429)), mock.Mock(return_value={"text": "ok", "sources": []}))
        self.assertEqual(reply["switched"]["provider"], "Groq")
        self.assertTrue(reply["switched"]["nosearch"])

    def test_each_ai_gets_its_own_history(self):
        hist = [{"role": "user" if i % 2 == 0 else "model", "text": f"msg{i}"} for i in range(8)]
        self.plugin._save_chat(self.plugin._chats(), "", hist)
        asyncio.run(self.plugin.set_history("groq", 2))
        groq = mock.Mock(return_value={"text": "ok", "sources": []})
        self.ask(mock.Mock(side_effect=http(429)), groq)
        sent = groq.call_args[0][2][0]["parts"][0]["text"]
        self.assertEqual(sent.count("msg"), 2)
        self.assertIn("msg7", sent)

    def test_exhausted(self):
        reply = self.ask(mock.Mock(side_effect=http(503)), mock.Mock(side_effect=http(429)))
        self.assertEqual((reply["error"], reply["who"]), ("EXHAUSTED", "Gemini, Groq"))

    def test_stop(self):
        def stop(*_):
            self.main.GEN["n"] += 1
            raise http(429)

        groq = mock.Mock()
        self.assertEqual(self.ask(stop, groq)["error"], "CANCELLED")
        groq.assert_not_called()
        self.assertEqual(self.plugin._load(self.plugin._hist(), []), [])


if __name__ == "__main__":
    unittest.main()

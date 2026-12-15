import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metrics import Metrics  # noqa: E402

HEAD = "os,cpu,gpu\nlinux,amd,amd\nfps,frametime,elapsed\n"


def rows(start: int, n: int) -> str:
    return "".join(f"60,16.6,{(start + i) * 16_000_000}\n" for i in range(n))


class MangoLogTest(unittest.TestCase):
    def test_reset_then_new_rows_are_measured(self):
        home = tempfile.mkdtemp()
        m = Metrics()
        m.home = home
        os.makedirs(m.folder())
        path = os.path.join(m.folder(), "game.csv")
        with open(path, "w") as fh:
            fh.write(HEAD + rows(0, 400))
        self.assertIn("avg 60", m._mango(time.time() - 5, 20))
        size = os.path.getsize(path)
        m.reset_logs()
        self.assertLess(os.path.getsize(path), 200)
        with open(path, "r+b") as fh:  # o jogo continua gravando na posição antiga
            fh.seek(size)
            fh.write(rows(400, 200).replace("60,", "30,").encode())
        self.assertIn("avg 30", m._mango(time.time() - 5, 20))

    def test_clear_logs_removes_all(self):
        m = Metrics()
        m.home = tempfile.mkdtemp()
        os.makedirs(m.folder())
        open(os.path.join(m.folder(), "a.csv"), "w").write(HEAD)
        m.clear_logs()
        self.assertFalse(os.listdir(m.folder()))


if __name__ == "__main__":
    unittest.main()

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from device import Device  # noqa: E402


def supply(root: str, name: str, **files: str) -> None:
    os.makedirs(os.path.join(root, name))
    for key, value in files.items():
        with open(os.path.join(root, name, key), "w") as fh:
            fh.write(value)


class PowerTest(unittest.TestCase):
    def test_plugged_in_by_mains(self):
        root = tempfile.mkdtemp()
        supply(root, "ACAD", type="Mains", online="1")
        supply(root, "BAT0", type="Battery", status="Charging")
        self.assertEqual(Device().power(root), "plugged in (AC)")

    def test_on_battery(self):
        root = tempfile.mkdtemp()
        supply(root, "ACAD", type="Mains", online="0")
        supply(root, "BAT0", type="Battery", status="Discharging")
        self.assertEqual(Device().power(root), "on battery")

    def test_ignores_peripheral_batteries_and_uses_battery_status(self):
        root = tempfile.mkdtemp()
        supply(root, "hid-controller", type="Battery", scope="Device", status="Charging")
        supply(root, "BAT0", type="Battery", status="Discharging")
        self.assertEqual(Device().power(root), "on battery")

    def test_full_means_plugged(self):
        root = tempfile.mkdtemp()
        supply(root, "BAT0", type="Battery", status="Full")
        self.assertEqual(Device().power(root), "plugged in (AC)")

    def test_unknown_is_empty(self):
        self.assertEqual(Device().power(tempfile.mkdtemp()), "")


if __name__ == "__main__":
    unittest.main()

import glob
import re
from typing import Optional

DMI = "/sys/devices/virtual/dmi/id/"
VALVE = {"Jupiter": "Steam Deck LCD", "Galileo": "Steam Deck OLED"}
JUNK = {"", "none", "default string", "to be filled by o.e.m.", "system product name", "not applicable", "unknown"}


def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def _clean(value: str) -> str:
    return "" if value.strip().lower() in JUNK else value.strip()


PS = "/sys/class/power_supply"


class Device:
    """Nome do aparelho (ex.: 'Lenovo Legion Go (AMD Ryzen Z1 Extreme)'), lido uma vez do sistema."""

    def __init__(self) -> None:
        self._name: Optional[str] = None

    def _cpu(self) -> str:
        for line in _read("/proc/cpuinfo").splitlines():
            if line.lower().startswith("model name"):
                text = line.partition(":")[2]
                text = re.sub(r"\((R|TM|tm)\)|\bwith Radeon.*|\bw/ Radeon.*", "", text, flags=re.I)
                return " ".join(text.split())
        return ""

    def power(self, root: str = PS) -> str:
        """Tomada ou bateria agora ('plugged in (AC)', 'on battery' ou vazio): o TDP permitido pode mudar com a tomada."""
        seen = False
        for entry in sorted(glob.glob(root + "/*")):
            if _read(entry + "/scope").lower() == "device":
                continue  # bateria de periférico (controle, fone), não do aparelho
            if _read(entry + "/type").lower() in ("mains", "usb"):
                seen = True
                if _read(entry + "/online") == "1":
                    return "plugged in (AC)"
        for entry in sorted(glob.glob(root + "/BAT*")):
            status = _read(entry + "/status").lower()
            if status in ("charging", "full", "not charging"):
                return "plugged in (AC)"
            if status == "discharging":
                return "on battery"
        return "on battery" if seen else ""

    def os_name(self) -> str:
        for line in _read("/etc/os-release").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.partition("=")[2].strip().strip("\"'")
        return ""

    def ram_gb(self) -> int:
        for line in _read("/proc/meminfo").splitlines():
            if line.startswith("MemTotal"):
                try:
                    return round(int(line.split()[1]) / 1048576)
                except (IndexError, ValueError):
                    return 0
        return 0

    def name(self) -> str:
        if self._name is None:
            vendor = _clean(_read(DMI + "sys_vendor"))
            board = _clean(_read(DMI + "board_name"))
            if board in VALVE:
                name = VALVE[board]
            else:
                model = next((v for v in (_clean(_read(DMI + f)) for f in ("product_family", "product_version", "product_name")) if v), "")
                name = model if vendor.lower() in model.lower() else f"{vendor} {model}".strip()
            cpu = self._cpu()
            self._name = f"{name} ({cpu})" if name and cpu else (name or cpu)
        return self._name

"""Resumo do ProtonDB (nível, nota e número de relatos). Falha em silêncio: a análise segue sem ele."""
import json
import urllib.request
from typing import Dict

URL = "https://www.protondb.com/api/v1/reports/summaries/{}.json"
CACHE: Dict[str, str] = {}


class ProtonDB:
    def summary(self, appid: str) -> str:
        if appid in CACHE:
            return CACHE[appid]
        text = ""
        try:
            req = urllib.request.Request(URL.format(appid), headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8", "ignore"))
            if data.get("tier"):
                text = (f"ProtonDB summary (community reports, mostly from Steam Deck; may not match this device): tier {data['tier']}"
                        f", trending {data.get('trendingTier', '?')}, best reported {data.get('bestReportedTier', '?')}"
                        f", score {data.get('score', '?')}, {data.get('total', '?')} reports, confidence {data.get('confidence', '?')}. "
                        "No per-report details (launch options, Proton versions) are available: do not invent them; "
                        "tell the user to open the ProtonDB page for those.")
        except Exception:
            text = ""
        CACHE[appid] = text
        return text

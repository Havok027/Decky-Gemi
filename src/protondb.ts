import { fetchNoCors } from "@decky/api";

const cache = new Map<string, string>();

/** Busca pelo próprio Decky (fetchNoCors), como o plugin ProtonDB Badges: o backend do plugin pode ser barrado pelo site. */
const get = async (url: string, ms = 6000): Promise<{ data?: any; why?: string }> => {
  try {
    const res = await Promise.race([
      fetchNoCors(url),
      new Promise<never>((_, reject) => setTimeout(() => reject(new Error("timeout")), ms)),
    ]);
    if (res.status !== 200) return { why: `HTTP ${res.status}` };
    return { data: await res.json() };
  } catch (err) {
    return { why: err instanceof Error ? err.message : "network error" };
  }
};

const DECK = ["unknown", "unsupported", "playable", "verified"];

/** Texto para a IA: resumo do ProtonDB e status oficial do Steam Deck. Em falha, diz o motivo em vez de omitir. */
export const protonInfo = async (appid: string): Promise<string> => {
  if (!/^\d+$/.test(appid) || Number(appid) >= 10_000_000) return ""; // atalhos de fora da Steam têm ids enormes
  const hit = cache.get(appid);
  if (hit) return hit;
  const [db, deck] = await Promise.all([
    get(`https://www.protondb.com/api/v1/reports/summaries/${appid}.json`),
    get(`https://store.steampowered.com/saleaction/ajaxgetdeckappcompatibilityreport?nAppID=${appid}`),
  ]);
  const parts: string[] = [];
  const d = db.data;
  if (d?.tier) {
    parts.push(`ProtonDB summary (community reports, mostly from Steam Deck; may not match this device): tier ${d.tier}, trending ${d.trendingTier ?? "?"}, `
      + `best reported ${d.bestReportedTier ?? "?"}, score ${d.score ?? "?"}, ${d.total ?? "?"} reports, confidence ${d.confidence ?? "?"}.`);
  } else {
    parts.push(`ProtonDB: could not be fetched (${db.why ?? "no tier in the answer"}); tell the user this and point to the ProtonDB button.`);
  }
  const cat = DECK[Number(deck.data?.results?.resolved_category) - 1];
  if (cat) parts.push(`Steam Deck compatibility (Valve): ${cat}.`);
  parts.push("No per-report details (launch options, Proton versions) are available: do not invent them.");
  const text = parts.join(" ");
  if (d?.tier) cache.set(appid, text); // falhas não ficam em cache: a próxima análise tenta de novo
  return text;
};

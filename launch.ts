import { Router } from "@decky/ui";

const BACKUP = "decky-sage-launch-backup";
const steam = (): any => (window as any).SteamClient;

const load = (): Record<string, string> => {
  try { return JSON.parse(localStorage.getItem(BACKUP) ?? "{}"); } catch { return {}; }
};
const save = (data: Record<string, string>) => {
  try { localStorage.setItem(BACKUP, JSON.stringify(data)); } catch { /* sem armazenamento */ }
};

/** Há opções originais guardadas deste jogo (o plugin mexeu nelas e ainda não restaurou). */
export const hasBackup = (appid: string): boolean => !!appid && appid in load();

/** Lê as opções de inicialização atuais do jogo; null se o Steam não responder. */
const readOptions = (appid: number): Promise<string | null> => new Promise((resolve) => {
  const apps = steam()?.Apps;
  if (!apps?.RegisterForAppDetails) { resolve(null); return; }
  let done = false;
  let reg: any;
  const finish = (value: string | null) => {
    if (done) return;
    done = true;
    try { reg?.unregister?.(); } catch { /* ignora */ }
    resolve(value);
  };
  try {
    reg = apps.RegisterForAppDetails(appid, (d: any) => finish(typeof d?.strLaunchOptions === "string" ? d.strLaunchOptions : ""));
    if (done) reg?.unregister?.();
  } catch { finish(null); }
  setTimeout(() => finish(null), 2500);
});

/** Liga o log do MangoHud nas opções de inicialização, guardando as originais para restaurar depois. */
export const enableMango = async (appid: string, env: string): Promise<"ok" | "own" | "fail"> => {
  const id = Number(appid);
  const apps = steam()?.Apps;
  if (!id || !apps?.SetAppLaunchOptions) return "fail";
  const cur = await readOptions(id);
  if (cur === null) return "fail";
  if (/mangohud/i.test(cur)) return "own"; // o usuário já usa o MangoHud: não mexe
  const next = cur.includes("%command%")
    ? `${env} ${cur.replace("%command%", "mangohud %command%")}`
    : `${env} mangohud %command%${cur.trim() ? ` ${cur.trim()}` : ""}`;
  try {
    const saved = load();
    if (!(appid in saved)) saved[appid] = cur;
    save(saved);
    apps.SetAppLaunchOptions(id, next);
    return "ok";
  } catch { return "fail"; }
};

/** Devolve as opções originais do jogo. false se não havia nada a restaurar. */
export const restoreLaunchOptions = async (appid: string): Promise<boolean> => {
  const saved = load();
  if (!appid || !(appid in saved)) return false;
  try {
    steam().Apps.SetAppLaunchOptions(Number(appid), saved[appid]);
    delete saved[appid];
    save(saved);
    return true;
  } catch { return false; }
};

/** Fecha e abre de novo o jogo em execução. */
export const restartGame = async (): Promise<boolean> => {
  const app: any = Router.MainRunningApp;
  const apps = steam()?.Apps;
  if (!app || !apps?.TerminateApp || !apps?.RunGame) return false;
  const gameId = String(app.gameid ?? app.appid);
  try {
    apps.TerminateApp(gameId, false);
    await new Promise((r) => setTimeout(r, 5000));
    apps.RunGame(gameId, "", -1, 100);
    return true;
  } catch { return false; }
};

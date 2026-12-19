import { Router } from "@decky/ui";

const BACKUP = "decky-sage-launch-backup";
const steam = (): any => (window as any).SteamClient;

/** orig = opções do usuário antes de mexermos; applied = o que gravamos (só restauramos se ele não editou depois). */
type Saved = { orig: string; applied: string };

const load = (): Record<string, Saved> => {
  try {
    const raw = JSON.parse(localStorage.getItem(BACKUP) ?? "{}");
    return Object.fromEntries(Object.entries(raw).map(([k, v]) => [k, typeof v === "string" ? { orig: v, applied: "" } : v as Saved]));
  } catch { return {}; }
};
const save = (data: Record<string, Saved>) => {
  try { localStorage.setItem(BACKUP, JSON.stringify(data)); } catch { /* sem armazenamento */ }
};

/** Há opções originais guardadas deste jogo (o plugin mexeu nelas e ainda não restaurou). */
export const hasBackup = (appid: string): boolean => !!appid && appid in load();
export const anyBackup = (): boolean => Object.keys(load()).length > 0;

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
  setTimeout(() => finish(null), 4000);
});

/** Encaixa o MangoHud nas opções que o usuário já tem, sem apagar nada dele. */
export const mergeOptions = (cur: string, env: string): string => {
  const opts = env.slice("MANGOHUD_CONFIG=".length);
  let next = cur.trim();
  const cfg = /MANGOHUD_CONFIG=("[^"]*"|'[^']*'|\S*)/;
  const found = next.match(cfg);
  if (found) {
    // já existe um MANGOHUD_CONFIG: soma as nossas opções às dele (as nossas pasta/log valem)
    const mine = found[1].replace(/^["']|["']$/g, "").split(",").filter((x) => x.trim() && !/^(output_folder|autostart_log)=/.test(x.trim()));
    next = next.replace(cfg, `MANGOHUD_CONFIG=${[...mine, opts].join(",")}`);
  } else if (next.includes("%command%")) {
    next = `${env} ${next}`;
  }
  if (!/(^|[\s/])mangohud(\s|$)/.test(next)) {
    next = next.includes("%command%")
      ? next.replace("%command%", "mangohud %command%")
      : `${env} mangohud %command%${next ? ` ${next}` : ""}`;
  }
  return next;
};

/** Liga o log do MangoHud nas opções de inicialização, guardando as originais para restaurar depois. */
/** Põe o wrapper logo depois das variáveis iniciais, ANTES de outros wrappers (ex.: mako-launch, que lê o que vem depois dele). */
export const wrap = (orig: string, script: string): string => {
  const cur = orig.trim();
  if (!cur.includes("%command%")) return `${script} %command%${cur ? ` ${cur}` : ""}`;
  // gamescope e similares: o `--` separa as opções do jogo, então o MangoHud vai logo antes do %command%
  if (/\s--\s+%command%/.test(cur)) return cur.replace("%command%", `${script} %command%`);
  const lead = cur.match(/^(?:[A-Za-z_][A-Za-z0-9_]*=(?:"[^"]*"|'[^']*'|\S*)\s+)*/);
  const at = lead ? lead[0].length : 0;
  return `${cur.slice(0, at)}${script} ${cur.slice(at)}`;
};

/** Como ficariam as opções do jogo com o MangoHud (para copiar e colar à mão). */
export const previewOptions = async (appid: string, env: string, script: string): Promise<string> => {
  const cur = await readOptions(Number(appid));
  if (cur === null) return "";
  return script && !/mangohud/i.test(cur) ? wrap(cur, script) : mergeOptions(cur, env);
};

export const enableMango = async (appid: string, env: string, script = ""): Promise<"ok" | "fail"> => {
  const id = Number(appid);
  const apps = steam()?.Apps;
  if (!id || !apps?.SetAppLaunchOptions) return "fail";
  const cur = await readOptions(id);
  if (cur === null) return "fail";
  const saved = load();
  const orig = appid in saved ? saved[appid].orig : cur; // já mexemos antes: o original continua o mesmo
  // Wrapper curto quando dá (não mexe no resto do comando, mesmo enorme); com mangohud já presente, só soma as opções
  const next = script && !/mangohud/i.test(orig) ? wrap(orig, script) : mergeOptions(orig, env);
  try {
    saved[appid] = { orig, applied: next };
    save(saved);
    apps.SetAppLaunchOptions(id, next);
    await new Promise((r) => setTimeout(r, 700));
    const back = await readOptions(id); // o Steam pode recusar ou cortar opções muito longas: confere antes de reiniciar
    if (back !== null && back.trim() !== next.trim()) {
      apps.SetAppLaunchOptions(id, orig);
      delete saved[appid];
      save(saved);
      return "fail";
    }
    return "ok";
  } catch { return "fail"; }
};

/** Devolve as opções originais do jogo (se o usuário as editou depois, respeita a edição). */
export const restoreLaunchOptions = async (appid: string): Promise<boolean> => {
  const saved = load();
  const item = saved[appid];
  if (!appid || !item) return false;
  try {
    const cur = await readOptions(Number(appid));
    if (cur === null || !item.applied || cur.trim() === item.applied.trim()) steam().Apps.SetAppLaunchOptions(Number(appid), item.orig);
    delete saved[appid];
    save(saved);
    return true;
  } catch { return false; }
};

let seen = false;

/** Quando a sessão do jogo aberta com o nosso MangoHud termina (fechou ou reiniciou): restaura as opções e apaga o log. */
export const watchLaunch = async (active: () => Promise<boolean>, clean: () => Promise<void>): Promise<boolean> => {
  const ids = Object.keys(load());
  if (!ids.length) { seen = false; return false; }
  if (await active()) { seen = true; return false; }
  if (!seen) return false; // ainda não reiniciaram o jogo com o comando
  seen = false;
  for (const id of ids) await restoreLaunchOptions(id);
  await clean();
  return true;
};

const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
const running = (): boolean => { try { return !!Router.MainRunningApp; } catch { return false; } };
/** Espera o jogo passar a estar (want=true) ou deixar de estar (want=false) em execução. */
const waitRunning = async (want: boolean, ms: number): Promise<boolean> => {
  for (let t = 0; t < ms; t += 500) { if (running() === want) return true; await sleep(500); }
  return running() === want;
};

/** Fecha e abre de novo o jogo em execução. ok = reabriu; closed = fechou mas não reabriu; fail = nem fechou. */
export const restartGame = async (): Promise<"ok" | "closed" | "fail"> => {
  const app: any = Router.MainRunningApp;
  const sc = steam();
  const apps = sc?.Apps;
  if (!app || !apps?.TerminateApp) return "fail";
  const gameId = String(app.gameid ?? app.appid);
  try {
    apps.TerminateApp(gameId, false);
    // O Steam novo demora mais a encerrar a sessão e ignora a abertura enquanto ela existe: espera de verdade, sem tempo fixo.
    if (!(await waitRunning(false, 20000))) { apps.TerminateApp(gameId, true); await waitRunning(false, 10000); }
    if (running()) return "fail";
    await sleep(2000);
    const launchers = [
      () => apps.RunGame?.(gameId, "", -1, 100),
      () => sc?.URL?.ExecuteSteamURL?.(`steam://rungameid/${gameId}`),
      () => apps.RunGame?.(gameId, "", -1, 100),
    ];
    for (const go of launchers) {
      try { go(); } catch { /* tenta o próximo jeito */ }
      if (await waitRunning(true, 10000)) return "ok"; // só vale se o jogo realmente voltou
    }
    return "closed";
  } catch { return running() ? "fail" : "closed"; }
};

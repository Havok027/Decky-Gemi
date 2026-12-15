import { ModalRoot, showModal } from "@decky/ui";
import { useEffect, useState } from "react";
import { mangoStatus } from "./api";
import { t } from "./i18n";
import { enableMango, hasBackup, restartGame, restoreLaunchOptions } from "./launch";
import { Row, savedAnswers } from "./Questionnaire";
import { GButton, Skin } from "./ui";
import { analyzePerformance, copyText, deviceName, notify, runningAppId, runningGame, useChat } from "./useChat";

type Mango = { found: boolean; path: string; cmd: string; env: string; folder: string; launched: boolean };

function PerformanceModal({ game, device, closeModal }: { game: string; device: string; closeModal?: () => void }) {
  const [sym, setSym] = useState("5");
  const [seen, setSeen] = useState(0);
  const { pending } = useChat();
  const [mango, setMango] = useState<Mango | null>(null);
  const [missing, setMissing] = useState(false);
  const [configured, setConfigured] = useState(false);
  const [backup, setBackup] = useState(hasBackup(runningAppId()));
  const appid = runningAppId();
  useEffect(() => { void mangoStatus().then(setMango).catch(() => setMango(null)); }, []);
  const a = savedAnswers(appid); // só usa a configuração se o usuário a definiu para ESTE jogo
  const summary = a ? `${a.res} · ${a.fps} fps${a.fg ? ` · ${t("fg")}` : ""}${a.fsr ? " · FSR 4 mod" : ""} · ${t(`p_${a.prio}`)}` : "";
  const ready = (m: Mango | null) => !!m?.launched && m.found; // log DESTA sessão do jogo (aberto com o comando)
  const run = () => { closeModal?.(); void analyzePerformance(sym, seen, a); };
  const start = async () => {
    const m = await mangoStatus().catch(() => null);
    setMango(m);
    if (ready(m)) run(); else setMissing(true);
  };
  const recheck = async () => {
    const m = await mangoStatus().catch(() => null);
    setMango(m);
    if (ready(m)) run(); else notify(!m ? "logStill" : m.launched ? "logWait" : "logNoEnv");
  };
  const auto = async () => {
    if (!mango) return;
    const r = await enableMango(appid, mango.env);
    if (r === "ok") { setConfigured(true); setBackup(true); notify("cfgOk"); } else notify("cfgFail");
  };
  const restore = async () => { if (await restoreLaunchOptions(appid)) { setBackup(false); notify("restored"); } };
  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin>
        <b className="px-title">📊 {t("q6")}</b>
        <div className="px-hint">{game} · {device}</div>
        {!!summary && <div className="px-hint">{summary}</div>}
        {!missing && <>
          <Row label={t("rSym")} value={sym} onPick={setSym} cols="g3"
            options={[["1", t("sym1")], ["2", t("sym2")], ["3", t("sym3")], ["4", t("sym4")], ["5", t("sym5")]]} />
          <Row label={t("rSeen")} value={seen} onPick={setSeen} cols="g3"
            options={[[0, t("unk")], [30, "30"], [40, "40"], [60, "60"], [120, "120"]]} />
          {ready(mango) && <div className="px-hint px-cl-log">{t("mangoOk")}</div>}
          <div className="px-hint">{t("perfInfo")}</div>
          <div className="px-qz-row">
            <GButton on disabled={!!pending} onClick={() => void start()}>{t("startPerf")}</GButton>
          </div>
          {backup && <GButton wide onClick={() => void restore()}>↩ {t("restoreOpts")}</GButton>}
        </>}
        {missing && mango && <>
          <div className="px-hint">{t(mango.launched ? "logGone" : "logAsk")}</div>
          <div className="px-hint px-cl-log">{mango.cmd}</div>
          <GButton wide onClick={() => void copyText(mango.cmd)}>📋 {t("copy")}</GButton>
          <GButton wide disabled={!appid} onClick={() => void auto()}>⚙️ {t("autoCfg")}</GButton>
          {configured && <GButton wide onClick={() => { void restartGame().then((ok) => { if (!ok) notify("cfgFail"); }); }}>🔄 {t("restartGame")}</GButton>}
          <GButton on wide onClick={() => void recheck()}>✅ {t("reDone")}</GButton>
          <GButton wide onClick={run}>⏭ {t("noFps")}</GButton>
        </>}
      </Skin>
    </ModalRoot>
  );
}

/** Pergunta o problema e o FPS visto, depois mede 20 s e envia à IA. */
export const openPerformance = async () => {
  const game = runningGame();
  const device = await deviceName();
  showModal(<PerformanceModal game={game} device={device} />);
};

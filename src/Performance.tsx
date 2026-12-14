import { ModalRoot, showModal } from "@decky/ui";
import { useEffect, useState } from "react";
import { mangoStatus } from "./api";
import { t } from "./i18n";
import { loadAnswers, Row } from "./Questionnaire";
import { GButton, Skin } from "./ui";
import { analyzePerformance, deviceName, runningGame, useChat } from "./useChat";

function PerformanceModal({ game, device, closeModal }: { game: string; device: string; closeModal?: () => void }) {
  const [sym, setSym] = useState("5");
  const [seen, setSeen] = useState(0);
  const { pending } = useChat();
  const [mango, setMango] = useState<{ found: boolean; cmd: string } | null>(null);
  useEffect(() => { void mangoStatus().then(setMango).catch(() => setMango(null)); }, []);
  const a = loadAnswers();
  const summary = `${a.res} · ${a.fps} fps${a.fg ? ` · ${t("fg")}` : ""}${a.fsr ? " · FSR 4 mod" : ""} · ${t(`p_${a.prio}`)}`;
  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin>
        <b className="px-title">📊 {t("q6")}</b>
        <div className="px-hint">{game} · {device}</div>
        <div className="px-hint">{summary}</div>
        <Row label={t("rSym")} value={sym} onPick={setSym} cols="g3"
          options={[["1", t("sym1")], ["2", t("sym2")], ["3", t("sym3")], ["4", t("sym4")], ["5", t("sym5")]]} />
        <Row label={t("rSeen")} value={seen} onPick={setSeen} cols="g3"
          options={[[0, t("unk")], [30, "30"], [40, "40"], [60, "60"], [120, "120"]]} />
        {mango && <div className="px-hint px-cl-log">{mango.found ? t("mangoOk") : `${t("mangoMiss")}\n${mango.cmd}`}</div>}
        <div className="px-hint">{t("perfInfo")}</div>
        <div className="px-qz-row">
          <GButton on disabled={!!pending} onClick={() => { closeModal?.(); void analyzePerformance(sym, seen, a); }}>{t("startPerf")}</GButton>
        </div>
      </Skin>
    </ModalRoot>
  );
}

/** Pergunta o problema e o FPS visto, depois mede 20 s e envia ao Gemini. */
export const openPerformance = async () => {
  const game = runningGame();
  const device = await deviceName();
  showModal(<PerformanceModal game={game} device={device} />);
};

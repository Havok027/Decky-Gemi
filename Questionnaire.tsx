import { Focusable, ModalRoot, showModal } from "@decky/ui";
import { useState } from "react";
import { t } from "./i18n";
import { type Answers, DEFAULT_ANSWERS } from "./types";
import { GButton, Skin } from "./ui";
import { askSettings, deviceName, runningGame, useChat } from "./useChat";

const KEY = "decky-sage-answers";
const OLD_KEY = "decky-gemi-answers";
const horizontal = { "flow-children": "horizontal" } as any;

/** Últimas respostas (ou o padrão na primeira vez). */
export const loadAnswers = (): Answers => {
  try {
    return { ...DEFAULT_ANSWERS, ...JSON.parse(localStorage.getItem(KEY) ?? localStorage.getItem(OLD_KEY) ?? "{}") };
  } catch {
    return DEFAULT_ANSWERS;
  }
};

const saveAnswers = (a: Answers) => {
  try { localStorage.setItem(KEY, JSON.stringify(a)); } catch { /* sem armazenamento */ }
};

export function Row<T extends string | number | boolean>({ label, value, options, onPick, cols }:
  { label: string; value: T; options: Array<[T, string]>; onPick: (v: T) => void; cols?: "g2" | "g3" }) {
  return (
    <div className="px-qz-row">
      <div className="px-label">{label}</div>
      <Focusable className={`px-btnrow${cols ? ` ${cols}` : ""}`} {...horizontal}>
        {options.map(([v, text]) => (
          <GButton key={String(v)} on={v === value} onClick={() => onPick(v)}>{v === value ? "● " : ""}{text}</GButton>
        ))}
      </Focusable>
    </div>
  );
}

function QuestionnaireModal({ game, device, closeModal }: { game: string; device: string; closeModal?: () => void }) {
  const [a, setA] = useState<Answers>(loadAnswers);
  const { pending } = useChat();
  const yesNo: Array<[boolean, string]> = [[true, t("yes")], [false, t("no")]];
  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin>
        <b className="px-title">⚙️ {t("q5")}</b>
        <div className="px-hint">{game} · {device}</div>
        <Row label={t("rRes")} value={a.res} onPick={(res) => setA({ ...a, res })}
          options={[["720p", "720p"], ["800p", "800p"], ["1200p", "1200p"]]} />
        <Row label={t("rFps")} value={a.fps} onPick={(fps) => setA({ ...a, fps })}
          options={[[30, "30"], [40, "40"], [60, "60"], [120, "120"]]} />
        <Row label={t("rFg")} value={a.fg} onPick={(fg) => setA({ ...a, fg })} options={yesNo} />
        <Row label={t("rFsr")} value={a.fsr} onPick={(fsr) => setA({ ...a, fsr })} options={yesNo} />
        <Row label={t("rPrio")} value={a.prio} onPick={(prio) => setA({ ...a, prio })}
          options={[["bat", t("p_bat")], ["bal", t("p_bal")], ["perf", t("p_perf")]]} />
        <div className="px-qz-row">
          <GButton on disabled={!!pending} onClick={() => { saveAnswers(a); closeModal?.(); void askSettings(a); }}>{t("send")}</GButton>
        </div>
      </Skin>
    </ModalRoot>
  );
}

/** Abre o questionário com as últimas respostas já marcadas. */
export const openQuestionnaire = async () => {
  const game = runningGame();
  const device = await deviceName();
  showModal(<QuestionnaireModal game={game} device={device} />);
};

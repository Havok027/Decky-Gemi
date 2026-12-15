import { Focusable, ModalRoot, showModal } from "@decky/ui";
import { useState } from "react";
import { t } from "./i18n";
import { type Answers, DEFAULT_ANSWERS } from "./types";
import { GButton, Skin } from "./ui";
import { askSettings, deviceName, runningAppId, runningGame, useChat } from "./useChat";

const horizontal = { "flow-children": "horizontal" } as any;

const BY_GAME = "decky-sage-answers-game";
const byGame = (): Record<string, Answers> => {
  try { return JSON.parse(localStorage.getItem(BY_GAME) ?? "{}"); } catch { return {}; }
};

/** Respostas salvas para ESTE jogo; null se o usuário nunca configurou (não se presume FSR, framegen etc.). */
export const savedAnswers = (appid: string): Answers | null => {
  const found = byGame()[appid];
  return found ? { ...DEFAULT_ANSWERS, ...found, up: found.up ?? (found.fsr ? "fsr4" : "none") } : null;
};

/** Respostas deste jogo ou, na primeira vez, o padrão. */
export const loadAnswers = (appid = ""): Answers => savedAnswers(appid) ?? DEFAULT_ANSWERS;

export const saveAnswers = (a: Answers, appid: string) => {
  try { localStorage.setItem(BY_GAME, JSON.stringify({ ...byGame(), [appid]: a })); } catch { /* sem armazenamento */ }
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
  const [a, setA] = useState<Answers>(() => loadAnswers(runningAppId()));
  const [step, setStep] = useState<"form" | "shot">("form");
  const { pending } = useChat();
  const yesNo: Array<[boolean, string]> = [[true, t("yes")], [false, t("no")]];
  const send = (withShot: boolean) => { closeModal?.(); void askSettings(a, withShot); };
  if (step === "shot") {
    return (
      <ModalRoot closeModal={closeModal} onCancel={() => setStep("form")}>
        <Skin>
          <b className="px-title">📷 {t("shotAsk")}</b>
          <div className="px-hint">{t("shotInfo")}</div>
          <GButton on wide disabled={!!pending} onClick={() => send(true)}>📷 {t("shotYes")}</GButton>
          <GButton wide disabled={!!pending} onClick={() => send(false)}>{t("shotNo")}</GButton>
          <GButton wide onClick={() => setStep("form")}>{t("back")}</GButton>
        </Skin>
      </ModalRoot>
    );
  }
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
        <Row label={t("rFsr")} value={a.fsr} onPick={(fsr) => setA({ ...a, fsr, up: fsr ? "fsr4" : "none" })} options={yesNo} />
        <Row label={t("rPrio")} value={a.prio} onPick={(prio) => setA({ ...a, prio })}
          options={[["bat", t("p_bat")], ["bal", t("p_bal")], ["perf", t("p_perf")]]} />
        <div className="px-qz-row">
          <GButton on disabled={!!pending} onClick={() => { saveAnswers(a, runningAppId()); setStep("shot"); }}>{t("send")}</GButton>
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

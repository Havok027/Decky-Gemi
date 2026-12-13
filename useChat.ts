import { addEventListener, toaster } from "@decky/api";
import { Router } from "@decky/ui";
import { useEffect, useState } from "react";
import { ask, clearHistory, dropAudio, getState, startAudio, stopAudio } from "./api";
import { t } from "./i18n";
import type { Msg } from "./types";

/** Estado único do chat, compartilhado entre o menu rápido e a tela cheia. */
let state = { messages: [] as Msg[], pending: "", draft: "", useGame: true, recording: false, audio: 0 };
const subscribers = new Set<() => void>();
const update = (patch: Partial<typeof state>) => {
  state = { ...state, ...patch };
  subscribers.forEach((notify) => notify());
};

export const notify = (key: string) => toaster.toast({ title: t("app"), body: t(key) });
export const runningGame = (): string => Router.MainRunningApp?.display_name ?? "";
export const setDraft = (draft: string) => update({ draft });
export const toggleGame = () => update({ useGame: !state.useGame });

/** Sincroniza com o histórico salvo no backend. */
export const loadChat = async () => {
  const saved = await getState();
  if (!state.pending) update({ messages: saved.history });
  return saved;
};

let switching = false;

const finishAudio = async () => {
  const seconds = await stopAudio();
  update({ recording: false, audio: seconds });
  if (!seconds) notify("SHORT");
};

/** Começa ou encerra a gravação; o áudio só é enviado no botão Enviar. */
export const toggleAudio = async () => {
  if (switching || state.pending) return;
  switching = true;
  try {
    if (state.recording) await finishAudio();
    else {
      update({ audio: 0 });
      const error = await startAudio();
      if (error) notify(error);
      else update({ recording: true });
    }
  } catch {
    update({ recording: false });
    notify("MIC");
  } finally {
    switching = false;
  }
};

export const cancelAudio = async () => {
  update({ recording: false, audio: 0 });
  await dropAudio().catch(() => notify("ERR"));
};

export const stopIfRecording = async () => {
  if (state.recording) await cancelAudio();
};

// O backend avisa com -1 quando a gravação chega ao limite.
addEventListener("gemi_audio_level", (level: number) => {
  if (level < 0 && state.recording) void toggleAudio();
});

export const sendChat = async () => {
  if (state.recording) await toggleAudio();
  const question = state.draft.trim();
  const audio = state.audio > 0;
  if ((!question && !audio) || state.pending) return;
  update({ pending: question || "🎤" });
  try {
    const r = await ask(question, state.useGame ? runningGame() : "", audio);
    if (r.error) return void notify(r.error);
    update({
      messages: [...state.messages, { role: "user", text: audio ? `🎤 ${question}`.trim() : question }, { role: "model", text: r.text ?? "", sources: r.sources }],
      draft: "",
      audio: 0,
    });
    if (r.notice) notify(r.notice);
  } catch {
    notify("ERR");
  } finally {
    update({ pending: "" });
  }
};

export const clearChat = async () => {
  if (state.pending) return;
  await clearHistory();
  update({ messages: [] });
};

export function useChat() {
  const [, setTick] = useState(0);
  useEffect(() => {
    const refresh = () => setTick((n) => n + 1);
    subscribers.add(refresh);
    refresh();
    return () => void subscribers.delete(refresh);
  }, []);
  return state;
}

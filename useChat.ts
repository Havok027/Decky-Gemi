import { addEventListener, removeEventListener, toaster } from "@decky/api";
import { Router } from "@decky/ui";
import { useEffect, useState } from "react";
import { ask, clearHistory, discardShot, dropAudio, getState, playAudio, startAudio, stopAudio, takeShot } from "./api";
import { t } from "./i18n";
import type { Msg } from "./types";

/** Estado único do chat, compartilhado entre o menu rápido e a tela cheia. */
let state = { messages: [] as Msg[], pending: "", draft: "", useGame: true, recording: false, audio: 0, shot: false, shooting: false };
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
  update({ recording: false, audio: Math.max(0, seconds) });
  if (seconds <= 0) notify(seconds < 0 ? "SILENT" : "SHORT");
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
      if (error) toaster.toast({ title: t("MIC"), body: error.split("|")[1] ?? "" });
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

/** Tira o print ou remove o que está anexado. */
export const toggleShot = async () => {
  if (state.shooting || state.pending) return;
  update({ shooting: true });
  try {
    if (state.shot) {
      await discardShot();
      update({ shot: false });
    } else {
      const ok = await takeShot();
      update({ shot: ok });
      if (!ok) notify("SHOT");
    }
  } catch {
    notify("SHOT");
  } finally {
    update({ shooting: false });
  }
};

// O backend avisa com -1 quando a gravação chega ao limite.
const onLimit = (level: number) => {
  if (level < 0 && state.recording) void toggleAudio();
};
addEventListener("gemi_audio_level", onLimit);

/** Chamado quando o plugin é descarregado. */
export const disposeChat = () => {
  removeEventListener("gemi_audio_level", onLimit);
  void dropAudio().catch(() => {});
  void discardShot().catch(() => {});
};

/** Toca um áudio enviado (ou o anexado, com 0). */
export const listen = async (key: number) => {
  const ok = await playAudio(key).catch(() => false);
  if (!ok) notify("PLAY");
};

export const sendChat = async () => {
  if (state.recording) await toggleAudio();
  const question = state.draft.trim();
  const audio = state.audio > 0;
  const shot = state.shot;
  if ((!question && !audio && !shot) || state.pending || state.shooting) return;
  update({ pending: question || (audio ? "🎤" : "📷") });
  try {
    const r = await ask(question, state.useGame ? runningGame() : "", audio, shot);
    if (r.error) return void notify(r.error);
    update({
      messages: [...state.messages, { role: "user", text: `${shot ? "📷 " : ""}${audio ? "🎤 " : ""}${question}`.trim(), clip: r.clip }, { role: "model", text: r.text ?? "", sources: r.sources }],
      draft: "",
      audio: 0,
      shot: false,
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
  update({ messages: [], audio: 0, shot: false, recording: false });
  await Promise.all([discardShot(), dropAudio()].map((p) => p.catch(() => {})));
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

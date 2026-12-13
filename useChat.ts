import { addEventListener, removeEventListener, toaster } from "@decky/api";
import { Router } from "@decky/ui";
import { useEffect, useState } from "react";
import { ask, clearHistory, discardShot, dropAudio, getState, playAudio, shotPreview, startAudio, stopAudio, takeShot } from "./api";
import { t } from "./i18n";
import type { Msg } from "./types";

/** Estado único do chat, compartilhado entre o menu rápido e a tela cheia. */
let state = { messages: [] as Msg[], pending: "", draft: "", useGame: true, recording: false, audio: 0, shot: false, shooting: false, thumb: "", pendingThumb: "", game: "" };
const subscribers = new Set<() => void>();
const update = (patch: Partial<typeof state>) => {
  state = { ...state, ...patch };
  subscribers.forEach((notify) => notify());
};

export const notify = (key: string) => toaster.toast({ title: t("app"), body: t(key) });
export const runningGame = (): string => Router.MainRunningApp?.display_name ?? "";
export const setDraft = (draft: string) => update({ draft });
let poller: ReturnType<typeof setInterval> | undefined;
const pollGame = () => {
  const game = runningGame();
  if (game !== state.game) update({ game });
};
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

/** Reduz o print para uma miniatura JPEG pequena (preview e bolha do chat). */
const makeThumb = async (): Promise<string> => {
  try {
    const png = await shotPreview();
    if (!png) return "";
    const img = new Image();
    await new Promise<void>((done, fail) => {
      img.onload = () => done();
      img.onerror = () => fail();
      img.src = `data:image/png;base64,${png}`;
    });
    const w = 192;
    const h = Math.max(1, Math.round((img.height / img.width) * w));
    const canvas = document.createElement("canvas");
    canvas.width = w;
    canvas.height = h;
    canvas.getContext("2d")?.drawImage(img, 0, 0, w, h);
    return canvas.toDataURL("image/jpeg", 0.6);
  } catch {
    return ""; // sem miniatura, o anexo continua valendo (ícone de câmera)
  }
};

/** Captura e anexa o print; false se falhar. */
const attachShot = async (): Promise<boolean> => {
  update({ shooting: true });
  try {
    const ok = await takeShot();
    if (!ok) {
      notify("SHOT");
      return false;
    }
    update({ shot: true, thumb: await makeThumb() });
    return true;
  } catch {
    notify("SHOT");
    return false;
  } finally {
    update({ shooting: false });
  }
};

/** Remove o anexo e apaga o arquivo do disco. */
export const removeShot = async () => {
  if (state.pending) return;
  update({ shot: false, thumb: "" });
  await discardShot().catch(() => {});
};

/** Print manual: neutro em repouso; ativo anexa 1 print à próxima mensagem (texto ou áudio). */
export const toggleShot = async () => {
  if (state.shooting || state.pending) return;
  if (state.shot) await removeShot();
  else await attachShot();
};

// O backend avisa com -1 quando a gravação chega ao limite.
const onLimit = (level: number) => {
  if (level < 0 && state.recording) void toggleAudio();
};
addEventListener("gemi_audio_level", onLimit);

/** Chamado quando o plugin é descarregado. */
export const disposeChat = () => {
  if (poller) clearInterval(poller);
  poller = undefined;
  removeEventListener("gemi_audio_level", onLimit);
  void dropAudio().catch(() => {});
  void discardShot().catch(() => {});
};

/** Toca um áudio enviado (ou o anexado, com 0). */
export const listen = async (key: number) => {
  const ok = await playAudio(key).catch(() => false);
  if (!ok) notify("PLAY");
};

/** Envia a mensagem com o que estiver anexado; true se o Gemini respondeu. */
const submit = async (question: string, audio: boolean, shot: boolean, thumb: string): Promise<boolean> => {
  update({ pending: question || (audio ? "🎤" : "📷"), pendingThumb: shot ? thumb : "" });
  try {
    const r = await ask(question, state.useGame ? state.game : "", audio, shot, shot ? thumb : "");
    if (r.error) {
      notify(r.error);
      return false;
    }
    update({
      messages: [...state.messages,
        { role: "user", text: `${shot ? "📷 " : ""}${audio ? "🎤 " : ""}${question}`.trim(), clip: r.clip, thumb: shot && thumb ? thumb : undefined },
        { role: "model", text: r.text ?? "", sources: r.sources }],
      audio: audio ? 0 : state.audio,
      shot: shot ? false : state.shot,
      thumb: shot ? "" : state.thumb,
    });
    if (r.notice) notify(r.notice);
    return true;
  } catch {
    notify("ERR");
    return false;
  } finally {
    update({ pending: "", pendingThumb: "" });
  }
};

export const sendChat = async () => {
  if (state.recording) await toggleAudio();
  const question = state.draft.trim();
  const audio = state.audio > 0;
  if ((!question && !audio && !state.shot) || state.pending || state.shooting) return;
  if (await submit(question, audio, state.shot, state.thumb)) update({ draft: "" });
};

/** Atalho de jogo: captura o print sozinho e envia a pergunta junto. */
export const quickAsk = async (question: string) => {
  if (state.pending || state.shooting || state.recording) return;
  if (!state.shot) await attachShot(); // se falhar, a pergunta segue sem print
  await submit(question, false, state.shot, state.thumb);
};

export const clearChat = async () => {
  if (state.pending) return;
  await clearHistory();
  update({ messages: [], audio: 0, shot: false, thumb: "", recording: false });
  await Promise.all([discardShot(), dropAudio()].map((p) => p.catch(() => {})));
};

export function useChat() {
  const [, setTick] = useState(0);
  useEffect(() => {
    const refresh = () => setTick((n) => n + 1);
    subscribers.add(refresh);
    if (!poller) {
      pollGame();
      poller = setInterval(pollGame, 2000);
    }
    refresh();
    return () => {
      subscribers.delete(refresh);
      if (!subscribers.size && poller) {
        clearInterval(poller);
        poller = undefined;
      }
    };
  }, []);
  return state;
}

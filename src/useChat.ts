import { toaster } from "@decky/api";
import { Router } from "@decky/ui";
import { useEffect, useState } from "react";
import { ask, clearHistory, getState } from "./api";
import { t } from "./i18n";
import type { Msg } from "./types";

/** Estado único do chat, compartilhado entre o menu rápido e a tela cheia. */
let state = { messages: [] as Msg[], pending: "", draft: "", useGame: true };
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

export const sendChat = async () => {
  const question = state.draft.trim();
  if (!question || state.pending) return;
  update({ pending: question });
  try {
    const r = await ask(question, state.useGame ? runningGame() : "");
    if (r.error) return void notify(r.error);
    update({
      messages: [...state.messages, { role: "user", text: question }, { role: "model", text: r.text ?? "", sources: r.sources }],
      draft: "",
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

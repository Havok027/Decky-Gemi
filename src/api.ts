import { callable } from "@decky/api";
import type { Msg, Source } from "./types";

export const getState = callable<[], { has_key: boolean; search: boolean; history: Msg[] }>("get_state");
export const setSearch = callable<[on: boolean], void>("set_search");
export const importKey = callable<[path: string], boolean>("import_key");
export const clearHistory = callable<[], void>("clear_history");
export const ask = callable<[question: string], { text?: string; sources?: Source[]; error?: string }>("ask");

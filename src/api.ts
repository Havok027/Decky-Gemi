import { callable } from "@decky/api";
import type { Msg, Source } from "./types";

export const getState = callable<[], { has_key: boolean; search: boolean; model: string; history: Msg[] }>("get_state");
export const setSearch = callable<[on: boolean], void>("set_search");
export const importKey = callable<[path: string], boolean>("import_key");
export const clearHistory = callable<[], void>("clear_history");
export const ask = callable<[question: string, game: string], { text?: string; sources?: Source[]; error?: string; notice?: string }>("ask");
export const setKey = callable<[key: string], boolean>("set_key");
export const setModel = callable<[model: string], void>("set_model");
export const testKey = callable<[], string>("test_key");

import { callable } from "@decky/api";
import type { Msg, Source } from "./types";

export const getState = callable<[], { has_key: boolean; search: boolean; model: string; history: Msg[] }>("get_state");
export const setSearch = callable<[on: boolean], void>("set_search");
export const importKey = callable<[path: string], boolean>("import_key");
export const clearHistory = callable<[], void>("clear_history");
export const ask = callable<[question: string, game: string, audio: boolean, shot: boolean, thumb: string, photo: string], { text?: string; sources?: Source[]; error?: string; notice?: string; clip?: number }>("ask");
export const setKey = callable<[key: string], boolean>("set_key");
export const setModel = callable<[model: string], void>("set_model");
export const testKey = callable<[], string>("test_key");
export const startAudio = callable<[], string>("start_audio");
export const stopAudio = callable<[], number>("stop_audio");
export const dropAudio = callable<[], void>("cancel_audio");
export const takeShot = callable<[], boolean>("take_shot");
export const discardShot = callable<[], void>("discard_shot");
export const playAudio = callable<[key: number], boolean>("play_audio");
export const shotPreview = callable<[], string>("shot_preview");

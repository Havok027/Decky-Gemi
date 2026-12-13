export const ROUTE = "/decky-gemi/main";

export interface Source { title: string; url: string }
export interface Msg { role: "user" | "model"; text: string; sources?: Source[]; clip?: number; thumb?: string }

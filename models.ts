/** "gemini-3.8-flash" -> "Gemini 3.8 Flash" */
export const pretty = (id: string): string =>
  id.includes("/") ? id.split("/").pop()!.replace(":free", "") : id.replace(/-(\d+)-(\d+)$/, "-$1.$2").split("-").map((p) => (p ? p[0].toUpperCase() + p.slice(1) : p)).join(" ");

/** Categoria: melhores para jogos primeiro, depois leves e antigos. */
export const marker = (group: string): string => (group === "best" ? "⭐" : group === "fast" ? "⚡" : group === "auto" ? "🎲" : group === "text" ? "📝" : "🕘");

export const modelLabel = (id: string, group: string): string => `${marker(group)} ${pretty(id)}`;

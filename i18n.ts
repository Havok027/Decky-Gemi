type Dict = Record<string, string>;

const PT: Dict = { app: "Decky-Gemi", open: "Abrir página", close: "Fechar", back: "Voltar", sign: "by Havok027", ask: "Pergunte algo", search: "Busca Google", send: "Enviar", wait: "Pesquisando…", sources: "Fontes", on: "ligada", off: "desligada", key: "Importar chave (.ini)", keyok: "Chave importada", clear: "Limpar histórico", empty: "Faça sua primeira pesquisa.", you: "Você", NO_KEY: "Informe a chave da API em Configurações.", BAD_KEY: "Chave inválida.", QUOTA: "Cota esgotada. Tente mais tarde ou desligue a busca.", MODEL: "Modelo indisponível.", NET: "Sem conexão com o Gemini.", EMPTY: "O Gemini não retornou texto.", ERR: "Erro na API.", settings: "Configurações", apikey: "Chave da API", save: "Salvar", model: "Modelo", cleared: "Histórico limpo", help: "Como obter a chave (grátis):\n1. Toque em Obter chave e entre com sua conta Google.\n2. Toque em Create API key.\n3. Copie a chave.\n4. Volte aqui e cole no campo abaixo.", getkey: "Obter chave", keyhint: "Sem chave? Toque em Chave da API para ver como obter." };
const EN: Dict = { app: "Decky-Gemi", open: "Open page", close: "Close", back: "Back", sign: "by Havok027", ask: "Ask something", search: "Google Search", send: "Send", wait: "Searching…", sources: "Sources", on: "on", off: "off", key: "Import key (.ini)", keyok: "Key imported", clear: "Clear history", empty: "Run your first search.", you: "You", NO_KEY: "Add your API key in Settings.", BAD_KEY: "Invalid key.", QUOTA: "Quota exceeded. Retry later or turn search off.", MODEL: "Model unavailable.", NET: "Cannot reach Gemini.", EMPTY: "Gemini returned no text.", ERR: "API error.", settings: "Settings", apikey: "API key", save: "Save", model: "Model", cleared: "History cleared", help: "How to get a key (free):\n1. Tap Get key and sign in with your Google account.\n2. Tap Create API key.\n3. Copy the key.\n4. Come back and paste it in the field below.", getkey: "Get key", keyhint: "No key? Tap API key to see how to get one." };
const ES: Dict = { app: "Decky-Gemi", open: "Abrir página", close: "Cerrar", back: "Volver", sign: "by Havok027", ask: "Pregunta algo", search: "Búsqueda Google", send: "Enviar", wait: "Buscando…", sources: "Fuentes", on: "activada", off: "desactivada", key: "Importar clave (.ini)", keyok: "Clave importada", clear: "Borrar historial", empty: "Haz tu primera búsqueda.", you: "Tú", NO_KEY: "Añade tu clave de API en Configuración.", BAD_KEY: "Clave no válida.", QUOTA: "Cuota agotada. Reintenta o desactiva la búsqueda.", MODEL: "Modelo no disponible.", NET: "Sin conexión con Gemini.", EMPTY: "Gemini no devolvió texto.", ERR: "Error de la API.", settings: "Configuración", apikey: "Clave de API", save: "Guardar", model: "Modelo", cleared: "Historial borrado", help: "Cómo obtener la clave (gratis):\n1. Toca Obtener clave e inicia sesión con tu cuenta Google.\n2. Toca Create API key.\n3. Copia la clave.\n4. Vuelve aquí y pégala en el campo de abajo.", getkey: "Obtener clave", keyhint: "¿Sin clave? Toca Clave de API para saber cómo obtenerla." };

const TABLES: Record<string, Dict> = { pt: PT, en: EN, es: ES };

/** Idioma do cliente Steam; PT como padrão. Trocar por uma configuração salva, se houver. */
export const lang = (): string => {
  const l = (navigator.language || "pt").slice(0, 2).toLowerCase();
  return TABLES[l] ? l : "pt";
};

export const t = (key: string, vars: Record<string, string | number> = {}): string => {
  let s = TABLES[lang()][key] ?? PT[key] ?? key;
  for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
  return s;
};

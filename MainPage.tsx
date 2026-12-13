import { toaster } from "@decky/api";
import { Focusable, Navigation, Router, TextField } from "@decky/ui";
import { useEffect, useState } from "react";
import { ask, getState } from "./api";
import { t } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import type { Msg } from "./types";
import { GButton } from "./ui";

const toast = (body: string) => toaster.toast({ title: t("app"), body });
const row = { "flow-children": "horizontal" } as any;

export default function MainPage() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [useGame, setUseGame] = useState(true);
  const running: string = Router.MainRunningApp?.display_name ?? "";
  const game = useGame ? running : "";

  useEffect(() => {
    getState()
      .then((s) => {
        setMessages(s.history);
        if (!s.has_key) toast(t("NO_KEY"));
      })
      .catch(() => toast(t("ERR")));
  }, []);

  const send = async () => {
    const question = text.trim();
    if (!question || busy) return;
    setBusy(true);
    try {
      const r = await ask(question, game);
      if (r.error) {
        toast(t(r.error));
      } else {
        setMessages((m) => [...m, { role: "user", text: question }, { role: "model", text: r.text ?? "", sources: r.sources }]);
        setText("");
      }
    } catch {
      toast(t("ERR"));
    } finally {
      setBusy(false);
    }
  };

  const google = () => {
    const query = [game, text.trim()].filter(Boolean).join(" ");
    Navigation.NavigateToExternalWeb(`https://www.google.com/search?q=${encodeURIComponent(query)}`);
  };

  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <Focusable className="px-row" {...row}>
        <b className="px-title">{t("app")}</b>
        {!!running && (
          <GButton on={useGame} onClick={() => setUseGame(!useGame)}>
            {t("game")}: {useGame ? running : t("off")}
          </GButton>
        )}
      </Focusable>

      <Focusable style={{ flex: 1, minHeight: 0, overflowY: "auto", display: "flex", flexDirection: "column", gap: 8, padding: 4 }}>
        {!messages.length && <div className="px-hint">{t("empty")}</div>}
        {messages.map((m, i) => (
          <Focusable key={i} className="px-panel px-focusable" style={{ flexShrink: 0 }} onActivate={() => {}}>
            <div className="px-label">{m.role === "user" ? t("you") : "Gemini"}</div>
            <div style={{ whiteSpace: "pre-wrap", fontSize: 13 }}>{m.text}</div>
            {!!m.sources?.length && (
              <Focusable className="px-row" style={{ marginTop: 8 }} {...row}>
                <span>{t("sources")}:</span>
                {m.sources.map((s) => (
                  <GButton key={s.url} onClick={() => Navigation.NavigateToExternalWeb(s.url)}>{s.title}</GButton>
                ))}
              </Focusable>
            )}
          </Focusable>
        ))}
        {busy && <div className="px-hint">{t("wait")}</div>}
      </Focusable>

      <Focusable className="px-row" style={{ flexWrap: "nowrap", paddingBottom: 18 }} {...row}>
        <div style={{ flex: 1 }}>
          <TextField
            label={t("ask")}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") void send(); }}
          />
        </div>
        <GButton on disabled={busy || !text.trim()} onClick={() => void send()}>{t("send")}</GButton>
        <GButton disabled={!text.trim()} onClick={google}>{t("google")}</GButton>
      </Focusable>
      <Signature />
    </Focusable>
  );
}

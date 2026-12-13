import { Focusable, Navigation, TextField } from "@decky/ui";
import { useEffect } from "react";
import AudioStatus from "./AudioStatus";
import Waveform from "./Waveform";
import { t } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import Shortcuts from "./Shortcuts";
import { GButton, ShotChip } from "./ui";
import { listen, loadChat, notify, runningGame, sendChat, setDraft, stopIfRecording, toggleAudio, toggleGame, toggleShot, useChat } from "./useChat";

const row = { "flow-children": "horizontal" } as any;

export default function MainPage() {
  const { messages, pending, draft: text, useGame, recording, audio, shot, shooting, thumb } = useChat();
  const busy = !!pending;
  const running = runningGame();
  const game = useGame ? running : "";
  const send = () => sendChat();

  useEffect(() => {
    loadChat()
      .then((s) => { if (!s.has_key) notify("NO_KEY"); })
      .catch(() => notify("ERR"));
  }, []);

  useEffect(() => () => void stopIfRecording(), []);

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
          <GButton on={useGame} onClick={toggleGame}>
            {t("game")}: {useGame ? running : t("off")}
          </GButton>
        )}
      </Focusable>

      <Focusable style={{ flex: 1, minHeight: 0, overflowY: "auto", display: "flex", flexDirection: "column", gap: 8, padding: 4 }}>
        {!messages.length && !busy && (game ? <Shortcuts game={game} /> : <div className="px-hint">{t("empty")}</div>)}
        {messages.map((m, i) => (
          <Focusable key={i} className="px-panel px-focusable" style={{ flexShrink: 0 }} onActivate={() => {}}>
            <div className="px-label">{m.role === "user" ? t("you") : "Gemini"}</div>
            {!!m.thumb && <img className="px-msg-thumb" src={m.thumb} alt="" />}
            <div style={{ whiteSpace: "pre-wrap", fontSize: 13 }}>{m.text}</div>
            {!!m.clip && <GButton onClick={() => void listen(m.clip!)}>▶ {t("listen")}</GButton>}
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

      <AudioStatus />

      <Focusable className="px-row" style={{ flexWrap: "nowrap", paddingBottom: 18 }} {...row}>
        {recording ? <div style={{ flex: 1, minWidth: 0 }}><Waveform /></div> : (
          <div className="px-input" style={{ flex: 1, display: "flex", alignItems: "center", gap: 8 }}>
            {shot && <ShotChip thumb={thumb} />}
            <TextField
              label={shot ? t("shotMsg") : t("ask")}
              value={text}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") void send(); }}
            />
          </div>
        )}
        <GButton rec={recording} disabled={busy} onClick={() => void toggleAudio()}>{t(recording ? "stop" : "audio")}</GButton>
        <GButton ok={shot} disabled={busy || shooting} onClick={() => void toggleShot()}>{t("print")}</GButton>
        <GButton on disabled={busy || (!text.trim() && !recording && !audio && !shot)} onClick={() => void send()}>{t("send")}</GButton>
        <GButton disabled={!text.trim()} onClick={google}>{t("google")}</GButton>
      </Focusable>
      <Signature />
    </Focusable>
  );
}

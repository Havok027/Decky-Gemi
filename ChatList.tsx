import { Focusable, Navigation, showModal } from "@decky/ui";
import { useEffect, useRef } from "react";
import { FaRobot } from "react-icons/fa";
import { t } from "./i18n";
import type { Msg } from "./types";
import ModelPicker from "./ModelPicker";
import { pretty } from "./models";
import Shortcuts from "./Shortcuts";
import { GButton, MsgThumb } from "./ui";
import SettingsModal from "./SettingsModal";
import { chatKey, closeQuick, confirmSettings, copyText, listen, useChat } from "./useChat";

const systemText = (s: Msg["sys"]): string => {
  if (!s) return "";
  const swap = s.from === s.to ? ""
    : s.provider && s.provider !== "Gemini" ? t("took", { p: s.provider, model: pretty(s.to) })
    : t("switched", { from: pretty(s.from), to: pretty(s.to) });
  return [swap, s.nosearch ? t("nosearch") : ""].filter(Boolean).join(" ");
};

/** Balões do chat no menu rápido. O auto-scroll pausa se o usuário rolar para cima. */
export default function ChatList({ messages, pending, pendingThumb = "", game = "", quick = false }: { messages: Msg[]; pending: string; pendingThumb?: string; game?: string; quick?: boolean }) {
  const list = useRef<HTMLDivElement>(null);
  const stick = useRef(true);
  const { quota, exhausted, waitShot, shooting } = useChat();
  const waiting = !!waitShot && waitShot.chat === chatKey();

  useEffect(() => {
    if (pending || quick) stick.current = true;
    const el = list.current;
    if (el && stick.current) el.scrollTop = el.scrollHeight;
  }, [messages, pending, quick, quota, exhausted, waiting]);

  const bubble = (key: string | number, msg: Msg, copy = false) => msg.role === "system" ? (
    <div key={key} className="px-msg system">
      <div className="px-sys">{systemText(msg.sys)}</div>
    </div>
  ) : (
    <div key={key} className={`px-msg ${msg.role}`}>
      {msg.role === "model" && <FaRobot className="px-bot" />}
      <Focusable className="px-bubble px-focusable" onActivate={() => {}}>
        {!!msg.thumb && <MsgThumb thumb={msg.thumb} />}
        {msg.text}
        {copy && <GButton wide onClick={() => void copyText(msg.text)}>📋 {t("copy")}</GButton>}
        {!!msg.clip && <GButton wide onClick={() => void listen(msg.clip!)}>▶ {t("listen")}</GButton>}
        {msg.sources?.map((s) => (
          <GButton key={s.url} wide onClick={() => Navigation.NavigateToExternalWeb(s.url)}>{s.title}</GButton>
        ))}
      </Focusable>
    </div>
  );

  return (
    <div
      ref={list}
      className="px-list"
      onScroll={(e) => {
        const el = e.currentTarget;
        stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
      }}
    >
      <Focusable style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {!messages.length && !pending && !quick && !waiting && <div className="px-hint">{t("empty")}</div>}
        {messages.map((m, i) => bubble(i, m, m.role === "model"))}
        {!!pending && bubble("q", { role: "user", text: pending, thumb: pendingThumb || undefined })}
        {!!quota && !pending && <ModelPicker failed={quota} />}
        {!!exhausted && !pending && (
          <div className="px-msg system">
            <div className="px-sys">
              {t("exhausted", { who: exhausted })}
              <GButton wide onClick={() => showModal(<SettingsModal />)}>{t("settings")}</GButton>
            </div>
          </div>
        )}
        {waiting && !pending && (
          <div className="px-msg system">
            <div className="px-sys">
              {t("waitShot")}
              <GButton wide on disabled={shooting} onClick={() => void confirmSettings(true)}>📷 {t("okBtn")}</GButton>
              <GButton wide disabled={shooting} onClick={() => void confirmSettings(false)}>{t("noShot")}</GButton>
            </div>
          </div>
        )}
        {quick && !!game && <Shortcuts game={game} disabled={!!pending} onPick={closeQuick} />}
        {!!pending && bubble("w", { role: "model", text: t("wait") })}
      </Focusable>
    </div>
  );
}

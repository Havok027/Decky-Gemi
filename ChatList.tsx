import { Focusable, Navigation } from "@decky/ui";
import { useEffect, useRef } from "react";
import { FaRobot } from "react-icons/fa";
import { t } from "./i18n";
import type { Msg } from "./types";
import Shortcuts, { openShortcuts } from "./Shortcuts";
import { GButton, MsgThumb } from "./ui";
import { copyText, listen } from "./useChat";

/** Balões do chat no menu rápido. O auto-scroll pausa se o usuário rolar para cima. */
export default function ChatList({ messages, pending, pendingThumb = "", game = "" }: { messages: Msg[]; pending: string; pendingThumb?: string; game?: string }) {
  const list = useRef<HTMLDivElement>(null);
  const stick = useRef(true);

  useEffect(() => {
    if (pending) stick.current = true;
    const el = list.current;
    if (el && stick.current) el.scrollTop = el.scrollHeight;
  }, [messages, pending]);

  const bubble = (key: string | number, msg: Msg, copy = false) => (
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
        {!messages.length && !pending && (game ? <Shortcuts game={game} disabled={!!pending} /> : <div className="px-hint">{t("empty")}</div>)}
        {messages.map((m, i) => bubble(i, m, m.role === "model"))}
        {!!pending && bubble("q", { role: "user", text: pending, thumb: pendingThumb || undefined })}
        {!!game && !!messages.length && !pending && (
          <GButton wide onClick={() => openShortcuts(game)}>⚡ {t("shortcuts")}</GButton>
        )}
        {!!pending && bubble("w", { role: "model", text: t("wait") })}
      </Focusable>
    </div>
  );
}

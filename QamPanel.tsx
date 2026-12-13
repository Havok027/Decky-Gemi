import { useQuickAccessVisible } from "@decky/api";
import { Focusable, Navigation, TextField } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { FaCamera, FaCog, FaMicrophone, FaPaperPlane, FaSearch, FaTrash } from "react-icons/fa";
import ChatList from "./ChatList";
import { t } from "./i18n";
import Settings from "./Settings";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import { ROUTE } from "./types";
import { GButton } from "./ui";
import { clearChat, loadChat, notify, sendChat, setDraft, useChat } from "./useChat";

const horizontal = { "flow-children": "horizontal" } as any;
// Áudio e Print ainda não têm função no plugin: só avisam.
const soon = () => void notify("soon");

export default function QamPanel() {
  const { messages, pending, draft } = useChat();
  const [open, setOpen] = useState(false);
  const [height, setHeight] = useState(520);
  const root = useRef<HTMLDivElement>(null);
  const visible = useQuickAccessVisible();
  const canSend = !pending && !!draft.trim();

  useEffect(() => {
    if (!visible) return;
    void loadChat().catch(() => notify("ERR"));
    // Ocupa o que sobra do QAM; a janela certa é a do próprio elemento.
    const measure = () => {
      const el = root.current;
      const view = el?.ownerDocument.defaultView;
      if (!el || !view) return;
      const free = view.innerHeight - el.getBoundingClientRect().top - 44; // rodapé do Steam
      setHeight(Math.max(360, Math.floor(free)));
    };
    const timer = setTimeout(measure, 350); // espera a animação de abertura
    return () => clearTimeout(timer);
  }, [visible]);

  return (
    <div ref={root} className="px-glass-scope px-qam px-chat" style={{ height }}>
      <style>{CSS_ALL}</style>
      {open ? <div className="px-list"><Settings /></div> : <ChatList messages={messages} pending={pending} />}

      <Focusable className="px-controls">
        <div className="px-input">
          <TextField
            {...({ placeholder: t("msg") } as any)}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") void sendChat(); }}
          />
          <span className="px-input-icons">
            <FaMicrophone onClick={soon} />
            <FaPaperPlane onClick={() => void sendChat()} />
          </span>
        </div>
        <GButton icon={<FaSearch />} onClick={() => Navigation.Navigate(ROUTE)}>{t("open")}</GButton>
        <Focusable style={{ display: "grid", gridTemplateColumns: "minmax(0,5fr) minmax(0,3fr)", gap: 6 }} {...horizontal}>
          <GButton icon={<FaCog />} on={open} onClick={() => setOpen(!open)}>{t("settings")} {open ? "▲" : "▼"}</GButton>
          <GButton icon={<FaTrash />} disabled={!!pending} onClick={() => void clearChat()}>{t("trash")}</GButton>
        </Focusable>
        <Focusable className="px-btnrow g3" {...horizontal}>
          <GButton icon={<FaMicrophone />} onClick={soon}>{t("audio")}</GButton>
          <GButton icon={<FaCamera />} onClick={soon}>{t("print")}</GButton>
          <GButton icon={<FaPaperPlane />} disabled={!canSend} onClick={() => void sendChat()}>{t("send")}</GButton>
        </Focusable>
      </Focusable>
      <Signature className="px-sign" />
    </div>
  );
}

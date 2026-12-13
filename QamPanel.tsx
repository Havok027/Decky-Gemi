import { useQuickAccessVisible } from "@decky/api";
import { Focusable, Navigation, TextField } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { FaCamera, FaCog, FaMicrophone, FaPaperPlane, FaSearch, FaStop, FaTrash } from "react-icons/fa";
import AudioStatus from "./AudioStatus";
import ChatList from "./ChatList";
import { t } from "./i18n";
import Settings from "./Settings";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import { ROUTE } from "./types";
import { GButton } from "./ui";
import { cancelAudio, clearChat, stopIfRecording, loadChat, notify, sendChat, setDraft, toggleAudio, useChat } from "./useChat";

const horizontal = { "flow-children": "horizontal" } as any;
// Print ainda não tem função no plugin: só avisa.
const soon = () => void notify("soon");

export default function QamPanel() {
  const { messages, pending, draft, recording, audio } = useChat();
  const [open, setOpen] = useState(false);
  const [height, setHeight] = useState(520);
  const root = useRef<HTMLDivElement>(null);
  const visible = useQuickAccessVisible();
  const canSend = !pending && (!!draft.trim() || recording || audio > 0);

  // Fechar o menu ou sair da tela nunca deixa o microfone aberto.
  useEffect(() => {
    if (!recording) return;
    if (!visible) void cancelAudio();
  }, [visible, recording]);
  useEffect(() => () => void stopIfRecording(), []);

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
        <AudioStatus />
        <div className="px-input">
          <TextField
            {...({ placeholder: t("msg") } as any)}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") void sendChat(); }}
          />
          <span className="px-input-icons">
            <FaMicrophone onClick={() => void toggleAudio()} />
            <FaPaperPlane onClick={() => void sendChat()} />
          </span>
        </div>
        <GButton icon={<FaSearch />} onClick={() => Navigation.Navigate(ROUTE)}>{t("open")}</GButton>
        <Focusable style={{ display: "grid", gridTemplateColumns: "minmax(0,5fr) minmax(0,3fr)", gap: 6 }} {...horizontal}>
          <GButton icon={<FaCog />} on={open} onClick={() => setOpen(!open)}>{t("settings")} {open ? "▲" : "▼"}</GButton>
          <GButton icon={<FaTrash />} disabled={!!pending} onClick={() => void clearChat()}>{t("trash")}</GButton>
        </Focusable>
        <Focusable className="px-btnrow g3" {...horizontal}>
          <GButton
            icon={recording ? <FaStop /> : <FaMicrophone />}
            style={recording ? { boxShadow: "0 0 0 2px #ff5a6e" } : undefined}
            disabled={!!pending}
            onClick={() => void toggleAudio()}
          >
            {t(recording ? "stop" : "audio")}
          </GButton>
          <GButton icon={<FaCamera />} onClick={soon}>{t("print")}</GButton>
          <GButton icon={<FaPaperPlane />} disabled={!canSend} onClick={() => void sendChat()}>{t("send")}</GButton>
        </Focusable>
      </Focusable>
      <Signature className="px-sign" />
    </div>
  );
}

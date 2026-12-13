import { useQuickAccessVisible } from "@decky/api";
import { Focusable, Navigation, TextField } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { FaCamera, FaCog, FaMicrophone, FaPaperPlane, FaSearch, FaStop, FaTrash } from "react-icons/fa";
import AudioStatus from "./AudioStatus";
import Waveform from "./Waveform";
import ChatList from "./ChatList";
import { GameBadge, QuickToggle } from "./Shortcuts";
import { t } from "./i18n";
import Settings from "./Settings";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import { ROUTE } from "./types";
import { GButton, ShotChip } from "./ui";
import { cancelAudio, clearChat, stopIfRecording, loadChat, notify, sendChat, setDraft, setPanelVisible, stopAsk, toggleAudio, toggleShot, useChat } from "./useChat";

const horizontal = { "flow-children": "horizontal" } as any;

export default function QamPanel() {
  const { messages, pending, draft, recording, audio, shot, shooting, thumb, pendingThumb, game, useGame, quick } = useChat();
  const [open, setOpen] = useState(false);
  const [height, setHeight] = useState(520);
  const root = useRef<HTMLDivElement>(null);
  const chat = useRef<HTMLDivElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const [frozen, setFrozen] = useState(0);
  const visible = useQuickAccessVisible();
  useEffect(() => {
    setPanelVisible("qam", visible);
    return () => setPanelVisible("qam", false);
  }, [visible]);
  const canSend = !pending && (!!draft.trim() || recording || audio > 0 || shot);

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

  // A lista abre abaixo do botão; o chat mantém o tamanho e o menu passa a rolar.
  const toggleSettings = () => {
    setFrozen(chat.current?.clientHeight ?? 200);
    setOpen(!open);
    if (!open) setTimeout(() => panel.current?.scrollIntoView({ block: "nearest", behavior: "smooth" }), 100);
  };

  return (
    <div ref={root} className="px-glass-scope px-qam px-chat" style={open ? { overflow: "visible" } : { height }}>
      <style>{CSS_ALL}</style>
      {!!game && <GameBadge game={game} />}
      <div ref={chat} className="px-chatbox" style={open ? { height: frozen, flex: "none" } : undefined}>
        <ChatList messages={messages} pending={pending} pendingThumb={pendingThumb} game={useGame ? game : ""} quick={quick} />
      </div>
      {!!game && useGame && <QuickToggle />}

      <Focusable className="px-controls">
        <AudioStatus />
        <div className="px-composer">
          {recording ? <Waveform /> : (
            <div className={`px-input${shot ? " px-has-shot" : ""}`}>
              {shot && <ShotChip thumb={thumb} />}
              <TextField
                {...({ placeholder: t(shot ? "shotMsg" : "msg") } as any)}
                disabled={!!pending}
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") void sendChat(); }}
              />
            </div>
          )}
          <Focusable className="px-btnrow g3" {...horizontal}>
            <GButton icon={<FaMicrophone />} rec={recording} disabled={!!pending} onClick={() => void toggleAudio()}>
              {t(recording ? "stop" : "audio")}
            </GButton>
            <GButton icon={<FaCamera />} ok={shot} disabled={!!pending || shooting} onClick={() => void toggleShot()}>{t("print")}</GButton>
            {pending
              ? <GButton icon={<FaStop />} rec onClick={() => void stopAsk()}>{t("stop")}</GButton>
              : <GButton icon={<FaPaperPlane />} disabled={!canSend} onClick={() => void sendChat()}>{t("send")}</GButton>}
          </Focusable>
        </div>
        <Focusable className="px-btnrow g2" {...horizontal}>
          <GButton icon={<FaSearch />} onClick={() => Navigation.Navigate(ROUTE)}>{t("open")}</GButton>
          <GButton icon={<FaTrash />} disabled={!!pending} onClick={() => void clearChat()}>{t("trash")}</GButton>
        </Focusable>
        <GButton icon={<FaCog />} on={open} onClick={toggleSettings}>{t("settings")} {open ? "▲" : "▼"}</GButton>
        {open && <div ref={panel}><Settings /></div>}
      </Focusable>
      <Signature className="px-sign" />
    </div>
  );
}

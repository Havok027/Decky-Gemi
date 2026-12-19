import { Focusable, ModalRoot, showModal } from "@decky/ui";
import { useEffect, useState } from "react";
import { listChats } from "./api";
import { t } from "./i18n";
import { GButton, Skin } from "./ui";
import { chatKey, openChat, runningAppId, runningGame } from "./useChat";

type Item = { key: string; game: string; n: number };

/** Nome do jogo guardado no chat ou, para chats antigos, o da biblioteca do Steam. */
const nameOf = (c: Item): string => {
  if (c.game) return c.game;
  try { return (window as any).appStore?.GetAppOverviewByAppID?.(Number(c.key))?.display_name ?? ""; } catch { return ""; }
};

function ChatsModal({ closeModal }: { closeModal?: () => void }) {
  const [items, setItems] = useState<Item[] | null>(null);
  useEffect(() => { void listChats().then(setItems).catch(() => setItems([])); }, []);
  const running = runningGame();
  const liveId = running ? runningAppId() : "";
  const current = chatKey();
  const pick = (key: string, game: string) => { openChat(key, game); closeModal?.(); };
  const others = (items ?? []).filter((c) => c.key !== liveId);

  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin>
        <b className="px-title">💬 {t("chats")}</b>
        <div className="px-hint">{t("chatsHint")}</div>
        <Focusable style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: "55vh", overflowY: "auto" }}>
          <GButton wide autoFocus on={current === ""} onClick={() => pick("", "")}>{t("generalChat")}</GButton>
          {!!liveId && (
            <GButton wide on={current === liveId} onClick={() => pick(liveId, running)}>🎮 {t("chatsOpen")}: {running}</GButton>
          )}
          {others.map((c) => {
            const name = nameOf(c);
            const known = name || (/^\d+$/.test(c.key) ? "" : c.key);
            return (
              <GButton key={c.key} wide on={current === c.key} onClick={() => pick(c.key, known)}>
                {known || `#${c.key}`} <span style={{ opacity: 0.6 }}>· {c.n}</span>
              </GButton>
            );
          })}
          {items !== null && !others.length && <div className="px-hint">{t("chatsNone")}</div>}
        </Focusable>
        <div className="px-qz-row"><GButton onClick={closeModal}>{t("back")}</GButton></div>
      </Skin>
    </ModalRoot>
  );
}

export const openChats = () => showModal(<ChatsModal />);

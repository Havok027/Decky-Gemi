import { ConfirmModal, Focusable, ModalRoot, showModal, TextField } from "@decky/ui";
import { useState } from "react";
import { t } from "./i18n";
import { LOCKED, MAX_CHARS, MAX_MESSAGES, removeMessage, resetAll, resetMessage, saveMessage, useMessages } from "./messages";
import type { Message } from "./messages";
import { GButton, Skin } from "./ui";

const horizontal = { "flow-children": "horizontal" } as any;
const columns = { gridTemplateColumns: "minmax(0, 1fr) 40px" };
const clip = { overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", display: "block" } as const;

function EditModal({ message, closeModal }: { message?: Message; closeModal?: () => void }) {
  const [value, setValue] = useState(message?.text ?? "");
  const [shot, setShot] = useState(message?.shot ?? true);
  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin>
        <TextField label={`${t("msgText")} (${value.length}/${MAX_CHARS})`} value={value} focusOnMount onChange={(e) => setValue(e.target.value.slice(0, MAX_CHARS))} />
        {!message?.isDefault && <GButton on={shot} onClick={() => setShot(!shot)}>📷 {t("print")}: {t(shot ? "on" : "off")}</GButton>}
        <div className="px-modal-actions">
          <GButton disabled={!value.trim()} onClick={() => { saveMessage(message?.id ?? "", value, shot); closeModal?.(); }}>{t("save")}</GButton>
          <GButton onClick={() => closeModal?.()}>{t("close")}</GButton>
        </div>
      </Skin>
    </ModalRoot>
  );
}

export default function MessageSettings() {
  const list = useMessages();
  const confirm = (title: string, onOK: () => void) => showModal(<ConfirmModal strTitle={title} onOK={onOK} />);
  return (
    <div style={{ width: "100%" }}>
      <div className="px-label">{t("msgs")} ({list.length}/{MAX_MESSAGES})</div>
      {list.map((m) => (
        <Focusable key={m.id} className="px-order" style={columns} {...horizontal}>
          <GButton onClick={() => showModal(<EditModal message={m} />)}><span style={clip}>{m.icon} {m.text}{!m.isDefault && m.shot ? " 📷" : ""}</span></GButton>
          {m.isDefault
            ? <GButton label={t("reset")} disabled={!m.edited} onClick={() => resetMessage(m.id)}>↺</GButton>
            : <GButton label={t("remove")} onClick={() => confirm(t("msgRemove"), () => removeMessage(m.id))}>×</GButton>}
        </Focusable>
      ))}
      {LOCKED.map(([id, icon]) => (
        <Focusable key={id} className="px-order" style={columns} {...horizontal}>
          <GButton disabled><span style={clip}>{icon} {t(`q${id}`)}</span></GButton>
          <GButton label={t("locked")} disabled>🔒</GButton>
        </Focusable>
      ))}
      <GButton disabled={list.length >= MAX_MESSAGES} onClick={() => showModal(<EditModal />)}>+ {t("msgAdd")}</GButton>
      <GButton disabled={!list.some((m) => m.edited)} onClick={() => confirm(t("resetAll"), resetAll)}>↺ {t("resetAll")}</GButton>
    </div>
  );
}

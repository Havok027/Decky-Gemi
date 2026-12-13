import { FileSelectionType, openFilePicker, toaster } from "@decky/api";
import { DropdownItem, ModalRoot, Navigation, PanelSection, PanelSectionRow, showModal, TextField } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaCog, FaSearch } from "react-icons/fa";
import { clearHistory, getState, importKey, setKey, setModel, setSearch, testKey } from "./api";
import { t } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import { ROUTE } from "./types";
import { GButton, Skin } from "./ui";

const MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"];
const KEY_URL = "https://aistudio.google.com/apikey";
const toast = (key: string) => toaster.toast({ title: t("app"), body: t(key) });

/** Testa a conexão e avisa o resultado; devolve o código para o status na tela. */
const check = async () => {
  toast("testing");
  const code = await testKey().catch(() => "ERR");
  toast(code || "connected");
  return code;
};

function KeyModal({ closeModal, onSaved }: { closeModal?: () => void; onSaved: () => void }) {
  const [value, setValue] = useState("");
  const save = async () => {
    if (!(await setKey(value))) return toast("BAD_KEY");
    closeModal?.();
    onSaved();
  };
  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin>
        <div style={{ whiteSpace: "pre-line", fontSize: 13, opacity: 0.85 }}>{t("help")}</div>
        <GButton onClick={() => { closeModal?.(); Navigation.NavigateToExternalWeb(KEY_URL); }}>{t("getkey")}</GButton>
        <TextField label={t("apikey")} value={value} bIsPassword focusOnMount onChange={(e) => setValue(e.target.value)} />
        <div className="px-modal-actions">
          <GButton disabled={!value.trim()} onClick={() => void save()}>{t("save")}</GButton>
          <GButton onClick={() => closeModal?.()}>{t("close")}</GButton>
        </div>
      </Skin>
    </ModalRoot>
  );
}

export default function QamPanel() {
  const [open, setOpen] = useState(false);
  const [hasKey, setHasKey] = useState(false);
  const [search, setSearchOn] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [model, setModelName] = useState(MODELS[0]);

  const load = () =>
    void getState().then((s) => {
      setHasKey(s.has_key);
      setSearchOn(s.search);
      setModelName(s.model);
    });
  useEffect(load, []);

  const test = async () => setStatus(await check());
  const saved = () => { load(); void test(); };

  const pickIni = async () => {
    let path: string;
    try {
      const file = await openFilePicker(FileSelectionType.FILE, "/home/deck/Downloads", true, false, undefined, ["ini"], false, false);
      path = file.realpath || file.path;
    } catch {
      return; // seletor fechado pelo usuário
    }
    if (!(await importKey(path))) return toast("BAD_KEY");
    saved();
  };

  const row = (label: string, onClick: () => void) => (
    <PanelSectionRow>
      <GButton onClick={onClick}>{label}</GButton>
    </PanelSectionRow>
  );

  return (
    <div className="px-glass-scope px-qam">
      <style>{CSS_ALL}</style>
      <PanelSection>
        <PanelSectionRow>
          <GButton icon={<FaSearch />} onClick={() => Navigation.Navigate(ROUTE)}>{t("open")}</GButton>
        </PanelSectionRow>
        <PanelSectionRow>
          <GButton icon={<FaCog />} on={open} onClick={() => setOpen(!open)}>{t("settings")} {open ? "▲" : "▼"}</GButton>
        </PanelSectionRow>
        {open && (
          <>
            {!hasKey && (
              <PanelSectionRow>
                <div className="px-hint">{t("keyhint")}</div>
              </PanelSectionRow>
            )}
            {row(`${t("apikey")}${hasKey ? " ✓" : ""}`, () => showModal(<KeyModal onSaved={saved} />))}
            {row(t("key"), () => void pickIni())}
            {row(t("test"), () => void test())}
            {status !== null && (
              <PanelSectionRow>
                <div className="px-hint">{t(status || "connected")}</div>
              </PanelSectionRow>
            )}
            {row(`${t("search")}: ${t(search ? "on" : "off")}`, () => { setSearchOn(!search); void setSearch(!search); })}
            <PanelSectionRow>
              <DropdownItem
                label={t("model")}
                layout="below"
                rgOptions={MODELS.map((m) => ({ data: m, label: m }))}
                selectedOption={model}
                onChange={(o) => { setModelName(o.data); setStatus(null); void setModel(o.data); }}
              />
            </PanelSectionRow>
            {row(t("clear"), () => void clearHistory().then(() => toast("cleared")))}
          </>
        )}
      </PanelSection>
      <Signature className="px-sign" />
    </div>
  );
}

import { FileSelectionType, openFilePicker } from "@decky/api";
import { DropdownItem, Focusable, ModalRoot, Navigation, PanelSection, PanelSectionRow, showModal, TextField } from "@decky/ui";
import { useEffect, useState } from "react";
import { importKey, setKey, setModel, setSearch, setStyle, testKey } from "./api";
import { t } from "./i18n";
import { GButton, Skin } from "./ui";
import { loadChat, notify as toast } from "./useChat";

const MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"];
const KEY_URL = "https://aistudio.google.com/apikey";

/** Testa a conexão e avisa o resultado; devolve o código para o status na tela. */
const check = async () => {
  toast("testing");
  const code = await testKey().catch(() => "ERR");
  toast(code || "connected");
  return code;
};

const MASK = "********";

function KeyModal({ closeModal, onSaved, saved }: { closeModal?: () => void; onSaved: () => void; saved: boolean }) {
  const [value, setValue] = useState(saved ? MASK : "");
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
        <TextField label={t("apikey")} value={value} bIsPassword focusOnMount onChange={(e) => setValue(e.target.value.replace(/^\*+/, ""))} />
        <div className="px-modal-actions">
          <GButton disabled={!value.trim() || value === MASK} onClick={() => void save()}>{t("save")}</GButton>
          <GButton onClick={() => closeModal?.()}>{t("close")}</GButton>
        </div>
      </Skin>
    </ModalRoot>
  );
}

export default function Settings() {
  const [hasKey, setHasKey] = useState(false);
  const [search, setSearchOn] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [model, setModelName] = useState(MODELS[0]);
  const [style, setStyleName] = useState("normal");

  const load = () =>
    void loadChat().then((s) => {
      setHasKey(s.has_key);
      setSearchOn(s.search);
      setModelName(s.model);
      setStyleName(s.style || "normal");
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
    <div className="px-settings">
    <PanelSection>
      <PanelSectionRow>
        <div style={{ width: "100%" }}>
          <div className="px-label">{t("style")}</div>
          <Focusable className="px-btnrow g3" {...({ "flow-children": "horizontal" } as any)}>
            {([["short", "styleShort"], ["normal", "styleNormal"], ["long", "styleLong"]] as const).map(([v, key]) => (
              <GButton key={v} on={style === v} onClick={() => { setStyleName(v); void setStyle(v); }}>
                {style === v ? "● " : ""}{t(key)}
              </GButton>
            ))}
          </Focusable>
        </div>
      </PanelSectionRow>
      {!hasKey && (
        <PanelSectionRow>
          <div className="px-hint">{t("keyhint")}</div>
        </PanelSectionRow>
      )}
      {row(`${t("apikey")}${hasKey ? `: ${MASK}` : ""}`, () => showModal(<KeyModal onSaved={saved} saved={hasKey} />))}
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
    </PanelSection>
    </div>
  );
}

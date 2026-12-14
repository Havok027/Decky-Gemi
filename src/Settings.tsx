import { FileSelectionType, openFilePicker } from "@decky/api";
import { ConfirmModal, DropdownItem, Focusable, ModalRoot, Navigation, PanelSection, PanelSectionRow, showModal, TextField } from "@decky/ui";
import { useEffect, useState } from "react";
import ProviderBar from "./ProviderBar";
import { importKey, moveProvider, setEnabled, setKey, setAutoswitch, setModel, setSearch, setStyle, testKey } from "./api";
import { t } from "./i18n";
import { GButton, Skin } from "./ui";
import { modelLabel } from "./models";
import type { ModelInfo, ProviderInfo } from "./types";
import { changeLang, changeProvider, loadChat, notify as toast, useChat } from "./useChat";

const FALLBACK: ModelInfo[] = [{ id: "gemini-3.8-flash", group: "best" }];
const KEY_URLS: Record<string, string> = {
  google: "https://aistudio.google.com/apikey",
  openrouter: "https://openrouter.ai/settings/keys",
  groq: "https://console.groq.com/keys",
};

/** Testa a conexão e avisa o resultado; devolve o código para o status na tela. */
const check = async () => {
  toast("testing");
  const code = await testKey().catch(() => "ERR");
  toast(code || "connected");
  return code;
};

const MASK = "********";

function KeyModal({ closeModal, onSaved, saved, provider }: { closeModal?: () => void; onSaved: () => void; saved: boolean; provider: string }) {
  const [value, setValue] = useState(saved ? MASK : "");
  const save = async () => {
    if (!(await setKey(value))) return toast("BAD_KEY");
    closeModal?.();
    onSaved();
  };
  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin>
        <div style={{ whiteSpace: "pre-line", fontSize: 12, opacity: 0.85 }}>{t(provider === "google" ? "help" : `help_${provider}`)}</div>
        <GButton onClick={() => { closeModal?.(); Navigation.NavigateToExternalWeb(KEY_URLS[provider]); }}>{t("getkey")}</GButton>
        <TextField label={t("apikey")} value={value} bIsPassword focusOnMount onChange={(e) => setValue(e.target.value.replace(/^\*+/, ""))} />
        <div className="px-modal-actions">
          <GButton disabled={!value.trim() || value === MASK} onClick={() => void save()}>{t("save")}</GButton>
          <GButton onClick={() => closeModal?.()}>{t("close")}</GButton>
        </div>
      </Skin>
    </ModalRoot>
  );
}

const uninstall = (p: ProviderInfo, done: () => void) =>
  showModal(
    <ConfirmModal
      strTitle={t("aiUninstall", { name: p.name })}
      strDescription={t("aiConfirm", { name: p.name })}
      onOK={() => void changeProvider("uninstall", p.id).then(done).catch(() => toast("ERR"))}
    />,
  );

export default function Settings() {
  const { langChoice } = useChat(); // refaz o desenho ao trocar de idioma
  const [hasKey, setHasKey] = useState(false);
  const [search, setSearchOn] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [model, setModelName] = useState(FALLBACK[0].id);
  const [models, setModels] = useState<ModelInfo[]>(FALLBACK);
  const [auto, setAuto] = useState(true);
  const [style, setStyleName] = useState("normal");
  const [provider, setProviderId] = useState("google");
  const [providers, setProviders] = useState<ProviderInfo[]>([]);

  const load = () =>
    void loadChat().then((s) => {
      setProviderId(s.provider);
      setProviders(s.providers);
      setHasKey(s.has_key);
      setSearchOn(s.search);
      setModelName(s.model);
      if (s.models?.length) setModels(s.models);
      setAuto(s.autoswitch !== false);
      setStyleName(s.style || "normal");
    });
  useEffect(load, []);

  const test = async () => setStatus(await check());
  const saved = () => { load(); void test(); };
  const reload = () => { setStatus(null); load(); };
  const current = providers.find((p) => p.id === provider);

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
        <ProviderBar providers={providers} active={provider} onChange={reload} />
      </PanelSectionRow>
      {!hasKey && (
        <PanelSectionRow>
          <div className="px-hint">{t("keyhint")}</div>
        </PanelSectionRow>
      )}
      {row(`${t("apikey")}${hasKey ? `: ${MASK}` : ""}`, () => showModal(<KeyModal provider={provider} onSaved={saved} saved={hasKey} />))}
      {row(t("key"), () => void pickIni())}
      {provider !== "google" && (
        <PanelSectionRow>
          <div className="px-hint">{t("privacy")}</div>
        </PanelSectionRow>
      )}
      {row(t("test"), () => void test())}
      {status !== null && (
        <PanelSectionRow>
          <div className="px-hint">{t(status || "connected")}</div>
        </PanelSectionRow>
      )}
      {provider === "google" && row(`${t("search")}: ${t(search ? "on" : "off")}`, () => { setSearchOn(!search); void setSearch(!search); })}
      {row(`${t("autoswitch")}: ${t(auto ? "on" : "off")}`, () => { setAuto(!auto); void setAutoswitch(!auto).then(load); })}
      <PanelSectionRow>
        <DropdownItem
          key={provider}
          label={t("model")}
          layout="below"
          rgOptions={models.map((m) => ({ data: m.id, label: modelLabel(m.id, m.group) }))}
          selectedOption={model}
          onChange={(o) => { setModelName(o.data); setStatus(null); void setModel(o.data); }}
        />
      </PanelSectionRow>
      {current && provider !== "google" && row(t("aiUninstall", { name: current.name }), () => uninstall(current, reload))}
      {providers.filter((p) => p.installed).length > 1 && (
        <PanelSectionRow>
          <div style={{ width: "100%" }}>
            <div className="px-label">{t("order")}</div>
            {providers.filter((p) => p.installed).map((p, i, all) => (
              <Focusable key={p.id} className="px-order" {...({ "flow-children": "horizontal" } as any)}>
                <GButton on={p.enabled} onClick={() => void setEnabled(p.id, !p.enabled).then(load)}>
                  {p.enabled ? "✓ " : "✕ "}{i + 1}. {p.name}{p.has_key ? "" : ` (${t("nokey")})`}
                </GButton>
                <GButton label="▲" disabled={i === 0} onClick={() => void moveProvider(p.id, -1).then(load)}>▲</GButton>
                <GButton label="▼" disabled={i === all.length - 1} onClick={() => void moveProvider(p.id, 1).then(load)}>▼</GButton>
              </Focusable>
            ))}
          </div>
        </PanelSectionRow>
      )}
      <PanelSectionRow>
        <div style={{ width: "100%" }}>
          <div className="px-label">{t("language")}</div>
          <Focusable className="px-btnrow g2" {...({ "flow-children": "horizontal" } as any)}>
            {([["auto", t("auto")], ["pt", "Português"], ["en", "English"], ["es", "Español"]] as const).map(([v, label]) => (
              <GButton key={v} on={langChoice === v} onClick={() => changeLang(v)}>
                {langChoice === v ? "● " : ""}{label}
              </GButton>
            ))}
          </Focusable>
        </div>
      </PanelSectionRow>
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
    </PanelSection>
    </div>
  );
}

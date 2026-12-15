import { ModalRoot } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { lang, t } from "./i18n";
import type { ProviderInfo } from "./types";
import { GButton, Skin } from "./ui";
import { changeProvider, notify } from "./useChat";

/** Janela do "+": lista as IAs opcionais e "instala" a escolhida (o código já vem no plugin). */
export default function AiStore({ providers, onDone, closeModal }: { providers: ProviderInfo[]; onDone: () => void; closeModal?: () => void }) {
  const [busy, setBusy] = useState("");
  const [progress, setProgress] = useState(0);
  const timer = useRef<ReturnType<typeof setInterval>>();
  useEffect(() => () => clearInterval(timer.current), []);

  const install = (id: string) => {
    let value = 0;
    setBusy(id);
    timer.current = setInterval(() => {
      value += 5;
      setProgress(value);
      if (value < 100) return;
      clearInterval(timer.current);
      void changeProvider("install", id)
        .then(() => { onDone(); closeModal?.(); })
        .catch(() => { setBusy(""); notify("ERR"); });
    }, 90);
  };

  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin>
        <b className="px-title">{t("aiTitle")}</b>
        {providers.filter((p) => p.id !== "google").map((p) => (
          <div key={p.id} className="px-panel px-ai-card">
            <b>{p.name}</b>
            <div className="px-sub">{p.desc[lang()]}</div>
            {busy === p.id && <div className="px-bar"><i style={{ width: `${progress}%` }} /></div>}
            <GButton on disabled={p.installed || !!busy} onClick={() => install(p.id)}>
              {t(p.installed ? "aiInstalled" : busy === p.id ? "aiInstalling" : "aiInstall")}
            </GButton>
          </div>
        ))}
        <GButton onClick={() => closeModal?.()}>{t("close")}</GButton>
      </Skin>
    </ModalRoot>
  );
}

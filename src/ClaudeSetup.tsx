import { Navigation, ModalRoot, PanelSectionRow, showModal, TextField } from "@decky/ui";
import { useEffect, useState } from "react";
import { claudeInstall, claudeJob, claudeLogin, claudeLoginCode, claudeStatus } from "./api";
import { t } from "./i18n";
import { GButton, Skin } from "./ui";
import { notify } from "./useChat";

type Info = { found: boolean; version: string; logged_in: boolean; email: string };
type Job = { kind: string; running: boolean; done: boolean; ok: boolean; url: string; lines: string[] };

function CodeModal({ closeModal }: { closeModal?: () => void }) {
  const [code, setCode] = useState("");
  const send = async () => {
    const ok = await claudeLoginCode(code).catch(() => false);
    notify(ok ? "clSent" : "clFail");
    if (ok) closeModal?.();
  };
  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin>
        <TextField label={t("clCodeLbl")} value={code} focusOnMount onChange={(e) => setCode(e.target.value)} />
        <div className="px-modal-actions">
          <GButton disabled={!code.trim()} onClick={() => void send()}>{t("save")}</GButton>
          <GButton onClick={() => closeModal?.()}>{t("close")}</GButton>
        </div>
      </Skin>
    </ModalRoot>
  );
}

/** Instalação e login do Claude Code no aparelho (o Claude roda como CLI em segundo plano). */
export default function ClaudeSetup({ onChange }: { onChange: () => void }) {
  const [info, setInfo] = useState<Info | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [watch, setWatch] = useState(false);

  const refresh = () => void claudeStatus().then(setInfo).catch(() => setInfo(null));
  useEffect(refresh, []);

  useEffect(() => {
    if (!watch) return;
    const id = setInterval(() => {
      void claudeJob().then((j) => {
        setJob(j);
        if (!j.done) return;
        setWatch(false);
        notify(j.ok ? "clDone" : "clFail");
        refresh();
        onChange();
      }).catch(() => {});
    }, 1500);
    return () => clearInterval(id);
  }, [watch]);

  const start = async (call: () => Promise<boolean>) => {
    setJob(null);
    if (await call().catch(() => false)) setWatch(true);
    else notify("clFail");
  };

  return (
    <>
      <PanelSectionRow><div className="px-hint">{t("clHint")}</div></PanelSectionRow>
      <PanelSectionRow>
        <div className="px-hint">
          {info === null ? "…" : !info.found ? t("clNo") : info.logged_in ? t("clOk", { mail: info.email || info.version }) : t("clNoLogin")}
        </div>
      </PanelSectionRow>
      {info && !info.found && (
        <PanelSectionRow>
          <GButton on disabled={watch} onClick={() => void start(claudeInstall)}>{t(watch ? "clInstalling" : "clInstall")}</GButton>
        </PanelSectionRow>
      )}
      {info && info.found && !info.logged_in && (
        <PanelSectionRow>
          <GButton on disabled={watch} onClick={() => void start(claudeLogin)}>{t(watch ? "clLogging" : "clLogin")}</GButton>
        </PanelSectionRow>
      )}
      {job?.url && !job.done && (
        <>
          <PanelSectionRow><GButton onClick={() => Navigation.NavigateToExternalWeb(job.url)}>{t("clOpen")}</GButton></PanelSectionRow>
          <PanelSectionRow><GButton onClick={() => showModal(<CodeModal />)}>{t("clCode")}</GButton></PanelSectionRow>
        </>
      )}
      {job && job.lines.length > 0 && (
        <PanelSectionRow><div className="px-hint px-cl-log">{job.lines.slice(-4).join("\n")}</div></PanelSectionRow>
      )}
    </>
  );
}

import { Focusable, showModal } from "@decky/ui";
import AiStore from "./AiStore";
import { t } from "./i18n";
import type { ProviderInfo } from "./types";
import { GButton } from "./ui";
import { changeProvider, notify } from "./useChat";

const horizontal = { "flow-children": "horizontal" } as any;

/** Seletor do topo: aba Geral, IAs instaladas e o "+" para adicionar outras. */
export default function ProviderBar({ providers, active, general, onGeneral, onChange }: { providers: ProviderInfo[]; active: string; general: boolean; onGeneral: (on: boolean) => void; onChange: () => void }) {
  const pick = (id: string) => {
    onGeneral(false);
    if (id !== active) void changeProvider("set", id).then(onChange).catch(() => notify("ERR"));
  };
  return (
    <Focusable className="px-tabs" {...horizontal}>
      <GButton on={general} onClick={() => onGeneral(true)}>{t("general")}</GButton>
      {providers.filter((p) => p.installed).map((p) => (
        <GButton key={p.id} on={!general && p.id === active} onClick={() => pick(p.id)}>{p.tab}</GButton>
      ))}
      <GButton label={t("aiTitle")} onClick={() => showModal(<AiStore providers={providers} onDone={onChange} />)}>+</GButton>
    </Focusable>
  );
}

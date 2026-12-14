import { Focusable, showModal } from "@decky/ui";
import AiStore from "./AiStore";
import { t } from "./i18n";
import type { ProviderInfo } from "./types";
import { GButton } from "./ui";
import { changeProvider, notify } from "./useChat";

const TAB_NAME: Record<string, string> = { google: "Google" };
const horizontal = { "flow-children": "horizontal" } as any;

/** Seletor do topo: IAs instaladas e o "+" para adicionar outras. */
export default function ProviderBar({ providers, active, onChange }: { providers: ProviderInfo[]; active: string; onChange: () => void }) {
  const pick = (id: string) => {
    if (id !== active) void changeProvider("set", id).then(onChange).catch(() => notify("ERR"));
  };
  return (
    <Focusable className="px-tabs" {...horizontal}>
      {providers.filter((p) => p.installed).map((p) => (
        <GButton key={p.id} on={p.id === active} onClick={() => pick(p.id)}>{TAB_NAME[p.id] ?? p.name}</GButton>
      ))}
      <GButton label={t("aiTitle")} onClick={() => showModal(<AiStore providers={providers} onDone={onChange} />)}>+</GButton>
    </Focusable>
  );
}

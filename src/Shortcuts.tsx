import { Focusable } from "@decky/ui";
import { FaGamepad } from "react-icons/fa";
import { t } from "./i18n";
import { GButton } from "./ui";
import { openPerformance } from "./Performance";
import { openQuestionnaire } from "./Questionnaire";
import { quickAsk, toggleQuick, toggleSpoiler, useChat } from "./useChat";

const ITEMS: Array<[string, string]> = [["💡", "1"], ["🧭", "2"], ["⚔️", "3"], ["🎯", "4"], ["⚙️", "5"], ["📊", "6"]];

/** Atalhos com jogo aberto: pergunta em destaque e, abaixo, uma linha do que ela faz. */
export default function Shortcuts({ game, disabled, onPick }: { game: string; disabled?: boolean; onPick?: () => void }) {
  const { spoiler } = useChat();
  return (
    <Focusable className="px-quick">
      <div className="px-quick-title"><FaGamepad /><span>{t("detected", { game })}</span></div>
      {ITEMS.map(([icon, n]) => (
        <GButton key={n} wide disabled={disabled} onClick={() => { onPick?.(); void (n === "5" ? openQuestionnaire() : n === "6" ? openPerformance() : quickAsk(t(`q${n}`))); }}>
          <span className="px-q">
            <b className="px-q-t">{icon} {t(`q${n}`)}</b>
            <small className="px-sub">{t(`d${n}`)}</small>
          </span>
        </GButton>
      ))}
      <GButton on={spoiler} onClick={toggleSpoiler}>🙈 {t("spoiler")}: {t(spoiler ? "on" : "off")}</GButton>
    </Focusable>
  );
}

/** Selo com o jogo ativo, no topo. */
export function GameBadge({ game }: { game: string }) {
  return (
    <div className="px-badge-row">
      <span className="px-badge"><FaGamepad /> {t("badge", { game })}</span>
    </div>
  );
}

/** Botão que recolhe/expande os atalhos de jogo (recolhidos por padrão). */
export function QuickToggle() {
  const { quick } = useChat();
  return <GButton on={quick} onClick={toggleQuick}>⚡ {t("quick")} {quick ? "▴" : "▾"}</GButton>;
}

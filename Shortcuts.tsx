import { Focusable } from "@decky/ui";
import { FaGamepad } from "react-icons/fa";
import { t } from "./i18n";
import { GButton } from "./ui";
import { openQuestionnaire } from "./Questionnaire";
import { quickAsk, toggleSpoiler, useChat } from "./useChat";

const ITEMS: Array<[string, string]> = [["💡", "1"], ["🧭", "2"], ["⚔️", "3"], ["🎯", "4"], ["⚙️", "5"]];

/** Atalhos com jogo aberto: pergunta em destaque e, abaixo, uma linha do que ela faz. */
export default function Shortcuts({ game, disabled }: { game: string; disabled?: boolean }) {
  const { spoiler } = useChat();
  return (
    <Focusable className="px-quick">
      <div className="px-quick-title"><FaGamepad /><span>{t("detected", { game })}</span></div>
      {ITEMS.map(([icon, n]) => (
        <GButton key={n} wide disabled={disabled} onClick={() => void (n === "5" ? openQuestionnaire() : quickAsk(t(`q${n}`)))}>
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

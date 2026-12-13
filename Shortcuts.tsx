import { Focusable } from "@decky/ui";
import { FaGamepad } from "react-icons/fa";
import { t } from "./i18n";
import { GButton } from "./ui";
import { quickAsk } from "./useChat";

const ITEMS: Array<[string, string]> = [["💡", "q1"], ["🧭", "q2"], ["⚔️", "q3"]];

/** Atalhos com jogo aberto: tocar captura o print e envia a pergunta junto. */
export default function Shortcuts({ game, disabled }: { game: string; disabled?: boolean }) {
  return (
    <Focusable className="px-quick">
      <div className="px-quick-title"><FaGamepad /><span>{t("detected", { game })}</span></div>
      {ITEMS.map(([icon, key], i) => (
        <GButton key={key} wide disabled={disabled} onClick={() => void quickAsk(t(key))}>
          <span>
            {icon} {t(key)}
            {i === 0 && <small className="px-sub">{t("qhint")}</small>}
          </span>
        </GButton>
      ))}
    </Focusable>
  );
}

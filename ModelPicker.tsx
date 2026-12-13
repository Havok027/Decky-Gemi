import { DropdownItem, Focusable } from "@decky/ui";
import { useState } from "react";
import { t } from "./i18n";
import { modelLabel, pretty } from "./models";
import { GButton } from "./ui";
import { chooseModel, useChat } from "./useChat";

/** Mensagem do sistema no chat: cota acabou, escolha outro modelo (lista com os melhores para jogos primeiro) e OK. */
export default function ModelPicker({ failed }: { failed: string }) {
  const { models, pending } = useChat();
  const options = models.filter((m) => m.id !== failed);
  const [sel, setSel] = useState("");
  const value = sel || options[0]?.id || "";
  return (
    <div className="px-msg system">
      <Focusable className="px-sys px-focusable" onActivate={() => {}}>
        <div>{t("pickModel", { model: failed ? pretty(failed) : "—" })}</div>
        <div className="px-pick">
          <div className="px-pick-drop">
            <DropdownItem
              label={t("model")}
              layout="below"
              rgOptions={options.map((m) => ({ data: m.id, label: modelLabel(m.id, m.group) }))}
              selectedOption={value}
              onChange={(o) => setSel(o.data)}
            />
          </div>
          <GButton on disabled={!value || !!pending} onClick={() => void chooseModel(value)}>{t("okBtn")}</GButton>
        </div>
      </Focusable>
    </div>
  );
}

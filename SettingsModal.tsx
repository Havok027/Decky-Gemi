import { ModalRoot } from "@decky/ui";
import Settings from "./Settings";
import { Skin } from "./ui";

/** Atalho do aviso de cota: abre as Configurações por cima do chat. */
export default function SettingsModal({ closeModal }: { closeModal?: () => void }) {
  return (
    <ModalRoot closeModal={closeModal} onCancel={closeModal}>
      <Skin><Settings /></Skin>
    </ModalRoot>
  );
}

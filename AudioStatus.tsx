import { t } from "./i18n";
import { GButton } from "./ui";
import { cancelAudio, listen, useChat } from "./useChat";

/** Faixa acima do campo de texto: gravando ou áudio anexado. */
export default function AudioStatus() {
  const { recording, audio } = useChat();
  if (recording || !audio) return null;
  return (
    <>
    <GButton onClick={() => void listen(0)}>▶ {t("listen")}</GButton>
    <GButton onClick={() => void cancelAudio()}>
      🎤 {t("attached")} ({Math.round(audio)}s) · {t("remove")} ✕
    </GButton>
    </>
  );
}

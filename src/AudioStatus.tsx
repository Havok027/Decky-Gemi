import { t } from "./i18n";
import { GButton } from "./ui";
import { cancelAudio, useChat } from "./useChat";
import Waveform from "./Waveform";

/** Faixa acima do campo de texto: gravando ou áudio anexado. */
export default function AudioStatus() {
  const { recording, audio } = useChat();
  if (recording) return <Waveform />;
  if (!audio) return null;
  return (
    <GButton onClick={() => void cancelAudio()}>
      🎤 {t("attached")} ({Math.round(audio)}s) · {t("remove")} ✕
    </GButton>
  );
}

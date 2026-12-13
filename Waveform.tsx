import { addEventListener, removeEventListener } from "@decky/api";
import { useEffect, useRef, useState } from "react";
import { FaTrash } from "react-icons/fa";
import { t } from "./i18n";
import { GButton } from "./ui";
import { cancelAudio } from "./useChat";

const BARS = 9;

/** Onda que segue o volume captado. Mexe direto no DOM para não re-renderizar o chat. */
export default function Waveform() {
  const root = useRef<HTMLDivElement>(null);
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    const el = root.current;
    const view = el?.ownerDocument.defaultView; // o rAF precisa ser da janela visível
    if (!el || !view) return;
    const bars = Array.from(el.querySelectorAll<HTMLElement>("i"));
    const levels: number[] = new Array(BARS).fill(0);
    const started = Date.now();
    let target = 0;
    let smooth = 0;
    let heard = 0;
    let shifted = 0;
    let frame = 0;

    const onLevel = (level: number) => {
      if (level < 0) return;
      target = level;
      heard = Date.now();
    };
    addEventListener("gemi_audio_level", onLevel);

    const draw = () => {
      const now = Date.now();
      // Sem nível por 600 ms: pulso suave, para não parecer travado.
      const goal = now - heard < 600 ? target : 0.15 + 0.1 * Math.sin(now / 200);
      smooth += (goal - smooth) * (goal > smooth ? 0.4 : 0.15);
      if (now - shifted > 60) {
        shifted = now;
        levels.push(smooth);
        levels.shift();
        bars.forEach((bar, i) => (bar.style.transform = `scaleY(${Math.max(0.1, levels[i])})`));
        setSeconds(Math.floor((now - started) / 1000));
      }
      frame = view.requestAnimationFrame(draw);
    };
    frame = view.requestAnimationFrame(draw);

    return () => {
      view.cancelAnimationFrame(frame);
      removeEventListener("gemi_audio_level", onLevel);
    };
  }, []);

  return (
    <div ref={root} className="px-wave" role="status">
      <em />
      <b>{t("recording")}… 0:{String(seconds).padStart(2, "0")}</b>
      <span>{Array.from({ length: BARS }, (_, i) => <i key={i} />)}</span>
      <small>{t("speak")}</small>
      <GButton label={t("remove")} onClick={() => void cancelAudio()}><FaTrash /></GButton>
    </div>
  );
}

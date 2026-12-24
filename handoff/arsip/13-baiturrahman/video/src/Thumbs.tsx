import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { K, mono, sans } from "./theme";

/** thumbnail design (user rule 7 Dec): best 3D frame (main object whole), dark bottom gradient,
 *  white mono tag, big white title with ONE yellow keyword, red pill. */
export const THUMBS: Record<string, { bg: string; scale: number; origin: string; white: string[]; yellow: string; ySize: number; pill: string }> = {
  baiturrahman: {
    bg: "thumbbg/baiturrahman.png",
    scale: 1.0,
    origin: "50% 40%",
    white: ["DISAPU TSUNAMI,", "MASJID INI TETAP"],
    yellow: "BERDIRI",
    ySize: 200,
    pill: "BANDA ACEH · 2004",
  },
};

export const Thumb: React.FC<{ k: string }> = ({ k }) => {
  const d = THUMBS[k];
  const stroke = { WebkitTextStroke: "10px #12171a", paintOrder: "stroke fill" as const };
  return (
    <AbsoluteFill style={{ background: "#0b0f12" }}>
      <Img src={staticFile(d.bg)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${d.scale})`, transformOrigin: d.origin }} />
      <AbsoluteFill style={{ background: "linear-gradient(0deg, rgba(8,14,22,0.85) 0%, rgba(8,14,22,0.55) 30%, rgba(8,14,22,0) 50%)" }} />
      <div style={{ position: "absolute", left: 70, right: 70, bottom: 150, display: "flex", flexDirection: "column", alignItems: "flex-start", gap: 6 }}>
        <div style={{ fontFamily: mono, fontWeight: 700, fontSize: 32, letterSpacing: 3, color: "white", marginBottom: 12, textShadow: "0 2px 6px rgba(0,0,0,0.7)" }}>
          KISAH DARI BUMI #13 · BAITURRAHMAN
        </div>
        {d.white.map((w) => (
          <div key={w} style={{ fontFamily: sans, fontWeight: 800, fontSize: 96, lineHeight: 1.0, letterSpacing: -2, color: "white", ...stroke }}>
            {w}
          </div>
        ))}
        <div style={{ fontFamily: sans, fontWeight: 800, fontSize: d.ySize, lineHeight: 1.0, letterSpacing: -3, color: K.yellow, ...stroke }}>{d.yellow}</div>
        <div style={{ marginTop: 18, background: "#e0302a", color: "white", fontFamily: sans, fontWeight: 800, fontSize: 42, padding: "10px 28px 12px", borderRadius: 999 }}>{d.pill}</div>
      </div>
    </AbsoluteFill>
  );
};

import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { K, mono, sans } from "./theme";

/* Thumbnail style shared with #02 Krakatau / #03 Palapa / #04 Gimli:
   real 3D frame, dark gradient at the bottom, white tag, big white + yellow title, red pill. */
const stroke = (px: number) => ({ WebkitTextStroke: `${px}px #1a1410`, paintOrder: "stroke fill" as const });

type T = {
  bg: string;
  scale: number;
  origin: string;
  tag: string;
  white: string[];
  yellow: string;
  yellowSize: number;
  pill: string;
};

export const THUMBS: Record<string, T> = {
  istiqlal: {
    bg: "thumbbg/istiqlal.png",
    scale: 1.1,
    origin: "55% 100%",
    tag: "KISAH DARI BUMI #07 · ISTIQLAL",
    white: ["MASJID TERBESAR", "DIRANCANG"],
    yellow: "ANAK PENDETA",
    yellowSize: 132,
    pill: "SENGAJA DI SEBERANG GEREJA",
  },
  seulawah: {
    bg: "thumbbg/seulawah.png",
    scale: 1.25,
    origin: "47% 95%",
    tag: "KISAH DARI BUMI #06 · RI-001 SEULAWAH",
    white: ["RAKYAT ACEH", "PATUNGAN"],
    yellow: "EMAS",
    yellowSize: 190,
    pill: "BUAT BELI PESAWAT PERTAMA RI",
  },
};

export const Thumb: React.FC<{ k: string }> = ({ k }) => {
  const t = THUMBS[k];
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Img src={staticFile(t.bg)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${t.scale})`, transformOrigin: t.origin }} />
      <AbsoluteFill style={{ background: "linear-gradient(0deg, rgba(8,14,22,0.82) 0%, rgba(8,14,22,0.55) 30%, rgba(8,14,22,0) 50%)" }} />
      <div style={{ position: "absolute", bottom: 150, left: 0, right: 0, display: "flex", flexDirection: "column", alignItems: "center" }}>
        <div style={{ background: "white", color: K.ink, fontFamily: mono, fontWeight: 800, fontSize: 30, letterSpacing: 2, padding: "8px 22px", borderRadius: 10, border: "3px solid #10201c" }}>
          {t.tag}
        </div>
        <div style={{ marginTop: 30, fontFamily: sans, fontWeight: 800, fontSize: 112, lineHeight: 1.0, color: "white", textAlign: "center", ...stroke(12) }}>
          {t.white.map((w, i) => (
            <React.Fragment key={i}>
              {i ? <br /> : null}
              {w}
            </React.Fragment>
          ))}
        </div>
        <div style={{ marginTop: 8, fontFamily: sans, fontWeight: 800, fontSize: t.yellowSize, lineHeight: 1.0, color: K.yellow, textAlign: "center", ...stroke(14) }}>
          {t.yellow}
        </div>
        <div style={{ marginTop: 34, background: K.red, color: "white", fontFamily: sans, fontWeight: 800, fontSize: 44, padding: "10px 28px", borderRadius: 14, border: "4px solid white" }}>
          {t.pill}
        </div>
      </div>
    </AbsoluteFill>
  );
};

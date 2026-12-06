import React from "react";
import { AbsoluteFill } from "remotion";
import { View } from "./k3d/scenes";
import { K, mono, sans } from "./theme";

const stroke = (px: number) => ({ WebkitTextStroke: `${px}px #10141a`, paintOrder: "stroke fill" as const });

/** thumbnail: Palapa above the earth (Hook scene), title at the bottom */
export const Thumb: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    <View id="Hook" />
    <AbsoluteFill style={{ background: "linear-gradient(0deg, rgba(4,8,14,0.85) 0%, rgba(4,8,14,0.55) 30%, rgba(4,8,14,0) 50%)" }} />
    <div style={{ position: "absolute", bottom: 200, left: 0, right: 0, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div style={{ background: "white", color: K.ink, fontFamily: mono, fontWeight: 800, fontSize: 30, letterSpacing: 2, padding: "8px 22px", borderRadius: 10, border: "3px solid #10201c" }}>
        KISAH DARI BUMI #03 · PALAPA 1976
      </div>
      <div style={{ marginTop: 30, fontFamily: sans, fontWeight: 800, fontSize: 112, lineHeight: 1.0, color: "white", textAlign: "center", ...stroke(12) }}>
        SUMPAH 1334
        <br />
        DITEPATI DARI
      </div>
      <div style={{ marginTop: 8, fontFamily: sans, fontWeight: 800, fontSize: 150, lineHeight: 1.0, color: K.yellow, textAlign: "center", ...stroke(14) }}>
        ANGKASA
      </div>
      <div style={{ marginTop: 34, background: K.red, color: "white", fontFamily: sans, fontWeight: 800, fontSize: 44, padding: "10px 28px", borderRadius: 14, border: "4px solid white" }}>
        SATELIT PERTAMA INDONESIA
      </div>
    </div>
  </AbsoluteFill>
);

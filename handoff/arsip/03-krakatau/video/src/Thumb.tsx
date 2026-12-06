import React from "react";
import { AbsoluteFill } from "remotion";
import { View } from "./k3d/scenes";
import { K, mono, sans } from "./theme";

const stroke = (px: number) => ({ WebkitTextStroke: `${px}px #1a1410`, paintOrder: "stroke fill" as const });

/** thumbnail: the eruption column (Hook scene), title at the bottom over the sea */
export const Thumb: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    <View id="Hook" />
    <AbsoluteFill style={{ background: "linear-gradient(0deg, rgba(8,14,22,0.8) 0%, rgba(8,14,22,0.5) 30%, rgba(8,14,22,0) 48%)" }} />
    <div style={{ position: "absolute", bottom: 210, left: 0, right: 0, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div style={{ background: "white", color: K.ink, fontFamily: mono, fontWeight: 800, fontSize: 30, letterSpacing: 2, padding: "8px 22px", borderRadius: 10, border: "3px solid #10201c" }}>
        KISAH DARI BUMI #02 · KRAKATAU 1883
      </div>
      <div style={{ marginTop: 30, fontFamily: sans, fontWeight: 800, fontSize: 118, lineHeight: 1.0, color: "white", textAlign: "center", ...stroke(12) }}>
        KEDENGERAN
        <br />
        SAMPAI
      </div>
      <div style={{ marginTop: 8, fontFamily: sans, fontWeight: 800, fontSize: 168, lineHeight: 1.0, color: K.yellow, textAlign: "center", ...stroke(14) }}>
        4.800 KM
      </div>
      <div style={{ marginTop: 34, background: K.red, color: "white", fontFamily: sans, fontWeight: 800, fontSize: 46, padding: "10px 28px", borderRadius: 14, border: "4px solid white" }}>
        SUARA PALING KERAS DI BUMI
      </div>
    </div>
  </AbsoluteFill>
);

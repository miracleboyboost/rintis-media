import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Cam } from "../three/project";
import { T, easeInOut, grotesk, ip, mono } from "../theme";
import { InfoCard } from "../ui/Template";

export const useT = () => useCurrentFrame() / useVideoConfig().fps;
export const v3 = (a: [number, number, number], b: [number, number, number], k: number): [number, number, number] => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
export const camMove = (t: number, t0: number, t1: number, a: Cam, b: Cam, e = easeInOut): Cam => {
  const k = ip(t, [t0, t1], [0, 1], e);
  return { pos: v3(a.pos, b.pos, k), look: v3(a.look, b.look, k), fov: a.fov + (b.fov - a.fov) * k };
};
/** camera through several keys (smooth ease between each pair) */
export const camPath = (t: number, keys: { t: number; c: Cam }[]): Cam => {
  if (t <= keys[0].t) return keys[0].c;
  for (let i = 0; i + 1 < keys.length; i++) if (t <= keys[i + 1].t) return camMove(t, keys[i].t, keys[i + 1].t, keys[i].c, keys[i + 1].c);
  return keys[keys.length - 1].c;
};

export const Card: React.FC<{ at: number; out?: number; k: string; v: React.ReactNode; l?: string; w?: number; y?: number }> = ({ at, out = 999, k, v, l, w = 820, y = 1150 }) => (
  <InfoCard y={y} sub={k} value={v} label={l ?? ""} at={at} out={out} width={w} />
);

/** fade from black at the start of a sub-shot (soft cut) */
export const Fade: React.FC<{ t: number; at: number; len?: number; color?: string }> = ({ t, at, len = 0.35, color = "#000" }) => {
  const o = ip(t, [at, at + len], [1, 0]);
  if (t < at || o <= 0) return null;
  return <AbsoluteFill style={{ background: color, opacity: o }} />;
};

/** real archive photo, framed, with a "FOTO ASLI" tag + credit */
export const Photo: React.FC<{ src: string; at: number; out?: number; credit: string; caption?: string; y?: number; h?: number; rot?: number; x?: number; w?: number }> = ({
  src,
  at,
  out = 999,
  credit,
  caption,
  y = 470,
  h = 560,
  rot = -2,
  x = 90,
  w = 900,
}) => {
  const t = useT();
  const p = ip(t, [at, at + 0.5], [0, 1]) * ip(t, [out - 0.35, out], [1, 0]);
  if (p <= 0) return null;
  const z = ip(t, [at, out], [1.0, 1.06], (k) => k);
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, opacity: p, transform: `rotate(${rot}deg) translateY(${(1 - p) * 30}px)` }}>
      <div style={{ background: "#f4f1ea", padding: "14px 14px 16px", borderRadius: 6, boxShadow: "0 24px 60px rgba(0,0,0,0.55)" }}>
        <div style={{ width: "100%", height: h, overflow: "hidden", borderRadius: 2, position: "relative" }}>
          <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${z})` }} />
          <div style={{ position: "absolute", top: 14, left: 14, background: T.accent, color: T.ink, fontFamily: mono, fontWeight: 800, fontSize: 22, letterSpacing: 2, padding: "5px 12px", borderRadius: 4 }}>FOTO ASLI</div>
        </div>
        {caption ? <div style={{ fontFamily: grotesk, fontWeight: 700, fontSize: 32, color: "#1b1d21", marginTop: 10 }}>{caption}</div> : null}
        <div style={{ fontFamily: mono, fontSize: 16, color: "#6b6f76", marginTop: 4 }}>{credit}</div>
      </div>
    </div>
  );
};

/** "ILUSTRASI 3D" honesty tag */
export const Tag: React.FC<{ text?: string }> = ({ text = "REKONSTRUKSI 3D" }) => (
  <div style={{ position: "absolute", top: 268, left: 40, fontFamily: mono, fontWeight: 700, fontSize: 19, letterSpacing: 3, color: "rgba(255,255,255,0.9)", background: "rgba(17,20,24,0.6)", padding: "6px 14px", borderRadius: 8 }}>{text}</div>
);

/** big year stamp */
export const Year: React.FC<{ at: number; out?: number; text: string; y?: number }> = ({ at, out = 999, text, y = 360 }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.4], [0, 1]) * ip(t, [out - 0.3, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", right: 60, top: y, fontFamily: grotesk, fontWeight: 700, fontSize: 120, color: T.accent, opacity: p, letterSpacing: -2, textShadow: "0 6px 30px rgba(0,0,0,0.6)", transform: `scale(${0.9 + p * 0.1})` }}>{text}</div>
  );
};

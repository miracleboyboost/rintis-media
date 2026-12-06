import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { T, easeInOut, grotesk, ip, mono } from "../theme";

export const useT = () => useCurrentFrame() / useVideoConfig().fps;

/**
 * Real stock footage, full-bleed 9:16. The source is scaled to cover the frame;
 * `fx` (0..1) chooses the horizontal crop centre, optionally panning fx0 -> fx1.
 */
export const Clip: React.FC<{
  src: string;
  from?: number; // seconds into the source
  srcW: number;
  srcH: number;
  fx?: number;
  fx1?: number;
  fy?: number;
  zoom?: [number, number];
  dur: number; // seconds this clip is on screen (for pan/zoom timing)
  t0?: number; // scene-time when the clip starts
  filter?: string;
  rate?: number;
}> = ({ src, from = 0, srcW, srcH, fx = 0.5, fx1, fy = 0.5, zoom = [1, 1.06], dur, t0 = 0, filter = "", rate = 1 }) => {
  const t = useT();
  const { fps, width, height } = useVideoConfig();
  const k = ip(t, [t0, t0 + dur], [0, 1], (x) => x);
  const s = Math.max(width / srcW, height / srcH) * (zoom[0] + (zoom[1] - zoom[0]) * easeInOut(k));
  const w = srcW * s;
  const h = srcH * s;
  const cx = fx1 === undefined ? fx : fx + (fx1 - fx) * easeInOut(k);
  const left = Math.min(0, Math.max(width - w, width / 2 - cx * w));
  const top = Math.min(0, Math.max(height - h, height / 2 - fy * h));
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      <OffthreadVideo
        src={staticFile(src)}
        muted
        startFrom={Math.round(from * fps)}
        playbackRate={rate}
        style={{ position: "absolute", left, top, width: w, height: h, filter }}
      />
    </AbsoluteFill>
  );
};

/** real photo, full-bleed with slow push / pan (Ken Burns) */
export const Still: React.FC<{
  src: string;
  srcW: number;
  srcH: number;
  t0: number;
  dur: number;
  fx?: [number, number];
  fy?: [number, number];
  zoom?: [number, number];
  filter?: string;
}> = ({ src, srcW, srcH, t0, dur, fx = [0.5, 0.5], fy = [0.5, 0.5], zoom = [1, 1.08], filter = "" }) => {
  const t = useT();
  const { width, height } = useVideoConfig();
  const k = easeInOut(ip(t, [t0, t0 + dur], [0, 1], (x) => x));
  const s = Math.max(width / srcW, height / srcH) * (zoom[0] + (zoom[1] - zoom[0]) * k);
  const w = srcW * s;
  const h = srcH * s;
  const cx = fx[0] + (fx[1] - fx[0]) * k;
  const cy = fy[0] + (fy[1] - fy[0]) * k;
  const left = Math.min(0, Math.max(width - w, width / 2 - cx * w));
  const top = Math.min(0, Math.max(height - h, height / 2 - cy * h));
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      <Img src={staticFile(src)} style={{ position: "absolute", left, top, width: w, height: h, filter }} />
    </AbsoluteFill>
  );
};

/** cross-fade window helper: 1 inside [a,b], fading `f` seconds at both ends */
export const win = (t: number, a: number, b: number, f = 0.25) => ip(t, [a - f, a], [0, 1], (x) => x) * ip(t, [b, b + f], [1, 0], (x) => x);

/** small source/credit tag under the header */
export const SourceTag: React.FC<{ text: string; kind?: "FOTO ASLI" | "VIDEO ASLI" | "ILUSTRASI 3D"; at?: number; out?: number }> = ({ text, kind = "FOTO ASLI", at = 0, out = 999 }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.3], [0, 1]) * ip(t, [out - 0.25, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", top: 268, left: 40, display: "flex", gap: 10, alignItems: "center", opacity: p }}>
      <div style={{ fontFamily: mono, fontWeight: 800, fontSize: 19, letterSpacing: 2, background: kind === "ILUSTRASI 3D" ? "rgba(255,255,255,0.88)" : T.accent, color: T.ink, padding: "5px 11px", borderRadius: 6 }}>{kind}</div>
      {text ? <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 18, color: "rgba(255,255,255,0.92)", background: "rgba(0,0,0,0.45)", padding: "5px 11px", borderRadius: 6 }}>{text}</div> : null}
    </div>
  );
};

/** big centred statement / number */
export const BigText: React.FC<{ at: number; out?: number; top?: number; small?: string; big: React.ReactNode; sub?: string; size?: number; boxed?: boolean }> = ({ at, out = 999, top = 560, small, big, sub, size = 168, boxed = false }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.35], [0, 1]) * ip(t, [out - 0.3, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top, textAlign: "center", opacity: p, transform: `scale(${0.92 + 0.08 * p})` }}>
      <div style={boxed ? { display: "inline-block", background: "rgba(10,14,18,0.78)", borderRadius: 28, padding: "22px 46px 26px", boxShadow: "0 12px 40px rgba(0,0,0,0.35)" } : { display: "inline-block" }}>
      {small ? <div style={{ fontFamily: mono, fontWeight: 700, fontSize: 30, letterSpacing: 5, color: "rgba(255,255,255,0.9)", textShadow: "0 2px 12px rgba(0,0,0,0.8)" }}>{small}</div> : null}
      <div style={{ fontFamily: grotesk, fontWeight: 700, fontSize: size, lineHeight: 1, color: T.accent, letterSpacing: -3, textShadow: "0 8px 40px rgba(0,0,0,0.75)" }}>{big}</div>
      {sub ? <div style={{ fontFamily: grotesk, fontWeight: 600, fontSize: 44, color: "white", marginTop: 10, textShadow: "0 3px 18px rgba(0,0,0,0.85)" }}>{sub}</div> : null}
      </div>
    </div>
  );
};

/** red "✕" stamp */
export const Cross: React.FC<{ at: number; out?: number; label: string; top?: number }> = ({ at, out = 999, label, top = 700 }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.18], [0, 1]) * ip(t, [out - 0.2, out], [1, 0]);
  if (p <= 0) return null;
  const s = 1.35 - 0.35 * ip(t, [at, at + 0.18], [0, 1]);
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top, display: "flex", justifyContent: "center", opacity: p }}>
      <div style={{ transform: `scale(${s}) rotate(-6deg)`, border: "10px solid #ff3b3b", borderRadius: 20, padding: "8px 34px", fontFamily: grotesk, fontWeight: 700, fontSize: 110, color: "#ff3b3b", background: "rgba(0,0,0,0.35)", letterSpacing: 2, textShadow: "0 4px 20px rgba(0,0,0,0.6)" }}>
        ✕ {label}
      </div>
    </div>
  );
};

/** quick white flash for punchy cuts */
export const Flash: React.FC<{ at: number; len?: number; color?: string; peak?: number }> = ({ at, len = 0.22, color = "#fff", peak = 0.8 }) => {
  const t = useT();
  const o = ip(t, [at - 0.04, at, at + len], [0, peak, 0], (x) => x);
  if (o <= 0) return null;
  return <AbsoluteFill style={{ background: color, opacity: o }} />;
};

/** film grain + vignette for a cohesive, camera-like look */
export const Grade: React.FC = () => {
  const f = useCurrentFrame();
  const seed = f % 8;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.42) 100%)" }} />
      <Img src={staticFile(`grain/g${seed}.png`)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", opacity: 0.07, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};

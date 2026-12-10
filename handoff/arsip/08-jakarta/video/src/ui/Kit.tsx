import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AbsoluteFill, useCurrentFrame, useDelayRender, useVideoConfig, staticFile } from "remotion";
import { K, ip, mono, sans } from "../theme";

/* ==================================================================
   #08 style (user decision 8 Dec): full-screen picture, no cream header,
   small watermark, one-line captions with a yellow keyword,
   white pill labels with a coloured dot + thin leader line.
================================================================== */

const useT = () => useCurrentFrame() / useVideoConfig().fps;

/* small channel watermark, top-left */
export const Watermark: React.FC = () => (
  <div style={{ position: "absolute", left: 54, top: 118, display: "flex", alignItems: "center", gap: 8, opacity: 0.92, filter: "drop-shadow(0 2px 4px rgba(0,0,0,0.45))" }}>
    <svg width="30" height="30" viewBox="0 0 24 24">
      <circle cx="12" cy="12" r="10" fill="#4fb6d8" />
      <path d="M5 9c2-1 4 0 5 2s3 2 4 0 3-3 5-1M4 14c3 0 4 2 6 3s4-1 5-2 3-1 5 0" stroke="#3a9a62" strokeWidth="3" fill="none" strokeLinecap="round" />
    </svg>
    <span style={{ fontFamily: sans, fontWeight: 800, fontSize: 28, color: "white", letterSpacing: 0.2 }}>Kisah dari Bumi</span>
  </div>
);

/* ------------------------------------------------------------------
   Captions: ONE line, big white bold with dark outline, keywords yellow.
------------------------------------------------------------------- */
type Word = { w: string; s: number; e: number };

const MAX_CHARS = 20;
const norm = (s: string) => s.toLowerCase().replace(/[.,!?…]/g, "");
/** words painted yellow (normalised) */
const KEY = new Set([
  "daratan", "wal", "adhuna", "1996", "2000-an", "masuk", "milimeter", "tanahnya", "senti",
  "kempes", "spons", "rendah", "tanggul", "pipa", "delapan", "persen", "melambat", "2023", "empat",
  "terlambat", "belum", "menyedot",
]);
/** context rules: 'air' only in 'air tanah'/'air pipa', 'tanah' only after 'air', 'laut' only in the hook, 'dua puluh' before 'senti' */
const isKey = (ws: Word[], i: number) => {
  const n = norm(ws[i].w);
  const nx = norm(ws[i + 1]?.w ?? "");
  const pv = norm(ws[i - 1]?.w ?? "");
  if (n === "air") return nx === "tanah" || nx === "pipa";
  if (n === "tanah") return pv === "air";
  if (n === "laut") return i < 14;
  if (n === "dua") return nx === "puluh";
  if (n === "puluh") return pv === "dua" || pv === "delapan";
  return KEY.has(n);
};

const buildLines = (ws: Word[]) => {
  const lines: number[][] = [];
  let cur: number[] = [];
  const len = (l: number[]) => l.reduce((a, i) => a + ws[i].w.length + 1, 0);
  ws.forEach((w, i) => {
    if (cur.length && len(cur) + w.w.length > MAX_CHARS) {
      lines.push(cur);
      cur = [];
    }
    cur.push(i);
    const next = ws[i + 1];
    const end = /[.?!]$/.test(w.w) || (/,$/.test(w.w) && cur.length > 1) || (next && next.s - w.e > 0.35);
    if (end) {
      lines.push(cur);
      cur = [];
    }
  });
  if (cur.length) lines.push(cur);
  return lines;
};

export const Captions: React.FC = () => {
  const [ws, setWs] = useState<Word[] | null>(null);
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => delayRender("captions"));
  const t = useT();
  const load = useCallback(async () => {
    try {
      const res = await fetch(staticFile("words.json"));
      setWs(await res.json());
      continueRender(handle);
    } catch (e) {
      cancelRender(e);
    }
  }, [continueRender, cancelRender, handle]);
  useEffect(() => {
    load();
  }, [load]);
  const lines = useMemo(() => (ws ? buildLines(ws) : []), [ws]);
  if (!ws) return null;
  let idx = -1;
  for (let i = 0; i < lines.length; i++) if (ws[lines[i][0]].s - 0.05 <= t) idx = i;
  if (idx < 0) return null;
  const ln = lines[idx];
  const start = ws[ln[0]].s - 0.05;
  const end = ws[ln[ln.length - 1]].e;
  const nextStart = idx + 1 < lines.length ? ws[lines[idx + 1][0]].s - 0.05 : 1e9;
  const hide = Math.min(end + 0.9, nextStart);
  const a = Math.min(1, (t - start) / 0.08) * Math.max(0, Math.min(1, 1 - (t - hide) / 0.15));
  if (a <= 0) return null;
  const pop = 1 + 0.06 * Math.max(0, 1 - (t - start) / 0.12);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: 30, right: 30, top: 1400, display: "flex", justifyContent: "center", opacity: a, transform: `scale(${pop})` }}>
        <div style={{ display: "flex", gap: 16, whiteSpace: "nowrap" }}>
          {ln.map((i) => {
            const w = ws[i];
            const said = w.s <= t + 0.03;
            const key = isKey(ws, i);
            return (
              <span
                key={i}
                style={{
                  fontFamily: sans,
                  fontWeight: 800,
                  fontSize: 70,
                  letterSpacing: -1,
                  color: key ? K.yellow : "white",
                  opacity: said ? 1 : 0.55,
                  WebkitTextStroke: "10px rgba(10,12,14,0.92)",
                  paintOrder: "stroke fill",
                  filter: "drop-shadow(0 4px 8px rgba(0,0,0,0.5))",
                }}
              >
                {w.w}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------
   Pill label: white pill, coloured dot, thin leader line, ring on the target.
   (x, y) = target on the picture (px); pill sits at target + (dx, dy).
------------------------------------------------------------------- */
export const Pill: React.FC<{
  text: string;
  sub?: string;
  at: number;
  out?: number;
  x: number;
  y: number;
  dx?: number;
  dy?: number;
  dot?: string;
  size?: number;
}> = ({ text, sub, at, out = 999, x, y, dx = 0, dy = -170, dot = K.cyan, size = 38 }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.25], [0, 1]) * ip(t, [out - 0.2, out], [1, 0]);
  if (p <= 0) return null;
  const line = ip(t, [at, at + 0.3], [0, 1]);
  const half = (Math.max(text.length * size * 0.6, (sub?.length ?? 0) * size * 0.5) + 80) / 2;
  const px = Math.max(half + 30, Math.min(1080 - half - 30, x + dx));
  const py = Math.max(260, Math.min(1320, y + dy));
  const lx = px + (x - px) * line;
  const ly = py + (y - py) * line;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: p }}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <line x1={px} y1={py} x2={lx} y2={ly} stroke={dot} strokeWidth={3.5} />
        <circle cx={x} cy={y} r={14 * line} fill="none" stroke={dot} strokeWidth={4} />
        <circle cx={x} cy={y} r={5 * line} fill={dot} />
      </svg>
      <div
        style={{
          position: "absolute",
          left: px,
          top: py,
          transform: `translate(-50%, -50%) scale(${0.85 + 0.15 * p})`,
          background: "rgba(255,255,255,0.96)",
          borderRadius: 999,
          padding: sub ? "10px 26px 12px 20px" : "9px 26px 11px 20px",
          display: "flex",
          alignItems: "center",
          gap: 14,
          boxShadow: "0 6px 18px rgba(0,0,0,0.35)",
          whiteSpace: "nowrap",
        }}
      >
        <span style={{ width: size * 0.42, height: size * 0.42, borderRadius: "50%", background: dot, flex: "none" }} />
        <span style={{ display: "flex", flexDirection: "column", lineHeight: 1.05 }}>
          <span style={{ fontFamily: sans, fontWeight: 800, fontSize: size, color: K.ink }}>{text}</span>
          {sub ? <span style={{ fontFamily: mono, fontWeight: 600, fontSize: size * 0.6, color: "#4b555c", marginTop: 3 }}>{sub}</span> : null}
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* big number: yellow, dark outline, sub in a white pill */
export const BigNum: React.FC<{ at: number; out?: number; num: string; unit?: string; sub?: string; top?: number; color?: string; size?: number }> = ({
  at,
  out = 999,
  num,
  unit,
  sub,
  top = 330,
  color = K.yellow,
  size = 200,
}) => {
  const t = useT();
  const p = ip(t, [at, at + 0.25], [0, 1]) * ip(t, [out - 0.25, out], [1, 0]);
  if (p <= 0) return null;
  const pop = 1 + 0.12 * Math.sin(Math.min(1, (t - at) / 0.3) * Math.PI);
  const stroke = { WebkitTextStroke: `${Math.round(size * 0.07)}px #12171a`, paintOrder: "stroke fill" as const };
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top, display: "flex", flexDirection: "column", alignItems: "center", opacity: p }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: 10, transform: `scale(${pop})` }}>
        <span style={{ fontFamily: sans, fontWeight: 800, fontSize: size, lineHeight: 1, letterSpacing: -4, color, ...stroke, filter: "drop-shadow(0 6px 10px rgba(0,0,0,0.35))" }}>{num}</span>
        {unit ? <span style={{ fontFamily: sans, fontWeight: 800, fontSize: size * 0.4, color, ...stroke, WebkitTextStroke: `${Math.round(size * 0.035)}px #12171a` }}>{unit}</span> : null}
      </div>
      {sub ? (
        <div style={{ marginTop: 14, background: "rgba(255,255,255,0.96)", color: K.ink, fontFamily: sans, fontWeight: 800, fontSize: 34, padding: "8px 24px 10px", borderRadius: 999, whiteSpace: "nowrap", boxShadow: "0 6px 18px rgba(0,0,0,0.3)" }}>
          {sub}
        </div>
      ) : null}
    </div>
  );
};

/* small source tag under the watermark */
export const Source: React.FC<{ text: string; at?: number; out?: number }> = ({ text, at = 0.1, out = 999 }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.25], [0, 1]) * ip(t, [out - 0.2, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 56, top: 168, opacity: p * 0.95, fontFamily: mono, fontWeight: 600, fontSize: 22, letterSpacing: 1, color: "white", textShadow: "0 2px 4px rgba(0,0,0,0.8)" }}>
      {text}
    </div>
  );
};

/* soft vignette only (dark edges, never white) */
export const Grade: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none", background: "radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 60%, rgba(0,0,0,0.22) 100%)" }} />
);

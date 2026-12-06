import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useDelayRender, useVideoConfig } from "remotion";
import { K, ip, mono, sans } from "../theme";

const useT = () => useCurrentFrame() / useVideoConfig().fps;

/* ------------------------------------------------------------------
   Header: cream band, mono kicker, bold title with green keyword,
   channel pill on the right. Hard edge (no white fade into the picture).
------------------------------------------------------------------- */
export const Header: React.FC<{ kicker: string; title: readonly [string, string]; instant?: boolean }> = ({ kicker, title, instant = false }) => {
  const f = useCurrentFrame();
  const a = instant ? 1 : ip(f, [0, 6], [0, 1]);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 0,
          height: 290,
          background: K.cream,
          boxShadow: "0 2px 0 rgba(28,35,32,0.18)",
        }}
      />
      <div style={{ position: "absolute", left: 86, top: 150, right: 330, opacity: a, transform: `translateY(${(1 - a) * 6}px)` }}>
        <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 25, letterSpacing: 2.5, color: K.grey, whiteSpace: "nowrap" }}>{kicker}</div>
      </div>
      <div style={{ position: "absolute", left: 86, top: 192, right: 60, opacity: a, transform: `translateY(${(1 - a) * 8}px)` }}>
        <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 54, letterSpacing: -1, color: K.ink, whiteSpace: "nowrap" }}>
          {title[0]}
          <span style={{ color: K.green }}>{title[1]}</span>
        </div>
      </div>
      <Logo />
    </AbsoluteFill>
  );
};

const Logo: React.FC = () => (
  <div
    style={{
      position: "absolute",
      right: 70,
      top: 138,
      display: "flex",
      alignItems: "center",
      gap: 8,
      background: "#26302b",
      borderRadius: 12,
      padding: "7px 10px 7px 12px",
      fontFamily: sans,
      fontWeight: 700,
      fontSize: 24,
      color: "white",
      boxShadow: "0 2px 6px rgba(0,0,0,0.15)",
    }}
  >
    <svg width="22" height="22" viewBox="0 0 24 24">
      <circle cx="12" cy="12" r="10" fill="#4fb6d8" />
      <path d="M5 9c2-1 4 0 5 2s3 2 4 0 3-3 5-1M4 14c3 0 4 2 6 3s4-1 5-2 3-1 5 0" stroke="#3a9a62" strokeWidth="3" fill="none" strokeLinecap="round" />
    </svg>
    <span>Kisah dari</span>
    <span style={{ background: K.green, borderRadius: 6, padding: "0 7px" }}>Bumi</span>
  </div>
);

/* ------------------------------------------------------------------
   Captions: two lines max, each line on a dark rounded box,
   the word being spoken gets a green underline.
------------------------------------------------------------------- */
type Word = { text: string; fromMs: number; toMs: number };

const MAX_CHARS = 26;

const buildPages = (words: Word[]) => {
  // split into phrases at sentence/comma ends, then into pages of <= 2 lines
  const pages: Word[][][] = [];
  let lines: Word[][] = [];
  let line: Word[] = [];
  const len = (l: Word[]) => l.reduce((n, w) => n + w.text.length + 1, 0);
  const flushLine = () => {
    if (line.length) lines.push(line);
    line = [];
  };
  const flushPage = () => {
    flushLine();
    if (lines.length) pages.push(lines);
    lines = [];
  };
  words.forEach((w, i) => {
    if (len(line) + w.text.length > MAX_CHARS) {
      flushLine();
      if (lines.length === 2) flushPage();
    }
    line.push(w);
    const end = /[.?!…]$/.test(w.text) || w.text.endsWith("...");
    const next = words[i + 1];
    const pause = next ? next.fromMs - w.toMs > 380 : true;
    if (end || (pause && /,$/.test(w.text) && lines.length === 1)) flushPage();
  });
  flushPage();
  return pages;
};

export const Captions: React.FC = () => {
  const [words, setWords] = useState<Word[] | null>(null);
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => delayRender("captions"));
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const load = useCallback(async () => {
    try {
      const res = await fetch(staticFile("words.json"));
      setWords(await res.json());
      continueRender(handle);
    } catch (e) {
      cancelRender(e);
    }
  }, [continueRender, cancelRender, handle]);
  useEffect(() => {
    load();
  }, [load]);
  const pages = useMemo(() => (words ? buildPages(words) : []), [words]);
  const ms = (f / fps) * 1000;
  let idx = -1;
  for (let i = 0; i < pages.length; i++) if (pages[i][0][0].fromMs - 60 <= ms) idx = i;
  if (idx < 0) return null;
  const page = pages[idx];
  const start = page[0][0].fromMs - 60;
  const lastLine = page[page.length - 1];
  const end = lastLine[lastLine.length - 1].toMs;
  // fade the caption out once the voice has been silent for a while (clean closing beat)
  const a = Math.min(1, (ms - start) / 90) * Math.max(0, Math.min(1, 1 - (ms - end - 1200) / 350));
  if (a <= 0) return null;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: 40, right: 40, top: 1452, display: "flex", flexDirection: "column", alignItems: "center", gap: 10, opacity: a }}>
        {page.map((ln, li) => (
          <div key={li} style={{ background: K.box, borderRadius: 16, padding: "4px 20px 8px", display: "flex", gap: 14, whiteSpace: "nowrap" }}>
            {ln.map((w, wi) => {
              const active = w.fromMs <= ms + 30 && ms < w.toMs + 120;
              return (
                <span
                  key={wi}
                  style={{
                    fontFamily: sans,
                    fontWeight: 800,
                    fontSize: 58,
                    letterSpacing: -0.5,
                    color: "white",
                    textDecoration: active ? "underline" : "none",
                    textDecorationColor: K.greenLite,
                    textDecorationThickness: 6,
                    textUnderlineOffset: 9,
                    textShadow: "0 2px 4px rgba(0,0,0,0.35)",
                  }}
                >
                  {w.text}
                </span>
              );
            })}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------
   Object label: pill + leader line + dot (target in screen px)
------------------------------------------------------------------- */
export type LabelTone = "dark" | "red" | "blue" | "orange" | "green";
const TONE: Record<LabelTone, string> = { dark: "rgba(28,35,32,0.9)", red: K.red, blue: K.blue, orange: K.orange, green: K.green };

export const Label: React.FC<{
  text: string;
  at: number;
  out?: number;
  x: number; // pill anchor (centre-x)
  y: number; // pill centre-y
  to?: { x: number; y: number } | null; // point on the object
  tone?: LabelTone;
  cross?: boolean;
  size?: number;
}> = ({ text, at, out = 999, x, y, to, tone = "dark", cross = false, size = 30 }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.22], [0, 1]) * ip(t, [out - 0.2, out], [1, 0]);
  if (p <= 0) return null;
  const s = 0.85 + 0.15 * p;
  // keep the pill fully on screen (approximate width from the text)
  const half = (text.length * size * 0.64 + 40 + (cross ? size * 1.4 : 0)) / 2;
  x = Math.max(half + 28, Math.min(1080 - half - 28, x));
  y = Math.max(440, Math.min(1400, y));
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: p }}>
      {to ? (
        <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
          <line x1={x} y1={y} x2={to.x} y2={to.y} stroke="rgba(25,30,28,0.85)" strokeWidth={3} />
          <circle cx={to.x} cy={to.y} r={8} fill={tone === "dark" ? "#20302a" : TONE[tone]} stroke="white" strokeWidth={3} />
        </svg>
      ) : null}
      <div
        style={{
          position: "absolute",
          left: x,
          top: y,
          transform: `translate(-50%, -50%) scale(${s})`,
          background: TONE[tone],
          color: "white",
          fontFamily: sans,
          fontWeight: 800,
          fontSize: size,
          letterSpacing: 0.2,
          padding: "6px 16px 7px",
          borderRadius: 10,
          whiteSpace: "nowrap",
          border: "2px solid rgba(255,255,255,0.85)",
          boxShadow: "0 3px 10px rgba(0,0,0,0.25)",
          display: "flex",
          alignItems: "center",
          gap: 10,
        }}
      >
        {cross ? (
          <span style={{ display: "inline-flex", width: size * 1.05, height: size * 1.05, borderRadius: "50%", background: "white", color: K.red, alignItems: "center", justifyContent: "center", fontSize: size * 0.8, fontWeight: 900 }}>✕</span>
        ) : null}
        <span style={cross ? { textDecoration: "line-through", textDecorationThickness: 4 } : undefined}>{text}</span>
      </div>
    </AbsoluteFill>
  );
};

/* data / source tag: white pill, mono */
export const DataTag: React.FC<{ text: string; at?: number; out?: number; top?: number }> = ({ text, at = 0.1, out = 999, top = 392 }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.25], [0, 1]) * ip(t, [out - 0.2, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: 60,
        top,
        opacity: p,
        background: "rgba(255,255,255,0.95)",
        border: "2px solid #1d2420",
        borderRadius: 10,
        padding: "5px 14px",
        fontFamily: mono,
        fontWeight: 700,
        fontSize: 23,
        letterSpacing: 1.5,
        color: "#111",
        whiteSpace: "nowrap",
      }}
    >
      {text}
    </div>
  );
};

/* big number with heavy outline, small unit and sub pill */
export const BigNum: React.FC<{
  at: number;
  out?: number;
  num: string;
  unit?: string;
  sub?: string;
  top?: number;
  color?: string;
  size?: number;
}> = ({ at, out = 999, num, unit, sub, top = 440, color = K.yellow, size = 190 }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.25], [0, 1]) * ip(t, [out - 0.25, out], [1, 0]);
  if (p <= 0) return null;
  const pop = 1 + 0.12 * Math.sin(Math.min(1, (t - at) / 0.3) * Math.PI);
  const stroke = { WebkitTextStroke: `${Math.round(size * 0.075)}px #1b211e`, paintOrder: "stroke fill" as const };
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top, display: "flex", flexDirection: "column", alignItems: "center", opacity: p }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: 8, transform: `scale(${pop})` }}>
        <span style={{ fontFamily: sans, fontWeight: 800, fontSize: size, lineHeight: 1, letterSpacing: -4, color, ...stroke, filter: "drop-shadow(0 6px 10px rgba(0,0,0,0.3))" }}>{num}</span>
        {unit ? <span style={{ fontFamily: sans, fontWeight: 800, fontSize: size * 0.42, color, ...stroke, WebkitTextStroke: `${Math.round(size * 0.04)}px #1b211e` }}>{unit}</span> : null}
      </div>
      {sub ? (
        <div style={{ marginTop: 10, background: "rgba(28,35,32,0.88)", color: "white", fontFamily: sans, fontWeight: 800, fontSize: 32, padding: "6px 18px 8px", borderRadius: 10, whiteSpace: "nowrap" }}>{sub}</div>
      ) : null}
    </div>
  );
};

/* comment-style call to action box */
export const CommentBox: React.FC<{ at: number; text: string; top?: number }> = ({ at, text, top = 1300 }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.3], [0, 1]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 70, right: 70, top, opacity: p, transform: `translateY(${(1 - p) * 20}px)`, background: "white", borderRadius: 14, padding: "14px 20px", display: "flex", gap: 14, alignItems: "center", boxShadow: "0 6px 20px rgba(0,0,0,0.25)" }}>
      <span style={{ fontSize: 34 }}>💬</span>
      <span style={{ fontFamily: sans, fontWeight: 700, fontSize: 30, color: K.ink }}>{text}</span>
    </div>
  );
};

/* a very soft vignette only (the template is clean, no grain) */
export const Grade: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none", background: "radial-gradient(ellipse at 50% 55%, rgba(0,0,0,0) 62%, rgba(0,0,0,0.18) 100%)" }} />
);

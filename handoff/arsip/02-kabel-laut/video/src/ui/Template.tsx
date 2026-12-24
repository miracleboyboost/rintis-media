import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { EPISODE, FPS, SCENES, T, grotesk, ip, mono } from "../theme";

/** thin progress line at the very top (theme accent) */
export const ChapterBar: React.FC = () => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const total = SCENES[SCENES.length - 1].to;
  return (
    <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 8, background: "rgba(0,0,0,0.25)" }}>
      <div style={{ width: `${Math.min(1, t / total) * 100}%`, height: "100%", background: T.accent }} />
    </div>
  );
};

/** Dunia Vibe Tech header: slanted ribbon in the topic colour, number tab, title with accent block */
export const Header: React.FC<{ index: number; kicker: string; title: readonly [string, string]; dark?: boolean }> = ({ index, kicker, title }) => {
  const f = useCurrentFrame();
  const p = ip(f, [0, 12], [0, 1]);
  const hl = ip(f, [6, 18], [0, 1]);
  return (
    <div style={{ position: "absolute", top: 92, left: -30, opacity: p, translate: `${(1 - p) * -80}px 0px` }}>
      <div style={{ display: "flex", alignItems: "stretch", transform: "skewX(-10deg)", boxShadow: "0 14px 40px rgba(0,0,0,0.28)" }}>
        <div style={{ background: T.accent, color: T.ink, fontFamily: mono, fontWeight: 800, fontSize: 34, padding: "0 22px 0 60px", display: "flex", alignItems: "center" }}>
          <span style={{ transform: "skewX(10deg)", fontSize: 28, letterSpacing: 1 }}>KISAH #{String(EPISODE).padStart(2, "0")}</span>
        </div>
        <div style={{ background: "rgba(17,20,24,0.92)", padding: "16px 34px 20px 28px" }}>
          <div style={{ transform: "skewX(10deg)" }}>
            <div style={{ fontFamily: mono, fontWeight: 700, fontSize: 22, letterSpacing: 3, color: "rgba(255,255,255,0.72)" }}>{kicker}</div>
            <div style={{ fontFamily: grotesk, fontWeight: 700, fontSize: 64, lineHeight: 1.05, color: "white", marginTop: 4, whiteSpace: "nowrap" }}>
              {title[0]}
              <span style={{ color: T.ink, padding: "0 10px", backgroundImage: `linear-gradient(${T.accent}, ${T.accent})`, backgroundRepeat: "no-repeat", backgroundSize: `${hl * 100}% 100%`, borderRadius: 6 }}>{title[1]}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

/** Label tag: topic-coloured box, dashed leader, pulsing accent dot on the object */
export const Callout: React.FC<{
  anchor: { x: number; y: number };
  label: string;
  sub?: string;
  dx?: number;
  dy?: number;
  at?: number;
  out?: number;
  color?: string;
}> = ({ anchor, label, sub, dx = 160, dy = -120, at = 0, out = 999 }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const a = at * fps;
  const vis = ip(f, [out * fps - 8, out * fps], [1, 0]);
  const dot = ip(f, [a, a + 8], [0, 1]);
  const line = ip(f, [a + 4, a + 14], [0, 1]);
  const box = ip(f, [a + 10, a + 20], [0, 1]);
  const pulse = ((f - a) / fps) % 1.2 / 1.2;
  if (anchor.x + dx > 760) dx = -Math.abs(dx);
  if (anchor.x + dx < 320) dx = Math.abs(dx);
  const ex = anchor.x + dx;
  const ey = Math.max(400, Math.min(1150, anchor.y + dy));
  dy = ey - anchor.y;
  const right = dx >= 0;
  return (
    <div style={{ position: "absolute", inset: 0, opacity: vis, pointerEvents: "none" }}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <line x1={anchor.x} y1={anchor.y} x2={anchor.x + dx * line} y2={anchor.y + dy * line} stroke="white" strokeWidth={3.5} strokeDasharray="10 7" style={{ filter: "drop-shadow(0 2px 3px rgba(0,0,0,0.6))" }} />
        <circle cx={anchor.x} cy={anchor.y} r={(10 + pulse * 18) * dot} fill="none" stroke={T.accent} strokeWidth={4} opacity={1 - pulse} />
        <circle cx={anchor.x} cy={anchor.y} r={8 * dot} fill={T.accent} stroke="white" strokeWidth={3} />
      </svg>
      <div
        style={{
          position: "absolute",
          left: ex,
          top: ey,
          translate: right ? "0 -50%" : "-100% -50%",
          opacity: box,
          scale: ip(f, [a + 10, a + 20], [0.85, 1]),
          background: "rgba(17,20,24,0.9)",
          borderRadius: 12,
          padding: "8px 18px 10px",
          boxShadow: "0 10px 26px rgba(0,0,0,0.35)",
          borderLeft: `6px solid ${T.accent}`,
          whiteSpace: "nowrap",
        }}
      >
        {sub ? <div style={{ fontFamily: mono, fontWeight: 700, fontSize: 18, color: "rgba(255,255,255,0.7)", letterSpacing: 2 }}>{sub}</div> : null}
        <div style={{ fontFamily: grotesk, fontWeight: 700, fontSize: 38, color: "white", lineHeight: 1.1 }}>{label}</div>
      </div>
    </div>
  );
};

/** compact stat card in the topic colour */
export const InfoCard: React.FC<{
  x?: number;
  y: number;
  icon?: React.ReactNode;
  value: React.ReactNode;
  label: string;
  sub?: string;
  at?: number;
  out?: number;
  width?: number;
}> = ({ x = 70, y, value, label, sub, at = 0, out = 999, width = 600 }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const a = at * fps;
  const p = ip(f, [a, a + 12], [0, 1]) * ip(f, [out * fps - 8, out * fps], [1, 0]);
  return (
    <div style={{ position: "absolute", left: x, top: y, maxWidth: width, padding: "16px 26px 18px", background: "rgba(17,20,24,0.88)", borderRadius: 18, borderLeft: `8px solid ${T.accent}`, boxShadow: "0 16px 40px rgba(0,0,0,0.3)", opacity: p, translate: `${(1 - p) * -40}px 0px` }}>
      {sub ? <div style={{ fontFamily: mono, fontWeight: 700, fontSize: 20, color: "rgba(255,255,255,0.7)", letterSpacing: 2 }}>{sub}</div> : null}
      <div style={{ fontFamily: grotesk, fontWeight: 700, fontSize: 60, color: T.accent, lineHeight: 1.05 }}>{value}</div>
      <div style={{ fontFamily: grotesk, fontWeight: 500, fontSize: 30, color: "white", marginTop: 2 }}>{label}</div>
    </div>
  );
};

/** Corner technical stamp (adds "documentary" realism) */
/** Corner technical stamp — disabled: it collided with the platform caption area */
export const Stamp: React.FC<{ text: string; dark?: boolean }> = () => null;

export const Icon = {
  calendar: (
    <svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="#15171c" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="4" width="18" height="18" rx="2" />
      <path d="M16 2v4M8 2v4M3 10h18" />
    </svg>
  ),
  target: (
    <svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="#15171c" strokeWidth="2.2">
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="5" />
      <circle cx="12" cy="12" r="1.5" fill="#15171c" />
    </svg>
  ),
  globe: (
    <svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="#15171c" strokeWidth="2.2">
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18" />
    </svg>
  ),
  robot: (
    <svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="#15171c" strokeWidth="2.2" strokeLinecap="round">
      <rect x="5" y="8" width="14" height="11" rx="2" />
      <path d="M12 4v4M9 13h.01M15 13h.01M9 16h6" />
    </svg>
  ),
  spark: (
    <svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="#15171c" strokeWidth="2.2" strokeLinecap="round">
      <path d="M12 2v5M12 17v5M2 12h5M17 12h5M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3" />
    </svg>
  ),
};

export const DarkVignette: React.FC<{ amount?: number }> = ({ amount = 0.35 }) => (
  <AbsoluteFill
    style={{
      background: `linear-gradient(180deg, rgba(0,0,0,${amount}) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 58%, rgba(0,0,0,${amount + 0.15}) 100%)`,
      pointerEvents: "none",
    }}
  />
);

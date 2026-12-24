import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { K, ip, mono, sans } from "./theme";
import { BigNum, DataTag, Label } from "./ui/Kit";
import { project } from "./k3d/core";
import { ll2v } from "./k3d/earth";
import { detailCam, hookCam, satriaCam, sepCam, sepDx } from "./k3d/scenes/space";
import { GEO, LEO, MEO, QUIZ_T, R, coverCam, llPts, orbitCam, orbitSpin, quizCam, ringPts, satPos, seen, PALAPA_LON } from "./k3d/scenes/globe";

const useT = () => useCurrentFrame() / useVideoConfig().fps;
type P3 = [number, number, number];

/** crisp polyline (visible parts only), drawn up to fraction `upto` */
const GeoLine: React.FC<{ pts: P3[]; upto?: number; color?: string; width?: number; dash?: string; opacity?: number }> = ({ pts, upto = 1, color = K.yellow, width = 6, dash, opacity = 1 }) => {
  const m = Math.max(2, Math.floor(pts.length * upto));
  const segs: string[] = [];
  let cur = "";
  for (let i = 0; i < m; i++) {
    const p = pts[i];
    if (p[2]) cur += (cur ? " L " : "M ") + p[0].toFixed(1) + " " + p[1].toFixed(1);
    else if (cur) {
      segs.push(cur);
      cur = "";
    }
  }
  if (cur) segs.push(cur);
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity }}>
      {segs.map((d, i) => (
        <g key={i}>
          <path d={d} stroke="rgba(14,18,16,0.8)" strokeWidth={width + 5} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={dash} />
          <path d={d} stroke={color} strokeWidth={width} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={dash} />
        </g>
      ))}
    </svg>
  );
};

/** ring drawn starting from the point nearest the camera */
const ringFrom = (r: number, cam: ReturnType<typeof quizCam>, lon0: number) => {
  const pts = ringPts(r, cam, 360);
  const i0 = Math.round((((lon0 % 360) + 360) % 360));
  return [...pts.slice(i0), ...pts.slice(1, i0 + 1)];
};

/** Palapa footprint (simplified ellipse over the archipelago) */
const FOOT: [number, number][] = Array.from({ length: 181 }, (_, i) => {
  const a = (i / 180) * Math.PI * 2;
  return [118 + 27 * Math.cos(a), -2.5 + 11.5 * Math.sin(a)];
});

const xy = (p: P3) => ({ x: p[0], y: p[1] });

/** answer option row: coloured swatch + text */
const Legend: React.FC<{ text: string; color: string; at: number; y: number }> = ({ text, color, at, y }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.25], [0, 1]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: y, display: "flex", justifyContent: "center", opacity: p, transform: `translateY(${(1 - p) * 20}px)` }}>
      <div style={{ display: "flex", alignItems: "center", gap: 18, background: "rgba(22,30,27,0.88)", borderRadius: 16, padding: "14px 30px", border: "2px solid rgba(255,255,255,0.18)" }}>
        <div style={{ width: 44, height: 8, borderRadius: 4, background: color }} />
        <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 44, color: "white", letterSpacing: 1 }}>{text}</div>
      </div>
    </div>
  );
};

/** quote card for the oath */
const Quote: React.FC<{ at: number; line: string; sub: string; note: string }> = ({ at, line, sub, note }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.35], [0, 1]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top: 330, opacity: p, transform: `translateY(${(1 - p) * 24}px)` }}>
      <div style={{ background: "rgba(20,14,9,0.9)", border: "2px solid rgba(255,212,59,0.55)", borderRadius: 22, padding: "30px 36px" }}>
        <div style={{ fontFamily: sans, fontWeight: 800, fontStyle: "italic", fontSize: 46, lineHeight: 1.22, color: K.yellow }}>{line}</div>
        <div style={{ marginTop: 16, fontFamily: sans, fontWeight: 600, fontSize: 34, lineHeight: 1.3, color: "#f2f0e9" }}>{sub}</div>
        <div style={{ marginTop: 18, fontFamily: mono, fontWeight: 700, fontSize: 22, letterSpacing: 2, color: "rgba(242,240,233,0.65)" }}>{note}</div>
      </div>
    </div>
  );
};

export const OVERLAYS: Record<string, React.FC<{ t0: number }>> = {
  Hook: () => {
    const t = useT();
    const p = project([0, 0.55, 0], hookCam(t));
    return <Label text="PALAPA A1 · 1976" at={2.4} x={p[0]} y={p[1] + 330} to={{ x: p[0], y: p[1] + 200 }} tone="dark" />;
  },
  Islands: ({ t0 }) => <BigNum at={8.4 - t0} num="17.000+" unit="pulau" sub="DARI SABANG SAMPAI MERAUKE" top={470} size={170} />,
  Pad: () => <DataTag text="8 JULI 1976 · 19.31 WAKTU FLORIDA" at={0.3} />,
  Sep: ({ t0 }) => {
    const t = useT();
    const p = project([0.46 + sepDx(t) + 2.75, 0, 0], sepCam(t));
    return <Label text="PALAPA A1" at={35.98 - t0} x={p[0]} y={p[1] + 250} to={xy(p)} tone="green" />;
  },
  Oath: ({ t0 }) => (
    <>
      <DataTag text="ILUSTRASI NASKAH LONTAR" at={0.3} />
      <Quote at={39.2 - t0} line="“Lamun huwus kalah Nusantara, isun amukti palapa.”" sub="Kalau Nusantara sudah bersatu, barulah aku berhenti puasa." note="SUMPAH PALAPA · GAJAH MADA · 1334" />
    </>
  ),
  Detail: ({ t0 }) => {
    const t = useT();
    const cam = detailCam(t);
    const d = project([0.62, 0.1, 0.72], cam);
    const a = project([0, 1.84, 0.12], cam);
    return (
      <>
        <Label text="SEL SURYA, BERPUTAR" at={46.62 - t0} out={49.5 - t0} x={d[0] - 120} y={Math.min(1380, d[1] + 260)} to={xy(d)} tone="dark" />
        <Label text="ANTENA → INDONESIA" at={50.7 - t0} x={a[0] - 80} y={Math.min(1380, Math.max(420, a[1] - 230))} to={xy(a)} tone="green" />
      </>
    );
  },
  Quiz: () => {
    const t = useT();
    const cam = quizCam(t);
    const rings: [string, number, number, string, number][] = [
      ["A · 400 KM", LEO, QUIZ_T.A, "#7cc4ff", QUIZ_T.B],
      ["B · 3.600 KM", MEO, QUIZ_T.B, K.orange, QUIZ_T.C],
      ["C · 36.000 KM", GEO, QUIZ_T.C, K.yellow, QUIZ_T.C + 1.8],
    ];
    const lg = QUIZ_T.C + 1.8;
    return (
      <>
        {rings.map(([txt, r, at, col, out]) => {
          const k = ip(t, [at - 0.1, at + 0.9], [0, 1]);
          if (k <= 0) return null;
          const front = project(ll2v(112, 0, r), cam);
          return (
            <React.Fragment key={txt}>
              <GeoLine pts={ringFrom(r, cam, 112)} upto={k} color={col} width={5} />
              <Label text={txt} at={at + 0.15} out={out} x={front[0]} y={Math.min(1380, front[1] + 70)} tone="dark" size={34} />
            </React.Fragment>
          );
        })}
        {rings.map(([txt, , , col], i) => (
          <Legend key={txt} text={txt} color={col} at={lg + i * 0.12} y={1650 + i * 88} />
        ))}
      </>
    );
  },
  Orbit: ({ t0 }) => {
    const t = useT();
    const cam = orbitCam(t);
    const sp = satPos(t);
    const sub = ll2v(PALAPA_LON + (orbitSpin(t) * 180) / Math.PI, 0, R);
    const s = project(sp, cam);
    const g = project(sub, cam);
    const lineVis = s[2] && seen(sp, cam) && seen(sub, cam);
    const kEnd = ip(t, [10.2, 11.0], [0, 1]);
    return (
      <>
        <GeoLine pts={ringPts(GEO, cam)} color={K.yellow} width={4} dash="16 12" opacity={ip(t, [0, 0.4], [0, 1]) * (1 - kEnd)} />
        {lineVis ? <GeoLine pts={[[s[0], s[1], 1], [g[0], g[1], 1]]} color={K.yellow} width={4} opacity={1 - kEnd} /> : null}
        {s[2] && seen(sp, cam) ? <Label text="PALAPA A1" at={0.5} out={10.4} x={s[0]} y={s[1] - 110} to={xy(s)} tone="dark" /> : null}
        <BigNum at={55.66 - 53.98} out={6.2} num="36.000" unit="km" sub="DI ATAS KHATULISTIWA" top={470} size={160} />
        <DataTag text="1 PUTARAN = 24 JAM, SAMA DENGAN BUMI" at={6.6} out={10.4} top={1690} />
        {kEnd > 0 ? <GeoLine pts={llPts(FOOT, cam, (orbitSpin(t) * 180) / Math.PI)} upto={kEnd} color={K.yellow} width={5} /> : null}
        {kEnd > 0 ? <Label text="SELURUH NUSANTARA TERJANGKAU" at={64.9 - t0} x={540} y={1720} tone="green" /> : null}
      </>
    );
  },
  Ground: () => <Label text="STASIUN BUMI SKSD PALAPA" at={0.5} x={540} y={1720} tone="dark" />,
  Cover: () => {
    const t = useT();
    const cam = coverCam(t);
    const c = project(ll2v(118, -2.5, R), cam);
    return (
      <>
        <GeoLine pts={llPts(FOOT, cam)} upto={ip(t, [0.2, 1.2], [0, 1])} color={K.yellow} width={5} />
        <Label text="INDONESIA" at={1.0} x={c[0]} y={c[1] + 330} to={xy(c)} tone="red" />
      </>
    );
  },
  Satria: ({ t0 }) => {
    const t = useT();
    const p = project([0, 0, 0], satriaCam(t));
    return (
      <>
        <Label text="SATRIA-1 · 146° BT" at={81.8 - t0} x={p[0]} y={p[1] + 300} to={xy(p)} tone="green" />
        <DataTag text="INTERNET UNTUK SEKOLAH & PUSKESMAS" at={83.4 - t0} top={1690} />
      </>
    );
  },
};

import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono, sans } from "./theme";
import { BigNum, Label } from "./ui/Kit";

const useT = () => useCurrentFrame() / useVideoConfig().fps;

/* ------------------------------------------------------------------
   Blender shots rendered on Colab (L4). ext_K1 is a re-framed full-res still
   with a slow push (near top-down aerial, the camera barely moves).
------------------------------------------------------------------- */
const STILLS: Record<string, { file: string; s0: number; s1: number }> = {
  ext_K1: { file: "stills/ext_K1.png", s0: 1.0, s1: 1.06 },
};

export const View: React.FC<{ id: string }> = ({ id }) => {
  const f = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const st = STILLS[id];
  if (st) {
    const s = ip(f, [0, durationInFrames], [st.s0, st.s1], (x) => x);
    return (
      <AbsoluteFill style={{ background: "#111" }}>
        <Img src={staticFile(st.file)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${s})`, transformOrigin: "30% 62%" }} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{ background: "#111" }}>
      <Video src={staticFile(`shots/${id}.mp4`)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------
   Overlays. Times are written in narration seconds (words.json) and
   shifted by the shot start t0.
------------------------------------------------------------------- */
type O = React.FC<{ t0: number }>;

/** "1 … 12" counter for the columns */
const Counter: React.FC<{ at: number; to: number; dur: number; sub: string; out?: number }> = ({ at, to, dur, sub, out = 999 }) => {
  const t = useT();
  const k = Math.max(1, Math.min(to, Math.floor(ip(t, [at, at + dur], [1, to + 0.999], (x) => x))));
  return <BigNum at={at} out={out} num={String(k)} unit="TIANG" sub={t > at + dur + 0.2 ? sub : undefined} size={190} />;
};

/** 1961 ━━━ 1978 progress bar */
const Timeline: React.FC<{ at: number }> = ({ at }) => {
  const t = useT();
  const a = ip(t, [at, at + 0.3], [0, 1]);
  const p = ip(t, [at + 0.2, at + 2.0], [0, 1]);
  if (a <= 0) return null;
  const yr = Math.round(1961 + 17 * p);
  return (
    <div style={{ position: "absolute", left: 90, right: 90, top: 1180, opacity: a }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontFamily: mono, fontWeight: 700, fontSize: 30, color: "white", textShadow: "0 2px 6px rgba(0,0,0,0.6)" }}>
        <span>1961</span>
        <span>1978</span>
      </div>
      <div style={{ marginTop: 10, height: 18, borderRadius: 9, background: "rgba(20,26,23,0.75)", border: "2px solid rgba(255,255,255,0.85)", overflow: "hidden" }}>
        <div style={{ width: `${p * 100}%`, height: "100%", background: K.yellow }} />
      </div>
      <div style={{ marginTop: 14, textAlign: "center" }}>
        <span style={{ background: "rgba(28,35,32,0.88)", color: "white", fontFamily: sans, fontWeight: 800, fontSize: 40, padding: "6px 20px 8px", borderRadius: 10 }}>
          {yr} · {Math.round(17 * p)} tahun
        </span>
      </div>
    </div>
  );
};

/** tunnel line drawn under the road between two screen points */
const Tunnel: React.FC<{ at: number; a: [number, number]; b: [number, number] }> = ({ at, a, b }) => {
  const t = useT();
  const p = ip(t, [at, at + 1.0], [0, 1]);
  if (p <= 0) return null;
  const x = a[0] + (b[0] - a[0]) * p;
  const y = a[1] + (b[1] - a[1]) * p;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <line x1={a[0]} y1={a[1]} x2={x} y2={y} stroke="rgba(20,24,22,0.85)" strokeWidth={22} strokeLinecap="round" />
      <line x1={a[0]} y1={a[1]} x2={x} y2={y} stroke={K.yellow} strokeWidth={12} strokeLinecap="round" strokeDasharray="22 14" />
      <circle cx={a[0]} cy={a[1]} r={13} fill={K.green} stroke="white" strokeWidth={4} />
      {p > 0.98 ? <circle cx={b[0]} cy={b[1]} r={13} fill={K.blue} stroke="white" strokeWidth={4} /> : null}
    </svg>
  );
};

const A = (t0: number, abs: number) => abs - t0;

/* screen anchors measured on the rendered frames (1080x1920) */
export const OVERLAYS: Record<string, O> = {
  people_S1: () => <Label text="Friedrich Silaban" at={0.4} x={880} y={830} to={{ x: 690, y: 650 }} tone="green" size={34} />,
  people_J2: ({ t0 }) => <Label text="Soekarno" at={A(t0, 12.5)} x={260} y={470} to={{ x: 160, y: 680 }} tone="red" size={34} />,
  people_J6: ({ t0 }) => (
    <>
      <Label text="Soekarno" at={0.3} x={220} y={660} to={{ x: 216, y: 780 }} tone="red" size={32} />
      <Label text="Silaban" at={A(t0, 28.3)} x={860} y={690} to={{ x: 875, y: 820 }} tone="green" size={32} />
    </>
  ),
  hist_K1: ({ t0 }) => (
    <>
      <Label text="Soekarno" at={A(t0, 35.06)} out={A(t0, 37.4)} x={840} y={1210} to={{ x: 650, y: 1330 }} tone="red" size={32} />
      <Label text="Gereja Katedral" at={A(t0, 37.6)} x={320} y={560} to={{ x: 594, y: 600 }} tone="blue" size={34} />
    </>
  ),
  hist_G1: () => <Label text="Soekarno" at={0.4} out={3.6} x={300} y={1180} to={{ x: 506, y: 1330 }} tone="red" size={32} />,
  ext_D1: ({ t0 }) => (
    <>
      <BigNum at={A(t0, 44.9)} out={A(t0, 47.1)} num="45" unit="M" sub="TINGGI KUBAH" size={190} />
      <BigNum at={A(t0, 47.2)} num="1945" sub="TAHUN MERDEKA" size={170} />
    </>
  ),
  int_I1: ({ t0 }) => <Counter at={A(t0, 49.9)} to={12} dur={1.5} sub="12 RABIUL AWAL · MAULID NABI" />,
  hist_CO1: ({ t0 }) => <Timeline at={A(t0, 55.1)} />,
  hist_SW: () => <Label text="Soekarno" at={0.3} x={780} y={1150} to={{ x: 545, y: 1290 }} tone="red" size={32} />,
  hist_R1: () => <Label text="Soeharto" at={0.2} x={280} y={760} to={{ x: 250, y: 880 }} tone="red" size={34} />,
  hist_E1: ({ t0 }) => <BigNum at={A(t0, 68.3)} num="200.000" sub="JAMAAH" size={150} />,
  ext_K1: ({ t0 }) => <K1Tunnel t0={t0} />,
  ext_F1: ({ t0 }) => (
    <>
      <Label text="Gereja Katedral" at={A(t0, 79.6)} x={300} y={600} to={{ x: 585, y: 740 }} tone="blue" size={32} />
      <Label text="Masjid Istiqlal" at={A(t0, 79.0)} x={810} y={560} to={{ x: 705, y: 800 }} tone="green" size={32} />
    </>
  ),
};

/* filled from the projection of the re-framed ext_K1 still */
export const K1_PTS = {
  pav: [312, 800] as [number, number],
  cat: [292, 1212] as [number, number],
  catLabel: [350, 1262] as [number, number],
  ist: [960, 600] as [number, number],
};
const K1Tunnel: React.FC<{ t0: number }> = ({ t0 }) => (
  <>
    <Tunnel at={0.2} a={K1_PTS.pav} b={K1_PTS.cat} />
    <Label text="Masjid Istiqlal" at={0.3} x={K1_PTS.ist[0] - 120} y={K1_PTS.ist[1] - 120} to={{ x: K1_PTS.ist[0], y: K1_PTS.ist[1] }} tone="green" size={32} />
    <Label text="Katedral" at={A(t0, 75.2)} x={K1_PTS.catLabel[0] + 220} y={K1_PTS.catLabel[1] + 40} to={{ x: K1_PTS.catLabel[0], y: K1_PTS.catLabel[1] }} tone="blue" size={32} />
    <Label text="Terowongan Silaturahim" at={1.1} x={640} y={1000} to={{ x: (K1_PTS.pav[0] + K1_PTS.cat[0]) / 2, y: (K1_PTS.pav[1] + K1_PTS.cat[1]) / 2 }} tone="dark" size={30} />
  </>
);

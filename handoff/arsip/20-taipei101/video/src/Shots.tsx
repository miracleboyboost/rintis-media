import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono, sans } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #20 Taipei 101 (rule 47): one continuous Blender camera, no cuts.
   Labels follow projected 3D anchors frame by frame (proj.ts from the Colab render).
------------------------------------------------------------------- */
export const View: React.FC<{ id: string }> = ({ id }) => (
  <AbsoluteFill style={{ background: "#5a6e86" }}>
    <Video src={staticFile(`shots/${id}.mp4`)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
  </AbsoluteFill>
);

const useT = () => useCurrentFrame() / useVideoConfig().fps;
const G = "#d8d8d2";

/** label pinned to a projected 3D anchor (moves with the camera) */
const At: React.FC<{ name: string } & Omit<React.ComponentProps<typeof Pill>, "x" | "y">> = ({ name, ...p }) => {
  const f = useCurrentFrame();
  const row = PROJ[name];
  if (!row) return null;
  const a = row[Math.max(0, Math.min(row.length - 1, f))];
  if (!a || !a[2] || a[0] < 20 || a[0] > 1060 || a[1] < 40 || a[1] > 1880) return null;
  return <Pill x={a[0]} y={a[1]} {...p} />;
};

const fade = (t: number, at: number, out: number, d = 0.25) => ip(t, [at, at + d], [0, 1]) * ip(t, [out - d, out], [1, 0]);

/** small mono tag, top right (ILUSTRASI / GERAKAN DIPERBESAR) */
const Tag: React.FC<{ text: string; at: number; out: number; top?: number }> = ({ text, at, out, top = 122 }) => {
  const t = useT();
  const p = fade(t, at, out, 0.2);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", right: 54, top, opacity: p, background: "rgba(10,12,14,0.72)", color: "white", fontFamily: mono, fontWeight: 700, fontSize: 24, letterSpacing: 2, padding: "6px 14px", borderRadius: 8 }}>
      {text}
    </div>
  );
};

/* ---------- wind / rain streaks (thin, semi-transparent light grey: never a white haze) ---------- */
const rnd = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
const Streaks: React.FC<{ at: number; out: number; n: number; slant: number; len: number; speed: number; alpha: number; w?: number }> = ({ at, out, n, slant, len, speed, alpha, w = 2.5 }) => {
  const t = useT();
  const p = fade(t, at, out, 0.8);
  if (p <= 0) return null;
  const lines = [];
  for (let i = 0; i < n; i++) {
    const ph = rnd(i) + (t * speed * (0.7 + 0.6 * rnd(i + 99))) / 1000;
    const u = ph - Math.floor(ph);
    const y0 = rnd(i + 7) * 2200 - 140;
    const x = -300 + u * 1700;
    const y = y0 + slant * (x + 300);
    const l = len * (0.6 + 0.8 * rnd(i + 3));
    lines.push(<line key={i} x1={x} y1={y} x2={x - l} y2={y - slant * l} stroke="rgb(196,202,208)" strokeWidth={w} strokeLinecap="round" opacity={0.4 + 0.6 * rnd(i + 5)} />);
  }
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: p * alpha }}>
      {lines}
    </svg>
  );
};

/** big arrow (wind push / ball swing direction) */
const Arrow: React.FC<{ at: number; out: number; x: number; y: number; dir: 1 | -1; color: string; text: string }> = ({ at, out, x, y, dir, color, text }) => {
  const t = useT();
  const p = fade(t, at, out, 0.25);
  if (p <= 0) return null;
  const grow = ip(t, [at, at + 0.6], [0, 1]);
  const L = 320 * grow;
  const x2 = x + dir * L;
  return (
    <div style={{ position: "absolute", inset: 0, opacity: p }}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <line x1={x} y1={y} x2={x2 - dir * 30} y2={y} stroke="#12171a" strokeWidth={30} strokeLinecap="round" />
        <line x1={x} y1={y} x2={x2 - dir * 30} y2={y} stroke={color} strokeWidth={18} strokeLinecap="round" />
        <polygon points={`${x2 + dir * 26},${y} ${x2 - dir * 34},${y - 42} ${x2 - dir * 34},${y + 42}`} fill={color} stroke="#12171a" strokeWidth={6} />
      </svg>
      <div style={{ position: "absolute", left: x + dir * 160 - 260, width: 520, top: y - 96, whiteSpace: "nowrap", textAlign: "center", fontFamily: sans, fontWeight: 800, fontSize: 40, color: "white", WebkitTextStroke: "8px #12171a", paintOrder: "stroke fill" }}>
        {text}
      </div>
    </div>
  );
};

/** closing credit line */
const Credit: React.FC<{ at: number; out: number }> = ({ at, out }) => {
  const t = useT();
  const p = fade(t, at, out, 0.5);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 300, display: "flex", justifyContent: "center", opacity: p * 0.92 }}>
      <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 22, letterSpacing: 0.4, color: "white", textShadow: "0 2px 4px rgba(0,0,0,0.85)", textAlign: "center", lineHeight: 1.5 }}>
        Visualisasi 3D, bukan rekaman asli · goyangan gedung diperbesar
        <br />
        Data peta: Overture Maps / OpenStreetMap · Sumber: Guinness, CTBUH, Taiwan News
      </div>
    </div>
  );
};

const C = { x: 540, y: 760 };
const N = (p: Omit<React.ComponentProps<typeof Pill>, "x" | "y">) => <Pill {...C} dy={-440} noLine {...p} />;

/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <Tag text="ILUSTRASI" at={0.4} out={123.8} />
    <Tag text="GERAKAN DIPERBESAR" at={44.6} out={56.2} top={176} />
    <Tag text="GERAKAN GEDUNG DIPERBESAR" at={79.4} out={113.6} top={176} />
    {/* HOOK */}
    <At name="top" text="508 meter" at={2.1} out={5.1} dy={120} dx={250} dot={K.yellow} size={44} />
    <N text="topan + gempa" at={5.2} out={6.9} dot={K.red} size={44} />
    <N text="kamu mulai dari mana?" at={7.0} out={8.7} dot={K.red} size={46} />
    <At name="top" text="Taipei 101" sub="TAIWAN · SELESAI 2004" at={9.0} out={11.6} dy={140} dx={240} dot={K.cyan} size={44} />
    {/* 1: under the ground */}
    <N text="1 · bawah tanah" at={12.1} out={14.3} dot={K.orange} size={46} />
    <At name="soft" text="tanah lunak" at={14.5} out={16.6} dy={-150} dot={K.orange} size={40} />
    <At name="pile" text="ratusan tiang beton" at={17.0} out={19.3} dy={-260} dot={K.cyan} size={38} />
    <BigNum at={19.3} out={21.1} num="80" unit="METER" sub="SEDALAM INI" top={250} size={150} color={G} />
    <At name="rock" text="batuan keras" at={21.2} out={23.9} dy={-170} dot={K.green} size={40} />
    <At name="mat" text="pelat beton tebal" at={24.4} out={27.9} dy={-200} dx={-140} dot={K.cyan} size={40} />
    {/* 2: the bones */}
    <N text="2 · tulang gedung" at={28.6} out={30.8} dot={K.orange} size={46} />
    <At name="mega" text="8 tiang raksasa" sub="BAJA DIISI BETON" at={31.0} out={35.8} dy={-60} dx={-200} dot={K.red} size={40} />
    <At name="outr" text="rangka baja" sub="TIAP 8 LANTAI" at={37.6} out={41.2} dy={-120} dx={-230} dot={K.orange} size={40} />
    <N text="biar gedungnya kaku" at={41.3} out={43.6} dot={K.green} size={44} />
    {/* the problem: sway */}
    <N text="masalahnya…" at={44.0} out={46.2} dot={K.red} size={46} />
    <N text="tetap goyang kena angin" at={46.4} out={49.2} dot={K.red} size={42} />
    <N text="seperti penggaris dijentik" at={49.3} out={52.2} dot={K.yellow} size={40} />
    <N text="orang di atas pusing & mual" at={52.3} out={56.0} dot={K.red} size={40} />
    {/* the void + the ball */}
    <N text="lantai 87 – 92" sub="DEKAT PUNCAK" at={58.2} out={61.4} dot={K.cyan} size={46} />
    <N text="sisakan ruang kosong" at={61.5} out={63.5} dot={K.cyan} size={42} />
    <BigNum at={64.2} out={67.2} num="41" unit="LAPIS" sub="PELAT BAJA DILAS JADI BOLA" top={230} size={140} color={G} />
    <BigNum at={68.3} out={71.9} num="660" unit="TON" sub="BERAT BOLANYA" top={230} size={140} color={G} />
    <At name="cable" text="8 kabel baja" sub="SEPERTI BANDUL" at={72.3} out={75.6} dy={-200} dx={60} dot={K.cyan} size={40} />
    <At name="damper" text="peredam" sub="8 BUAH" at={76.5} out={78.9} dy={-260} dx={120} dot={K.red} size={42} />
    {/* storm: building pushed, ball swings the other way */}
    <Streaks at={79.4} out={92.8} n={80} slant={0.04} len={170} speed={1400} alpha={0.7} />
    <N text="topan datang" at={79.0} out={81.2} dot={K.red} size={46} />
    <Arrow at={81.3} out={84.1} x={380} y={560} dir={1} color={K.cyan} text="angin dorong gedung" />
    <At name="ball" text="bola telat ikut bergerak" at={84.2} out={87.2} dy={-330} dot={K.yellow} size={38} />
    <Arrow at={87.3} out={89.4} x={700} y={560} dir={-1} color={K.yellow} text="bola berayun berlawanan" />
    <N text="menarik gedung supaya tenang" at={89.5} out={92.6} dot={K.green} size={38} />
    {/* dampers turn the swing into heat */}
    <At name="damper" text="ayunan → panas" sub="PEREDAM MEMBUANG ENERGI" at={93.0} out={95.9} dy={-360} dx={200} dot={K.orange} size={40} />
    <BigNum at={97.4} out={99.7} num="−40%" sub="GOYANGAN BERKURANG" top={230} size={140} color={G} />
    {/* Soudelor 2015 */}
    <Streaks at={99.6} out={113.4} n={150} slant={2.4} len={70} speed={900} alpha={0.65} w={2.2} />
    <N text="Topan Soudelor" sub="AGUSTUS 2015" at={99.9} out={104.0} dot={K.red} size={46} />
    <BigNum at={104.2} out={106.9} num="160" unit="KM/JAM" sub="ANGINNYA" top={230} size={140} color={G} />
    <At name="ball" text="berayun 1 meter" sub="REKOR TERJAUHNYA" at={107.0} out={110.8} dy={-330} dot={K.yellow} size={42} />
    <N text="gedungnya tetap tenang" at={110.9} out={113.6} dot={K.green} size={44} />
    {/* closing */}
    <N text="yang bikin gedung tenang…" at={113.9} out={116.9} dot={K.cyan} size={40} />
    <N text="bola yang dibiarkan bergoyang" at={117.0} out={120.2} dot={K.yellow} size={40} />
    <Credit at={120.4} out={123.9} />
  </AbsoluteFill>
);

import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono, sans } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #22 Autograph Tower (rule 47): one continuous Blender camera, no cuts.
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
        Visualisasi 3D, bukan rekaman asli · amblas & goyangan dilebihkan
        <br />
        Sumber: CTBUH, KPF, ULMA, Asia Real Estate Summit, CNBC Indonesia
      </div>
    </div>
  );
};

const C = { x: 540, y: 760 };
const N = (p: Omit<React.ComponentProps<typeof Pill>, "x" | "y">) => <Pill {...C} dy={-440} noLine {...p} />;

/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <Tag text="ILUSTRASI" at={0.4} out={149.4} />
    <Tag text="DILEBIHKAN" at={23.0} out={28.4} top={176} />
    <Tag text="GOYANGAN DIPERBESAR" at={96.4} out={103.8} top={176} />
    <Tag text="GOYANGAN DIPERBESAR" at={117.4} out={124.8} top={176} />
    {/* HOOK */}
    <At name="top" text="383 meter" at={2.2} out={4.5} dy={60} dx={260} dot={K.yellow} size={44} />
    <N text="tanahnya lunak" at={4.7} out={6.7} dot={K.red} size={46} />
    <N text="kamu mulai dari mana?" at={6.8} out={8.4} dot={K.red} size={46} />
    {/* the tower */}
    <At name="top" text="Autograph Tower" sub="THAMRIN, JAKARTA" at={8.9} out={10.8} dy={80} dx={-230} dot={K.cyan} size={42} />
    <N text="tertinggi di Indonesia" at={10.9} out={12.8} dot={K.yellow} size={44} />
    <BigNum at={12.9} out={14.5} num="75" unit="LANTAI" top={250} size={150} color={G} />
    <N text="hampir 3× tinggi Monas" sub="MONAS 132 M" at={14.6} out={16.9} dot={K.cyan} size={42} />
    {/* problem: soft soil */}
    <N text="masalahnya…" at={17.2} out={18.6} dot={K.red} size={46} />
    <At name="mud" text="endapan lumpur" sub="SUNGAI + LAUT" at={19.0} out={21.4} dy={-220} dx={120} dot={K.orange} size={42} />
    <At name="mud" text="lunak" at={21.5} out={22.6} dy={-220} dx={120} dot={K.red} size={46} />
    <N text="kalau ditaruh begitu saja…" at={22.7} out={25.6} dot={K.orange} size={42} />
    <At name="base" text="amblas…" at={25.8} out={27.2} dy={-260} dx={-200} dot={K.red} size={46} />
    <At name="top" text="miring" at={27.3} out={28.5} dy={120} dx={230} dot={K.red} size={46} />
    {/* 1: bored piles */}
    <N text="1 · bor dalam-dalam" at={28.7} out={32.5} dot={K.orange} size={46} />
    <At name="hero" text="lumpur khusus (bentonit)" sub="DINDING LUBANG NGGAK RUNTUH" at={33.2} out={36.4} dy={-260} dx={0} dot={K.cyan} size={38} />
    <N text="rangka besi dimasukkan" at={36.6} out={38.4} dot={K.yellow} size={42} />
    <At name="hero" text="beton dicor dari dasar" sub="LUMPUR TERDORONG KE ATAS" at={38.5} out={42.6} dy={-260} dx={0} dot={K.green} size={40} />
    <BigNum at={44.2} out={47.9} num="±85" unit="METER" sub="TIANG TERDALAM DI INDONESIA" top={250} size={150} color={G} />
    <At name="z85" text="−85 m" at={44.6} out={51.8} dy={0} dx={-170} dot={K.yellow} size={38} />
    <N text="= gedung 25 lantai" sub="TAPI KE BAWAH TANAH" at={48.0} out={52.0} dot={K.yellow} size={44} />
    <At name="grip" text="tanah mencengkeram" sub="GESEKAN DI SEPANJANG TIANG" at={53.2} out={57.6} dy={-240} dx={-220} dot={K.orange} size={40} />
    {/* 2: basement + raft */}
    <N text="2 · gali basement" at={58.9} out={60.4} dot={K.orange} size={46} />
    <At name="pit" text="6 lantai basement" at={60.5} out={62.4} dy={-240} dx={120} dot={K.cyan} size={42} />
    <At name="raft" text="pelat beton tebal" sub="RAFT" at={63.9} out={66.0} dy={-260} dx={200} dot={K.yellow} size={42} />
    <At name="pile_top" text="kepala tiang diikat jadi satu" at={66.1} out={68.0} dy={-300} dx={160} dot={K.green} size={36} />
    <N text="berat terbagi rata" at={68.1} out={70.6} dot={K.green} size={44} />
    {/* 3: core + climbing formwork */}
    <N text="3 · tulang punggung" at={72.6} out={74.6} dot={K.orange} size={46} />
    <At name="core" text="inti beton" sub="LIFT + TANGGA" at={74.7} out={77.6} dy={-260} dx={-160} dot={K.cyan} size={42} />
    <At name="rig" text="cetakan memanjat sendiri" at={79.2} out={82.0} dy={-280} dx={-80} dot={K.yellow} size={38} />
    <N text="naik 1 lantai → cor lagi" at={82.1} out={84.9} dot={K.yellow} size={42} />
    <N text="lantai menyusul di belakang" at={85.5} out={88.5} dot={K.green} size={40} />
    <N text="lantai demi lantai…" at={88.7} out={91.4} dot={K.green} size={44} />
    <BigNum at={92.6} out={95.9} num="383" unit="METER" sub="SAMPAI PUNCAK" top={250} size={150} color={G} />
    {/* climax: wind + quake, belt truss */}
    <N text="masalah baru" at={96.1} out={99.2} dot={K.red} size={46} />
    <Streaks at={98.8} out={103.8} n={46} slant={0.05} len={160} speed={900} alpha={0.55} />
    <Arrow at={99.3} out={103.6} x={110} y={760} dir={1} color={K.cyan} text="ANGIN + GEMPA" />
    <N text="puncak melambai" sub="TANPA SABUK" at={101.4} out={103.8} dot={K.red} size={42} />
    <N text="Taipei 101: bola baja" sub="PEREDAM 660 TON" at={104.4} out={108.2} dot={K.cyan} size={42} />
    <N text="Autograph Tower: nggak" at={108.3} out={110.4} dot={K.red} size={44} />
    <At name="belt" text="sabuk (belt truss)" sub="LANTAI 34–36" at={111.0} out={113.9} dy={-300} dx={-220} dot={K.orange} size={40} />
    <At name="belt" text="ikat kolom pinggir jadi satu" at={114.0} out={117.0} dy={-300} dx={-200} dot={K.orange} size={36} />
    <Streaks at={117.4} out={121.0} n={46} slant={0.05} len={160} speed={900} alpha={0.45} />
    <Arrow at={117.6} out={121.0} x={110} y={760} dir={1} color={K.cyan} text="ANGIN + GEMPA" />
    <N text="semua kolom melawan bareng" at={118.7} out={121.0} dot={K.green} size={40} />
    <N text="sabuk terbesar" sub="YANG PERNAH DISETUJUI PEMPROV DKI" at={121.1} out={124.6} dot={K.yellow} size={44} />
    {/* solution */}
    <BigNum at={127.0} out={131.0} num="2023" unit="" sub="RESMI TERTINGGI DI INDONESIA" top={250} size={150} color={G} />
    <N text="tertinggi di belahan Bumi selatan" at={132.1} out={135.5} dot={K.yellow} size={36} />
    {/* closing */}
    <N text="bukan cuma di puncaknya…" at={136.4} out={140.4} dot={K.orange} size={42} />
    <At name="hero_bot" text="85 meter di bawah" at={141.1} out={145.5} dy={-120} dx={230} dot={K.yellow} size={40} />
    <At name="people" text="kakimu" at={142.6} out={145.5} dy={-160} dx={-150} dot={K.cyan} size={42} />
    <Credit at={145.6} out={149.8} />
  </AbsoluteFill>
);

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
        Visualisasi 3D, bukan rekaman asli · amblas & goyangan diperbesar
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
    <Tag text="AMBLAS DIPERBESAR" at={23.0} out={28.4} top={176} />
    <Tag text="GOYANGAN DIPERBESAR" at={96.4} out={103.8} top={176} />
    <Tag text="GOYANGAN DIPERBESAR" at={117.4} out={124.8} top={176} />
    {/* HOOK */}
    <At name="top" text="383 meter" at={2.2} out={4.5} dy={60} dx={250} dot={K.yellow} size={44} />
    <N text="di tanah lunak" at={5.2} out={6.7} dot={K.red} size={46} />
    <N text="kamu mulai dari mana?" at={6.8} out={8.4} dot={K.red} size={46} />
    <At name="top" text="Autograph Tower" sub="THAMRIN, JAKARTA" at={9.0} out={12.9} dy={90} dx={240} dot={K.cyan} size={42} />
    <BigNum at={13.0} out={14.5} num="75" unit="LANTAI" sub="TERTINGGI DI INDONESIA" top={250} size={150} color={G} />
    <N text="±3× tinggi Monas" sub="MONAS 132 M" at={14.6} out={16.9} dot={K.yellow} size={44} />
    {/* PROBLEM */}
    <N text="masalahnya…" at={17.1} out={18.2} dot={K.red} size={46} />
    <At name="mud" text="lempung lunak" sub="ENDAPAN SUNGAI & LAUT" at={18.3} out={22.4} dy={-260} dx={120} dot={K.orange} size={42} />
    <N text="ditaruh begitu saja?" at={23.9} out={25.6} dot={K.red} size={44} />
    <N text="bisa amblas…" at={25.7} out={27.2} dot={K.red} size={46} />
    <N text="…atau miring" at={27.3} out={28.6} dot={K.red} size={46} />
    {/* 1: bored piles */}
    <N text="1 · tiang bor" at={28.8} out={30.3} dot={K.orange} size={46} />
    <At name="hole" text="bor dalam-dalam" at={30.4} out={32.5} dy={-200} dx={150} dot={K.orange} size={42} />
    <At name="hero" text="lumpur bentonit" sub="DINDING LUBANG NGGAK RUNTUH" at={33.2} out={36.4} dy={-260} dx={150} dot={K.cyan} size={40} />
    <N text="rangka besi dimasukkan" at={36.6} out={38.4} dot={K.orange} size={42} />
    <N text="beton dicor dari dasar" sub="LEWAT PIPA TREMIE" at={38.5} out={41.6} dot={K.yellow} size={42} />
    <BigNum at={44.2} out={47.8} num="±85" unit="METER" sub="TIANG TERDALAM DI INDONESIA" top={250} size={150} color={G} />
    <At name="z0" text="0 m" at={48.0} out={52.2} dy={0} dx={-130} dot={K.green} size={38} noLine />
    <At name="z85" text="−85 m" at={48.0} out={52.2} dy={0} dx={-150} dot={K.red} size={38} noLine />
    <N text="= gedung 25 lantai" sub="TAPI KE BAWAH TANAH" at={48.3} out={52.3} dot={K.yellow} size={44} />
    <At name="grip" text="tanah mencengkeram" sub="MAKIN DALAM, MAKIN KUAT" at={53.3} out={57.6} dy={-230} dx={-80} dot={K.green} size={40} />
    {/* 2: basement + raft */}
    <N text="2 · basement" at={58.8} out={60.4} dot={K.orange} size={46} />
    <At name="pit" text="6 lantai basement" at={60.5} out={62.4} dy={-220} dx={120} dot={K.orange} size={42} />
    <At name="raft" text="pelat beton tebal" sub="RAFT" at={64.0} out={66.4} dy={-230} dx={200} dot={K.cyan} size={42} />
    <At name="pile_top" text="mengikat semua kepala tiang" at={66.5} out={68.0} dy={-300} dx={200} dot={K.yellow} size={36} />
    <N text="beban terbagi rata" at={68.1} out={71.0} dot={K.green} size={44} />
    {/* 3: core */}
    <N text="3 · inti beton" at={72.6} out={74.6} dot={K.orange} size={46} />
    <At name="core" text="inti beton" sub="LIFT & TANGGA" at={74.7} out={77.8} dy={-240} dx={-80} dot={K.cyan} size={42} />
    <At name="rig" text="cetakan panjat" sub="NAIK SENDIRI" at={79.4} out={82.8} dy={-220} dx={-120} dot={K.yellow} size={42} />
    <N text="1 lantai → naik → cor lagi" at={82.9} out={85.3} dot={K.yellow} size={40} />
    <N text="lantai menyusul di belakang" at={85.5} out={88.6} dot={K.orange} size={40} />
    <N text="lantai demi lantai" sub="SAMPAI PUNCAK" at={88.7} out={92.6} dot={K.green} size={44} />
    <BigNum at={92.8} out={95.8} num="383" unit="METER" sub="75 LANTAI" top={250} size={150} color={G} />
    {/* sway problem */}
    <N text="masalah baru" at={97.6} out={99.2} dot={K.red} size={46} />
    <Streaks at={99.0} out={103.8} n={70} slant={0.08} len={180} speed={900} alpha={0.55} />
    <Arrow at={99.3} out={101.3} x={150} y={720} dir={1} color={K.cyan} text="angin + gempa" />
    <At name="top" text="puncak melambai" at={101.4} out={103.6} dy={120} dx={230} dot={K.red} size={42} />
    <N text="bandul peredam?" at={105.6} out={108.3} dot={K.red} size={46} />
    <N text="Autograph Tower: nggak" at={108.4} out={110.3} dot={K.green} size={44} />
    {/* belt truss */}
    <At name="belt" text="sabuk (belt truss)" sub="LANTAI 34–36" at={111.0} out={114.2} dy={-260} dx={-280} dot={K.orange} size={42} />
    <At name="belt" text="mengikat kolom pinggir" at={114.3} out={116.9} dy={-260} dx={-240} dot={K.yellow} size={38} />
    <Streaks at={117.4} out={124.6} n={70} slant={0.08} len={180} speed={900} alpha={0.55} />
    <N text="semua kolom melawan bareng" sub="GOYANGAN JAUH LEBIH KECIL" at={118.6} out={121.0} dot={K.green} size={40} />
    <N text="sabuk terbesar" sub="YANG PERNAH DISETUJUI PEMPROV DKI" at={121.1} out={124.8} dot={K.yellow} size={44} />
    {/* result */}
    <BigNum at={127.3} out={129.8} num="2023" unit="" sub="RESMI JADI YANG TERTINGGI" top={250} size={150} color={G} />
    <N text="tertinggi di Indonesia" at={129.9} out={132.0} dot={K.green} size={44} />
    <N text="tertinggi di belahan Bumi selatan" at={132.1} out={135.3} dot={K.yellow} size={38} />
    {/* closing */}
    <N text="rahasianya bukan cuma di puncak…" at={136.3} out={140.4} dot={K.red} size={38} />
    <At name="z85" text="85 meter di bawah kakimu" at={141.0} out={145.6} dy={0} dx={-330} dot={K.yellow} size={40} noLine />
    <At name="people" text="kamu di sini" at={142.4} out={145.6} dy={-170} dx={-60} dot={K.green} size={38} />
    <Credit at={145.9} out={149.6} />
  </AbsoluteFill>
);

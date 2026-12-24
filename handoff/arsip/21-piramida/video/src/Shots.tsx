import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono, sans } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #21 Piramida Giza (rule 47): one continuous Blender camera, no cuts.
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
        Visualisasi 3D, bukan rekaman asli · ramp: salah satu teori
        <br />
        Sumber: Lehner/AERA, Glen Dash, papirus Merer, Fall dkk. 2014, Harvard/PBS NOVA
      </div>
    </div>
  );
};

const C = { x: 540, y: 760 };
const N = (p: Omit<React.ComponentProps<typeof Pill>, "x" | "y">) => <Pill {...C} dy={-440} noLine {...p} />;

/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <Tag text="ILUSTRASI" at={0.4} out={149.2} />
    <Tag text="SALAH SATU TEORI" at={97.0} out={108.0} top={176} />
    <Tag text="RIBUAN TAHUN KEMUDIAN" at={140.6} out={148.6} top={176} />
    {/* HOOK */}
    <At name="apex" text="146 meter" at={2.4} out={4.3} dy={-120} dx={230} dot={K.yellow} size={44} />
    <BigNum at={4.4} out={6.4} num="4.500" unit="TAHUN" sub="YANG LALU" top={250} size={140} color={G} />
    <N text="tanpa mesin · roda · besi" at={6.5} out={9.6} dot={K.red} size={42} />
    <N text="kamu mulai dari mana?" at={9.7} out={11.4} dot={K.red} size={46} />
    <At name="apex" text="Piramida Agung Giza" sub="MESIR" at={11.6} out={13.6} dy={-130} dx={150} dot={K.cyan} size={42} />
    <At name="khufu_hook" text="Firaun Khufu" sub="PEMILIK MAKAM" at={13.7} out={15.8} dy={-260} dx={-120} dot={K.yellow} size={42} />
    {/* 1: the ground */}
    <N text="1 · lahan" at={17.1} out={19.0} dot={K.orange} size={46} />
    <At name="pad" text="pasir dikupas" at={19.1} out={21.6} dy={-200} dot={K.orange} size={40} />
    <At name="pad" text="batu dasar diratakan" at={21.8} out={23.6} dy={-200} dot={K.green} size={40} />
    <At name="base_c" text="230 meter" sub="LEBAR ALAS" at={24.3} out={26.5} dy={-180} dot={K.cyan} size={42} />
    <BigNum at={27.0} out={30.2} num="±2" unit="CM" sub="BEDA TINGGI ALASNYA" top={250} size={150} color={G} />
    <At name="gnomon" text="tongkat bayangan" at={31.6} out={33.6} dy={-260} dot={K.yellow} size={40} />
    <N text="ujung bayangan pagi → sore" sub="= GARIS TIMUR–BARAT" at={33.7} out={35.7} dot={K.yellow} size={40} />
    <At name="north" text="utara" sub="TEGAK LURUS GARIS TADI" at={35.8} out={37.6} dy={-150} dx={-140} dot={K.green} size={42} />
    <At name="khufu_gn" text="Khufu" sub="MEMANTAU PENGUKURAN" at={37.7} out={39.4} dy={-230} dx={60} dot={K.yellow} size={40} />
    {/* 2: the stone */}
    <N text="2 · batu" at={39.6} out={41.4} dot={K.orange} size={46} />
    <N text="tambang di sebelahnya" at={41.6} out={44.4} dot={K.orange} size={42} />
    <At name="quarry" text="tambang batu kapur" sub="DIPOTONG PAHAT TEMBAGA" at={44.6} out={47.6} dy={-220} dx={150} dot={K.orange} size={40} />
    <N text="batu kapur putih + granit" sub="DARI JAUH, NAIK PERAHU" at={47.8} out={51.0} dot={K.cyan} size={40} />
    <N text="lewat cabang Sungai Nil" at={51.1} out={53.6} dot={K.cyan} size={42} />
    <At name="boat" text="sampai pelabuhan" sub="DI KAKI PIRAMIDA" at={53.8} out={56.2} dy={-200} dx={80} dot={K.cyan} size={40} />
    <N text="masalahnya…" at={56.4} out={57.6} dot={K.red} size={46} />
    <At name="block" text="1 balok ±2,5 ton" at={57.7} out={61.1} dy={-200} dx={120} dot={K.red} size={42} />
    <BigNum at={61.2} out={64.3} num="2,3 JUTA" unit="" sub="BALOK" top={250} size={130} color={G} />
    <N text="1 balok tiap beberapa menit" at={64.5} out={69.0} dot={K.red} size={40} />
    <BigNum at={69.2} out={72.6} num="20" unit="TAHUN" sub="TANPA HENTI" top={250} size={150} color={G} />
    {/* sledges: dry vs wet */}
    <At name="sledge_dry" text="pasir kering" sub="8 ORANG MENARIK" at={74.0} out={77.9} dy={-230} dot={K.red} size={40} />
    <At name="sledge_wet" text="pasir disiram air" sub="4 ORANG CUKUP" at={78.0} out={81.6} dy={-230} dx={-180} dot={K.green} size={40} />
    <BigNum at={81.8} out={85.4} num="½" unit="" sub="TENAGA TARIK DI PASIR BASAH" top={250} size={170} color={G} />
    {/* 3: up */}
    <N text="3 · naik ke atas" at={85.9} out={88.2} dot={K.orange} size={46} />
    <N text="jalan landai" sub="BATA LUMPUR + PUING BATU" at={88.4} out={92.1} dot={K.orange} size={44} />
    <At name="ramp" text="makin tinggi, makin panjang" at={92.3} out={96.4} dy={-220} dx={200} dot={K.yellow} size={36} />
    <N text="bentuknya masih diperdebatkan" at={97.2} out={100.3} dot={K.red} size={38} />
    <At name="post" text="tali dililit ke tiang kayu" at={100.4} out={104.0} dy={-260} dx={120} dot={K.yellow} size={36} />
    <At name="sledge_up" text="tarikan jadi lebih ringan" at={104.1} out={107.8} dy={-260} dx={150} dot={K.green} size={36} />
    {/* 4: the workers */}
    <N text="bukan budak" at={109.6} out={111.0} dot={K.green} size={46} />
    <N text="puluhan ribu pekerja" at={111.1} out={112.8} dot={K.green} size={44} />
    <At name="village" text="kampung pekerja" at={112.9} out={114.5} dy={-220} dot={K.cyan} size={42} />
    <At name="bakery" text="jatah roti & bir" at={114.6} out={117.1} dy={-220} dx={160} dot={K.yellow} size={40} />
    {/* 5: the skin */}
    <N text="terakhir · kulitnya" at={117.4} out={121.0} dot={K.orange} size={46} />
    <At name="casing" text="batu kapur putih" sub="DIHALUSKAN DARI PUNCAK" at={121.2} out={124.4} dy={-200} dx={200} dot={K.cyan} size={40} />
    <N text="jalan landai dibongkar" at={124.6} out={127.6} dot={K.orange} size={42} />
    <BigNum at={129.9} out={132.2} num="146" unit="METER" sub="SELESAI" top={250} size={150} color={G} />
    <N text="±3.800 tahun" sub="BANGUNAN TERTINGGI BUATAN MANUSIA" at={132.3} out={137.2} dot={K.yellow} size={44} />
    <At name="khufu_end" text="Khufu" at={133.4} out={137.2} dy={-220} dx={-120} dot={K.yellow} size={38} />
    {/* closing */}
    <N text="bukan mesin…" at={139.3} out={140.6} dot={K.red} size={46} />
    <N text="air · tali · kerja bareng" at={140.7} out={145.2} dot={K.green} size={44} />
    <Credit at={145.5} out={149.4} />
  </AbsoluteFill>
);

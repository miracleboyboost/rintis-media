import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #15 (rule 47): ONE continuous camera, slow zoom in / zoom out, no cuts.
   Labels follow projected 3D anchors frame by frame.
------------------------------------------------------------------- */
export const View: React.FC<{ id: string }> = ({ id }) => (
  <AbsoluteFill style={{ background: "#0b0f12" }}>
    <Video src={staticFile(`shots/${id}.mp4`)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
  </AbsoluteFill>
);

const useT = () => useCurrentFrame() / useVideoConfig().fps;

/** label pinned to a projected 3D anchor (moves with the camera) */
const At: React.FC<{ name: string } & Omit<React.ComponentProps<typeof Pill>, "x" | "y">> = ({ name, ...p }) => {
  const f = useCurrentFrame();
  const row = PROJ[name];
  if (!row) return null;
  const a = row[Math.max(0, Math.min(row.length - 1, f))];
  if (!a || !a[2]) return null;
  return <Pill x={a[0]} y={a[1]} {...p} />;
};

/** small mono tag, top right (e.g. ILUSTRASI) */
const Tag: React.FC<{ text: string; at: number; out: number }> = ({ text, at, out }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.2], [0, 1]) * ip(t, [out - 0.2, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", right: 54, top: 122, opacity: p, background: "rgba(10,12,14,0.72)", color: "white", fontFamily: mono, fontWeight: 700, fontSize: 24, letterSpacing: 2, padding: "6px 14px", borderRadius: 8 }}>
      {text}
    </div>
  );
};

/** closing credit line */
const Credit: React.FC<{ at: number; out: number }> = ({ at, out }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.5], [0, 1]) * ip(t, [out - 0.5, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 300, display: "flex", justifyContent: "center", opacity: p * 0.92 }}>
      <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 22, letterSpacing: 0.4, color: "white", textShadow: "0 2px 4px rgba(0,0,0,0.85)", textAlign: "center", lineHeight: 1.5 }}>
        Visualisasi 3D, bukan rekaman asli
        <br />
        Sumber: Kemenkes, BMKG, Kompas, The Jakarta Post
      </div>
    </div>
  );
};

const C = { x: 540, y: 760 };
/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    {/* HOOK */}
    <Tag text="ILUSTRASI" at={0.4} out={20.4} />
    <At name="front" text="Kalimantan" sub="LAHAN GAMBUT TERBAKAR" at={1.0} out={6.4} dy={-330} dot={K.yellow} size={42} />
    {/* MASALAH */}
    <BigNum at={11.9} out={16.9} num="2026" sub="EL NIÑO · KEMARAU PANJANG" top={300} size={170} color="white" />
    <BigNum at={17.3} out={20.4} num="puluhan ribu" unit="HA" sub="LAHAN DI KALIMANTAN HANGUS" top={300} size={110} color="#d8d8d2" />
    <Tag text="ILUSTRASI · PENAMPANG GAMBUT" at={21.0} out={66.8} />
    <Pill text="daun · ranting · akar" sub="TIDAK MEMBUSUK RIBUAN TAHUN" {...C} at={24.2} out={29.0} dy={-440} noLine dot={K.orange} size={40} />
    <At name="peat_top" text="gambut" sub="BISA LEBIH DARI 10 METER" at={29.5} out={32.4} dx={-330} dy={330} dot={K.orange} size={40} />
    <Pill text="seperti spons raksasa" sub="MENYIMPAN AIR" {...C} at={33.6} out={35.9} dy={-440} noLine dot={K.cyan} size={40} />
    <At name="canal" text="kanal" sub="AIR GAMBUT MENGALIR KELUAR" at={36.6} out={40.8} dx={300} dy={-260} dot={K.cyan} size={40} />
    <Pill text="gambut kering = bahan bakar" {...C} at={41.1} out={43.9} dy={-440} noLine dot={K.red} size={40} />
    {/* KLIMAKS: fire goes underground */}
    <Pill text="api di permukaan" {...C} at={46.7} out={48.3} dy={-440} noLine dot={K.orange} size={40} />
    <At name="ember" text="bara di dalam tanah" sub="MEMBARA TANPA NYALA" at={48.6} out={52.0} dx={60} dy={330} dot={K.red} size={40} />
    <Pill text="merambat beberapa meter" sub="DI BAWAH PERMUKAAN" {...C} at={52.2} out={55.6} dy={-440} noLine dot={K.red} size={40} />
    <At name="heli" text="helikopter" sub="BERTON-TON AIR" at={56.2} out={59.6} dx={-40} dy={-240} dot={K.cyan} size={40} />
    <Pill text="permukaan padam" {...C} at={59.0} out={60.9} dy={-440} noLine dot={K.green} size={42} />
    <At name="ember" text="bara masih hidup" at={61.6} out={63.5} dx={0} dy={-300} dot={K.red} size={40} />
    <Pill text="asap muncul lagi" sub="DI TEMPAT LAIN · BEBERAPA HARI KEMUDIAN" {...C} at={65.2} out={67.6} dy={-440} noLine dot={K.orange} size={40} />
    {/* DAMPAK 2026 */}
    <BigNum at={68.2} out={74.2} num="200 ribu+" unit="HA" sub="TERBAKAR DI INDONESIA · S.D. JULI 2026" top={300} size={130} color="#d8d8d2" />
    <BigNum at={74.6} out={77.6} num="3 juta+" unit="ORANG" sub="TERPAPAR ASAP" top={300} size={150} color="#d8d8d2" />
    <Pill text="sekolah di Pontianak" sub="BELAJAR DARI RUMAH" {...C} at={77.8} out={80.9} dy={-440} noLine dot={K.orange} size={40} />
    {/* SOLUSI */}
    <Tag text="ILUSTRASI" at={81.2} out={103.6} />
    <Pill text="kuncinya: membasahi gambut" {...C} at={84.8} out={86.9} dy={-440} noLine dot={K.cyan} size={40} />
    <At name="dam" text="sekat kanal" sub="AIR TERTAHAN" at={87.3} out={90.0} dx={-60} dy={-330} dot={K.green} size={40} />
    <At name="well" text="sumur bor" sub="MENYIRAM SAMPAI KE DALAM" at={90.2} out={93.3} dx={0} dy={-330} dot={K.cyan} size={40} />
    <Pill text="gambut basah lagi" {...C} at={93.6} out={96.4} dy={-440} noLine dot={K.green} size={42} />
    <Pill text="api permukaan: padam sehari" {...C} at={97.0} out={99.9} dy={-440} noLine dot={K.green} size={38} />
    <Pill text="bara gambut: berbulan-bulan" {...C} at={100.2} out={103.6} dy={-440} noLine dot={K.red} size={38} />
    <Credit at={110.0} out={113.8} />
  </AbsoluteFill>
);

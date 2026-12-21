import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #17 (rule 47): ONE continuous camera, slow zoom in / zoom out, no cuts.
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
        Sumber: NASA, ESA
      </div>
    </div>
  );
};

const C = { x: 540, y: 760 };
/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <Tag text="ILUSTRASI" at={0.4} out={120.6} />
    {/* HOOK */}
    <BigNum at={2.4} out={6.9} num="13,5 miliar" unit="TAHUN" sub="UMUR CAHAYA YANG DILIHATNYA" top={300} size={120} color="#d8d8d2" />
    <Pill text="lebih tua dari Bumi" {...C} at={7.0} out={9.3} dy={-440} noLine dot={K.cyan} size={40} />
    <Pill text="punya mesin waktu?" {...C} at={10.6} out={13.0} dy={-440} noLine dot={K.red} size={42} />
    {/* rahasianya: cahaya */}
    <At name="galaxy" text="galaksi yang sangat jauh" at={14.6} out={18.4} dy={150} dot={K.yellow} size={38} />
    <Pill text="butuh miliaran tahun" {...C} at={19.0} out={22.0} dy={-440} noLine dot={K.orange} size={42} />
    <Pill text="yang kita lihat = masa lalu" {...C} at={22.3} out={25.6} dy={-440} noLine dot={K.yellow} size={38} />
    <Pill text="cahayanya sangat redup" {...C} at={26.0} out={29.6} dy={-440} noLine dot={K.orange} size={40} />
    <Pill text="melar → inframerah" sub="CAHAYA PANAS" {...C} at={31.0} out={34.1} dy={-440} noLine dot={K.red} size={42} />
    <Pill text="tak terlihat mata" {...C} at={34.2} out={36.2} dy={-440} noLine dot={K.red} size={42} />
    {/* cermin raksasa */}
    <At name="mirror" text="cermin 6,5 meter" at={37.4} out={41.8} dy={-360} dot={K.yellow} size={42} />
    <At name="hubble" text="Hubble: 2,4 m" at={42.2} out={44.5} dx={-330} dy={60} dot={K.cyan} size={38} />
    <At name="hoop" text="ruang di roket ±4,5 m" sub="CERMIN TIDAK MUAT" at={43.6} out={47.4} dy={380} dot={K.red} size={36} />
    <BigNum at={47.6} out={50.2} num="18" unit="KEPING" sub="SEGI ENAM" top={300} size={170} color="#d8d8d2" />
    <At name="seg" text="dilapisi emas" sub="JAUH LEBIH TIPIS DARI RAMBUT" at={50.3} out={53.2} dy={-380} dot={K.yellow} size={40} />
    <Pill text="dilipat seperti origami" {...C} at={53.4} out={55.6} dy={-440} noLine dot={K.orange} size={40} />
    {/* masalah kedua */}
    <Pill text="yang ditangkap: panas" {...C} at={56.4} out={59.4} dy={-440} noLine dot={K.orange} size={40} />
    <Pill text="teleskop harus sangat dingin" {...C} at={59.6} out={62.8} dy={-440} noLine dot={K.cyan} size={36} />
    <Pill text="panasnya sendiri membutakan" {...C} at={62.9} out={65.4} dy={-440} noLine dot={K.red} size={36} />
    <BigNum at={66.2} out={69.1} num="5" unit="LAPIS" sub="SEUKURAN LAPANGAN TENIS" top={300} size={170} color="#d8d8d2" />
    <At name="hot" text="±85°C" sub="SISI MENGHADAP MATAHARI" at={69.3} out={72.6} dx={160} dy={260} dot={K.red} size={44} />
    <At name="cold" text="−233°C" sub="SISI TELESKOP" at={72.8} out={76.3} dx={160} dy={-320} dot={K.cyan} size={44} />
    {/* peluncuran + membuka diri */}
    <BigNum at={76.5} out={80.6} num="Desember 2021" sub="DILUNCURKAN" top={300} size={110} color="#d8d8d2" />
    <Pill text="membuka dirinya sendiri" {...C} at={81.4} out={83.1} dy={-440} noLine dot={K.orange} size={40} />
    <BigNum at={83.2} out={86.8} num="1,5 juta km" sub="DARI BUMI" top={300} size={120} color="#d8d8d2" />
    <BigNum at={87.0} out={91.4} num="300+" unit="TITIK" sub="SATU GAGAL = MISI SELESAI" top={300} size={150} color="#d8d8d2" />
    <Pill text="tak ada yang bisa memperbaiki" {...C} at={91.6} out={94.0} dy={-440} noLine dot={K.red} size={36} />
    <Pill text="dua minggu kemudian" {...C} at={94.2} out={96.2} dy={-440} noLine dot={K.cyan} size={40} />
    <At name="mirror" text="terkunci sempurna ✓" at={96.4} out={99.2} dy={-380} dot={K.green} size={40} />
    {/* hasil */}
    <At name="z14" text="galaksi MoM-z14" sub="DITEMUKAN WEBB" at={101.0} out={102.4} dy={-300} dot={K.red} size={40} />
    <BigNum at={102.5} out={106.4} num="280 juta" unit="TAHUN" sub="SETELAH ALAM SEMESTA LAHIR" top={300} size={120} color="#d8d8d2" />
    <Pill text="bukan mesin waktu" {...C} at={107.4} out={110.0} dy={-440} noLine dot={K.red} size={42} />
    <Pill text="besar · dingin · sabar" {...C} at={110.3} out={114.6} dy={-440} noLine dot={K.yellow} size={42} />
    <Credit at={116.8} out={121.0} />
  </AbsoluteFill>
);

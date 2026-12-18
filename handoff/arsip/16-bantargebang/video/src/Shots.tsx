import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #16 (rule 47): ONE continuous camera, slow zoom in / zoom out, no cuts.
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
        Sumber: DLH DKI Jakarta, Kompas, Antara
      </div>
    </div>
  );
};

const C = { x: 540, y: 760 };
/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    {/* HOOK */}
    <Tag text="ILUSTRASI" at={0.4} out={24.8} />
    <At name="peak" text="setinggi gedung 16 lantai" sub="TPST BANTARGEBANG · BEKASI" at={1.1} out={6.6} dy={-300} dot={K.yellow} size={40} />
    <Pill text="isinya: sampah" {...C} at={6.8} out={8.8} dy={-440} noLine dot={K.orange} size={42} />
    <Pill text="sampahnya berkembang biak?" {...C} at={11.0} out={13.0} dy={-440} noLine dot={K.red} size={38} />
    {/* ikuti satu kantong */}
    <At name="house" text="satu rumah di Jakarta" at={14.9} out={17.8} dx={0} dy={-330} dot={K.yellow} size={40} />
    <At name="bag" text="kantong sampah" at={18.6} out={22.2} dx={-180} dy={-300} dot={K.red} size={40} />
    <At name="gate" text="Bantargebang" sub="KELUAR KOTA · BEKASI" at={23.4} out={27.6} dx={0} dy={-280} dot={K.yellow} size={40} />
    <BigNum at={28.6} out={33.9} num="±7.000" unit="TON" sub="SAMPAH JAKARTA SETIAP HARI" top={300} size={150} color="#d8d8d2" />
    {/* ditimbun */}
    <Tag text="ILUSTRASI" at={34.0} out={116.0} />
    <At name="dump" text="tidak dipilah · tidak diolah" at={35.6} out={38.2} dx={0} dy={-330} dot={K.red} size={38} />
    <Pill text="cuma ditimbun" {...C} at={38.4} out={40.4} dy={-440} noLine dot={K.orange} size={42} />
    <Pill text="besoknya ditimpa sampah baru" {...C} at={40.5} out={42.5} dy={-440} noLine dot={K.orange} size={36} />
    <BigNum at={44.9} out={48.5} num="sejak 1989" sub="SETIAP HARI" top={300} size={140} color="#d8d8d2" />
    {/* 110 ha: hanya bisa naik */}
    <At name="site" text="110 hektare" sub="LAHAN TIDAK BERTAMBAH" at={49.4} out={52.9} dx={0} dy={-300} dot={K.yellow} size={42} />
    <Pill text="tidak bisa melebar → naik" {...C} at={53.0} out={55.2} dy={-440} noLine dot={K.orange} size={38} />
    <Pill text="lapis demi lapis" {...C} at={55.3} out={57.7} dy={-440} noLine dot={K.orange} size={42} />
    <Pill text="bukan berkembang biak" {...C} at={58.4} out={60.8} dy={-440} noLine dot={K.red} size={40} />
    <Pill text="yang bertambah: kiriman kita" {...C} at={60.9} out={63.8} dy={-440} noLine dot={K.yellow} size={36} />
    {/* KLIMAKS */}
    <At name="vent" text="sampah membusuk" sub="MENGELUARKAN GAS METANA" at={66.5} out={70.2} dx={60} dy={-300} dot={K.orange} size={40} />
    <Pill text="lereng makin curam" {...C} at={70.3} out={72.4} dy={-440} noLine dot={K.red} size={40} />
    <BigNum at={72.5} out={75.0} num="Maret 2026" top={300} size={130} color="#d8d8d2" />
    <At name="slide" text="lereng longsor" at={75.2} out={78.3} dx={120} dy={-300} dot={K.red} size={42} />
    <BigNum at={76.4} out={78.3} num="7" unit="ORANG" sub="MENINGGAL" top={300} size={170} color="#d8d8d2" />
    <BigNum at={79.4} out={83.3} num="puluhan juta" unit="TON" sub="JAUH MELEBIHI KAPASITAS" top={300} size={110} color="#d8d8d2" />
    {/* SOLUSI */}
    <BigNum at={84.8} out={89.4} num="Agustus 2026" sub="HANYA MENERIMA SAMPAH SISA" top={300} size={120} color="#d8d8d2" />
    <At name="bins" text="dipilah dari rumah" sub="YANG BISA DIDAUR ULANG" at={89.6} out={93.7} dx={-80} dy={-330} dot={K.green} size={40} />
    <At name="rdf" text="pabrik RDF" sub="BAHAN BAKAR PENGGANTI BATU BARA" at={97.0} out={101.2} dx={0} dy={-300} dot={K.cyan} size={42} />
    <At name="house" text="satu rumah" at={103.6} out={105.4} dx={0} dy={-300} dot={K.yellow} size={40} />
    <Pill text="jutaan kantong seperti itu" {...C} at={105.6} out={108.2} dy={-440} noLine dot={K.orange} size={38} />
    <Pill text="mulai memilah dari rumah" {...C} at={110.4} out={113.2} dy={-440} noLine dot={K.green} size={40} />
    <Credit at={113.0} out={116.4} />
  </AbsoluteFill>
);

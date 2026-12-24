import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #14 (rule 47): ONE continuous camera, slow zoom in / zoom out, no cuts.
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
        Sumber: BPLS, Mazzini dkk. (2012), Wikipedia
      </div>
    </div>
  );
};

/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    {/* HOOK: today's mud lake */}
    <At name="vent" text="Porong, Sidoarjo" sub="JAWA TIMUR · HARI INI" at={1.5} out={6.3} dy={-330} dot={K.yellow} size={42} />
    <At name="vent" text="pusat semburan" at={7.0} out={10.4} dy={-260} dot={K.orange} />
    {/* MASALAH */}
    <Tag text="ILUSTRASI 2006" at={11.0} out={18.1} />
    <BigNum at={11.0} out={14.6} num="29 Mei 2006" top={300} size={140} color="white" />
    <At name="rig" text="sumur pengeboran gas" at={15.6} out={18.1} dy={-260} dot={K.orange} size={36} />
    <BigNum at={19.4} out={22.5} num="180.000" unit="m³" sub="LUMPUR PER HARI · PUNCAKNYA" top={300} size={160} />
    <Pill text="70+ kolam renang olimpiade" sub="SETIAP HARI" x={540} y={760} at={23.0} out={25.8} dy={-440} noLine dot={K.cyan} />
    <At name="village" text="desa tertimbun" sub="SAMPAI ATAP" at={28.5} out={32.4} dx={120} dy={240} dot={K.red} size={36} />
    <BigNum at={29.6} out={32.5} num="40.000+" sub="ORANG KEHILANGAN RUMAH" top={300} size={160} color="#d8d8d2" />
    <Tag text="ILUSTRASI" at={32.7} out={37.6} />
    <At name="fire" text="pipa gas meledak" sub="DI BAWAH TANGGUL" at={33.9} out={36.6} dy={240} dot={K.red} size={36} />
    <BigNum at={35.1} out={37.6} num="13" unit="PEKERJA" sub="TEWAS" top={300} size={170} color="#d8d8d2" />
    {/* PENANGANAN */}
    <BigNum at={37.8} out={39.9} num="2007" top={300} size={170} color="white" />
    <At name="balls" text="bola beton" sub="DIRANGKAI 4-4" at={39.3} out={43.6} dx={-180} dy={-260} dot={K.cyan} size={36} />
    <Pill text="GAGAL" sub="LUMPUR TETAP KELUAR" x={540} y={760} at={43.8} out={46.6} dy={-440} noLine dot={K.red} size={46} />
    {/* KLIMAKS: underground */}
    <Tag text="ILUSTRASI · KEDALAMAN DIPERKECIL" at={47.4} out={80.5} />
    <BigNum at={48.6} out={51.0} num="±3" unit="KM" sub="DI BAWAH TANAH" top={300} size={170} />
    <At name="clay" text="lempung tebal" at={53.4} out={57.4} dx={-60} dy={-150} dot={K.orange} size={36} />
    <At name="lime" text="batu kapur" sub="AIR PANAS BERTEKANAN" at={54.0} out={57.4} dx={120} dy={-420} dot={K.cyan} size={36} />
    <At name="crack" text="celah" at={58.1} out={61.0} dx={-220} dy={-120} dot={K.yellow} size={36} />
    <Pill text="Pengeboran? Gempa?" sub="PARA AHLI MASIH BERDEBAT" x={540} y={760} at={59.4} out={63.6} dy={-440} noLine dot={K.orange} size={42} />
    <Pill text="air naik, melumat lempung" sub="KELUAR SEBAGAI LUMPUR" x={540} y={760} at={64.0} out={67.9} dy={-440} noLine dot={K.cyan} size={38} />
    <Pill text="magma di kedalaman" sub="MEMANASKAN AIRNYA" x={540} y={760} at={69.4} out={73.6} dy={440} noLine dot={K.red} size={38} />
    <At name="mount" text="G. Arjuno-Welirang" at={71.4} out={73.6} dy={-200} dot={K.yellow} size={36} />
    <Pill text="Bukan pipa bocor" x={540} y={760} at={74.6} out={76.1} dy={-440} noLine dot={K.red} size={44} />
    <Pill text="Gunung lumpur baru lahir" sub="MUD VOLCANO" x={540} y={760} at={76.3} out={78.5} dy={-440} noLine dot={K.orange} size={44} />
    <Pill text="Tidak bisa disumbat" x={540} y={760} at={78.7} out={81.2} dy={-440} noLine dot={K.red} size={44} />
    {/* SOLUSI */}
    <At name="dykeW" text="tanggul" at={82.8} out={87.0} dx={160} dy={480} dot={K.green} size={38} />
    <BigNum at={84.2} out={87.2} num="11" unit="KM" sub="TANGGUL · TINGGI BELASAN METER" top={300} size={170} />
    <BigNum at={88.8} out={90.6} num="500+" unit="HA" sub="KOLAM LUMPUR" top={300} size={170} />
    <At name="dredger" text="kapal keruk" at={91.4} out={95.0} dy={-240} dot={K.orange} size={36} />
    <Pill text="→ Kali Porong → laut" x={540} y={760} at={92.4} out={95.0} dy={460} noLine dot={K.cyan} size={38} />
    <Pill text="Semburan melemah" sub="TAPI BELUM BERHENTI" x={540} y={760} at={95.6} out={98.9} dy={-440} noLine dot={K.orange} size={42} />
    <Credit at={102.6} out={106.8} />
  </AbsoluteFill>
);

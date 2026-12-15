import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, SCENES, ip, mono } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #13 style (LRT example, user 14 Dec): one object (the mosque), camera almost still,
   clean cuts at sentence pauses, held stills get a very slow push, info drawn on the object.
------------------------------------------------------------------- */
const pad = (n: number) => String(n).padStart(4, "0");
const PUSH = 0.03;

const Still: React.FC<{ src: string; p: number; clip?: string }> = ({ src, p, clip }) => (
  <Img
    src={staticFile(src)}
    style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", transform: `scale(${1 + PUSH * p})`, transformOrigin: "50% 45%", clipPath: clip }}
  />
);

export const View: React.FC<{ id: string }> = ({ id }) => {
  const f = useCurrentFrame();
  const s = SCENES.find((x) => x.id === id)!;
  const p = f / Math.max(1, s.n - 1);
  if (s.kind === "anim")
    return (
      <AbsoluteFill style={{ background: "#0b0f12" }}>
        <Video src={staticFile(`shots/${id}.mp4`)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
    );
  return (
    <AbsoluteFill style={{ background: "#0b0f12" }}>
      <Still src={`shots/${id}_still_${pad(s.still[0])}.png`} p={p} />
    </AbsoluteFill>
  );
};

const useT = () => useCurrentFrame() / useVideoConfig().fps;

/** label pinned to a projected 3D point of a (static-camera) shot, corrected for the still push */
const At: React.FC<{ name: string } & Omit<React.ComponentProps<typeof Pill>, "x" | "y">> = ({ name, ...p }) => {
  const f = useCurrentFrame();
  const a = PROJ[name];
  if (!a) return null;
  const shot = SCENES.find((s) => s.id === name.split(".")[0])!;
  let [x, y] = a;
  if (shot.kind !== "anim") {
    const k = 1 + PUSH * Math.max(0, Math.min(1, (f - shot.f0) / Math.max(1, shot.n - 1)));
    x = 540 + (x - 540) * k;
    y = 864 + (y - 864) * k;
  }
  return <Pill x={x} y={y} {...p} />;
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
        Sumber: USGS, National Geographic, Wikipedia
      </div>
    </div>
  );
};

/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    {/* HOOK */}
    <At name="C.masjid" text="Masjid Raya Baiturrahman" sub="BANDA ACEH" at={6.4} out={9.2} dy={-300} dot={K.yellow} size={44} />
    <BigNum at={9.45} out={12.3} num="1881" sub="DIBANGUN LAGI" top={300} size={190} />
    <Pill text="Masjid lama dibakar" sub="PERANG ACEH · 1873" x={540} y={760} at={12.5} out={15.05} dy={-440} noLine dot={K.red} />
    {/* MASALAH */}
    <BigNum at={15.3} out={18.5} num="26 Des 2004" sub="MINGGU PAGI" top={300} size={140} color="white" />
    <BigNum at={18.75} out={20.85} num="07.59" sub="WIB" top={300} size={190} color="white" />
    <BigNum at={21.05} out={25.2} num="M 9,1" sub="GEMPA DI BARAT SUMATRA" top={300} size={190} />
    <Pill text="Menara retak & miring" x={540} y={760} at={26.8} out={28.4} dy={420} noLine dot={K.orange} />
    <Pill text="Belum ada sirene tsunami" x={540} y={760} at={33.0} out={34.7} dy={-430} noLine dot={K.red} />
    <Tag text="ILUSTRASI" at={34.9} out={39.35} />
    <Pill text="Laut surut" sub="TANDA BAHAYA, TAPI TIDAK ADA YANG TAHU" x={540} y={760} at={35.6} out={39.25} dy={-430} noLine dot={K.cyan} />
    <BigNum at={39.55} out={41.6} num="±20" unit="MENIT" sub="SETELAH GEMPA" top={300} size={190} />
    <Tag text="ILUSTRASI" at={41.6} out={53.9} />
    <At name="L.masjid" text="masjid" at={44.2} out={47.2} dx={200} dy={-220} dot={K.yellow} size={34} />
    <BigNum at={44.6} out={47.2} num="3–4" unit="KM" sub="AIR MASUK KE DARATAN" top={300} size={170} />
    {/* PENANGANAN */}
    <Pill text="Ratusan orang berlindung" sub="DI DALAM MASJID" x={540} y={760} at={51.0} out={54.0} dy={-440} noLine dot={K.green} />
    <At name="O.masjid" text="masjid: kokoh" at={55.6} out={58.1} dy={-240} dot={K.green} size={36} />
    <Tag text="ILUSTRASI" at={58.3} out={72.9} />
    <At name="P.dinding" text="dinding bata tebal" at={59.6} out={61.3} dx={300} dy={-300} dot={K.orange} size={36} />
    <At name="P.fondasi" text="fondasi kuat" at={58.45} out={61.3} dx={300} dy={260} dot={K.yellow} size={36} />
    <At name="P.rumah" text="rumah biasa" at={59.0} out={61.3} dx={-120} dy={-260} dot={K.red} size={30} />
    {/* KLIMAKS */}
    <Pill text="Tidak runtuh" x={540} y={760} at={70.4} out={72.9} dy={-440} noLine dot={K.green} size={46} />
    <BigNum at={74.8} out={79.6} num="160.000+" sub="MENINGGAL ATAU HILANG DI ACEH" top={300} size={150} color="#d8d8d2" />
    {/* SOLUSI */}
    <Pill text="Tempat pengungsian" x={540} y={760} at={80.8} out={82.6} dy={-440} noLine dot={K.orange} />
    <Pill text="2 minggu kemudian" sub="DIPAKAI SALAT LAGI" x={540} y={760} at={82.8} out={85.8} dy={-440} noLine dot={K.green} />
    <At name="Z.sirene" text="sirene tsunami" at={89.2} out={90.3} dy={-260} dot={K.red} />
    <Tag text="ILUSTRASI" at={90.34} out={95.9} />
    <At name="AA.atap" text="atap: tempat berlindung" at={90.65} out={95.9} dy={-300} dot={K.green} size={36} />
    <At name="AA.lantai" text="lantai dasar terbuka" sub="AIR BISA LEWAT" at={92.4} out={95.9} dy={300} dot={K.cyan} size={36} />
    <At name="AB.evak" text="gedung evakuasi" at={96.1} out={101.3} dy={-260} dot={K.cyan} size={36} />
    <At name="AB.masjid" text="masjid" at={97.3} out={101.3} dy={-220} dot={K.yellow} size={36} />
    <Credit at={111.6} out={115.6} />
  </AbsoluteFill>
);

export const _u = { mono };

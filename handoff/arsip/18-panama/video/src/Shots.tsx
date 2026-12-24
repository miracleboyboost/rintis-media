import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #18 (rule 47): ONE continuous camera, slow zoom in / zoom out, no cuts.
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
        Sumber: Autoridad del Canal de Panamá (ACP)
      </div>
    </div>
  );
};

const C = { x: 540, y: 760 };
const N = (p: Omit<React.ComponentProps<typeof Pill>, "x" | "y">) => <Pill {...C} dy={-440} noLine {...p} />;
const G = "#d8d8d2";
/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <Tag text="ILUSTRASI" at={0.4} out={174.3} />
    {/* HOOK */}
    <At name="lockD" text="kapal puluhan ribu ton" at={1.0} out={4.2} dy={-300} dot={K.yellow} size={38} />
    <BigNum at={4.3} out={7.4} num="26" unit="METER" sub="≈ GEDUNG 9 LANTAI" top={300} size={170} color={G} />
    <N text="tanpa pompa?" at={7.5} out={9.0} dot={K.red} size={44} />
    {/* dulu */}
    <N text="New York → San Francisco" sub="MEMUTARI AMERIKA SELATAN" at={9.3} out={15.2} dot={K.cyan} size={36} />
    <BigNum at={15.4} out={19.6} num="20.000+" unit="KM" sub="± 2 BULAN DI LAUT" top={300} size={150} color={G} />
    <N text="Atlantik ↔ Pasifik" at={21.4} out={24.4} dot={K.cyan} size={42} />
    <BigNum at={24.5} out={27.4} num="80" unit="KM" sub="LEBAR DARATAN" top={300} size={170} color={G} />
    <N text="berbukit · berhutan" at={28.2} out={30.2} dot={K.orange} size={42} />
    <At name="swampc" text="rawa penuh nyamuk" at={30.3} out={32.4} dy={-360} dot={K.red} size={40} />
    {/* Prancis */}
    <BigNum at={31.7} out={34.4} num="1881" sub="PRANCIS MULAI MENGGALI" top={300} size={170} color={G} />
    <N text="pembangun Terusan Suez" at={34.5} out={38.7} dot={K.cyan} size={38} />
    <At name="cut" text="parit rata dengan laut" at={38.9} out={42.3} dy={-340} dot={K.yellow} size={40} />
    <At name="slide" text="longsor terus" at={43.4} out={45.0} dy={-340} dot={K.red} size={42} />
    <N text="malaria · demam kuning" at={45.1} out={47.6} dot={K.red} size={40} />
    <BigNum at={47.7} out={50.9} num="20.000+" unit="PEKERJA" sub="TEWAS" top={300} size={140} color={G} />
    <BigNum at={51.0} out={55.3} num="1889" sub="PROYEK PRANCIS BANGKRUT" top={300} size={170} color={G} />
    {/* Amerika */}
    <BigNum at={55.5} out={59.3} num="1904" sub="AMERIKA MENGAMBIL ALIH" top={300} size={170} color={G} />
    <N text="musuh pertama: nyamuk" at={59.5} out={62.1} dot={K.red} size={40} />
    <N text="rawa dikeringkan" at={62.2} out={63.5} dot={K.cyan} size={42} />
    <At name="campUSh" text="rumah berkawat kasa" at={63.6} out={65.8} dy={-330} dot={K.yellow} size={40} />
    <N text="demam kuning hilang ✓" at={65.9} out={68.7} dot={K.green} size={40} />
    {/* ganti akal */}
    <N text="bukit TIDAK digali rata" at={69.2} out={73.4} dot={K.orange} size={40} />
    <At name="damc" text="Sungai Chagres dibendung" at={73.6} out={76.6} dy={-300} dot={K.yellow} size={38} />
    <BigNum at={76.7} out={79.6} num="26" unit="METER" sub="DANAU GATUN, DI ATAS LAUT" top={300} size={170} color={G} />
    <N text="kapalnya yang dinaikkan" at={79.7} out={82.8} dot={K.yellow} size={40} />
    {/* tangga air */}
    <N text="tangga air" at={83.0} out={85.2} dot={K.cyan} size={46} />
    <BigNum at={85.3} out={88.2} num="320" unit="METER" sub="PANJANG SATU KOLAM" top={300} size={170} color={G} />
    <N text="pintu baja raksasa" at={88.3} out={90.2} dot={K.yellow} size={42} />
    <N text="kapal masuk, pintu ditutup" at={90.3} out={92.6} dot={K.cyan} size={38} />
    <N text="katup dibuka" at={92.8} out={94.0} dot={K.red} size={44} />
    <At name="culvert" text="terowongan di dinding" sub="AIR DANAU MENGALIR SENDIRI" at={94.1} out={97.6} dy={-320} dot={K.cyan} size={38} />
    <N text="menyembur dari lantai kolam" at={97.7} out={99.6} dot={K.cyan} size={36} />
    <N text="kapal terangkat pelan-pelan" at={99.7} out={102.1} dot={K.yellow} size={36} />
    <BigNum at={102.2} out={106.0} num="±8" unit="METER" sub="± 10 MENIT PER TINGKAT" top={300} size={170} color={G} />
    <N text="3 tingkat → danau" at={106.1} out={108.4} dot={K.yellow} size={44} />
    <At name="gap" text="celah 60 cm" sub="KIRI DAN KANAN" at={108.6} out={111.3} dy={-330} dot={K.red} size={42} />
    <At name="mule" text="lokomotif listrik" sub="MENJAGA KAPAL TETAP LURUS" at={111.4} out={114.4} dy={-330} dot={K.yellow} size={40} />
    <N text="sisi Pasifik: kebalikannya" sub="AIR DIBUANG, KAPAL TURUN" at={114.5} out={119.6} dot={K.cyan} size={36} />
    {/* dibuka */}
    <BigNum at={119.9} out={124.1} num="15 Agustus 1914" sub="TERUSAN DIBUKA" top={300} size={100} color={G} />
    <BigNum at={124.3} out={129.7} num="< 10.000" unit="KM" sub="NEW YORK → SAN FRANCISCO" top={300} size={130} color={G} />
    <BigNum at={130.0} out={132.6} num="1999" sub="DISERAHKAN KE PANAMA" top={300} size={170} color={G} />
    <At name="flag" text="bendera Panama" at={132.7} out={134.8} dy={-280} dot={K.yellow} size={40} />
    <BigNum at={135.0} out={137.5} num="2016" sub="KOLAM BARU" top={300} size={170} color={G} />
    <At name="newl" text="untuk kapal lebih besar" at={137.6} out={139.4} dy={-300} dot={K.yellow} size={38} />
    <BigNum at={139.5} out={142.4} num="60%" sub="AIRNYA DIPAKAI ULANG" top={300} size={170} color={G} />
    {/* harganya */}
    <N text="tapi ada harganya" at={142.6} out={144.3} dot={K.red} size={42} />
    <BigNum at={144.4} out={147.6} num="200 juta" unit="LITER" sub="AIR TAWAR PER KAPAL" top={300} size={120} color={G} />
    <At name="outlet" text="terbuang ke laut" at={147.7} out={149.7} dy={-300} dot={K.red} size={42} />
    <BigNum at={149.9} out={153.4} num="2023" sub="KEMARAU PANJANG" top={300} size={170} color={G} />
    <At name="lakec" text="danau surut" at={153.5} out={155.7} dy={-300} dot={K.orange} size={42} />
    <BigNum at={155.8} out={159.7} num="36 → 24" sub="KAPAL PER HARI" top={300} size={140} color={G} />
    {/* penutup */}
    <N text="bukan diangkat mesin" at={159.9} out={162.9} dot={K.red} size={42} />
    <N text="diangkat air hujan" at={163.0} out={167.8} dot={K.cyan} size={44} />
    <N text="manusia cuma membuka pintunya" at={168.0} out={170.6} dot={K.yellow} size={34} />
    <Credit at={170.8} out={174.4} />
  </AbsoluteFill>
);

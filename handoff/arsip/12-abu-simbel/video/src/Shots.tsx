import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, SCENES, ip, mono, sans } from "./theme";
import { BigNum, Pill, Source } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #12 style (LRT example, user 14 Dec): one object (the temple), camera almost still,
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
        <Video src={staticFile(`shots/${id === "AA" ? "AA_cut" : id}.mp4`)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
    );
  if (s.kind === "pair") {
    // P: saw-cut grid appears over the same facade, wiping top -> bottom
    const w = ip(f, [12, 48], [0, 100], (x) => x);
    return (
      <AbsoluteFill style={{ background: "#0b0f12" }}>
        <Still src={`shots/${id}_still_${pad(s.still[0])}.png`} p={p} />
        <Still src={`shots/${id}_still_${pad(s.still[1])}.png`} p={p} clip={`inset(0 0 ${100 - w}% 0)`} />
      </AbsoluteFill>
    );
  }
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

/** "LANGKAH 1/2/3" chip, top centre */
const Step: React.FC<{ n: number; text: string; at: number; out: number }> = ({ n, text, at, out }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.3], [0, 1]) * ip(t, [out - 0.3, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 190, display: "flex", justifyContent: "center", opacity: p, transform: `translateY(${(1 - p) * -20}px)` }}>
      <div style={{ display: "flex", alignItems: "center", background: "rgba(255,255,255,0.96)", borderRadius: 999, boxShadow: "0 6px 18px rgba(0,0,0,0.35)", overflow: "hidden" }}>
        <span style={{ background: K.yellow, color: K.ink, fontFamily: sans, fontWeight: 800, fontSize: 40, padding: "10px 24px 12px" }}>LANGKAH {n}</span>
        <span style={{ color: K.ink, fontFamily: sans, fontWeight: 800, fontSize: 40, padding: "10px 28px 12px 22px" }}>{text}</span>
      </div>
    </div>
  );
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
        Sumber: UNESCO, ICOMOS, Ahram Online
      </div>
    </div>
  );
};

/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    {/* MASALAH */}
    <BigNum at={1.6} out={3.35} num="3.200+" unit="TAHUN" sub="KUIL BESAR ABU SIMBEL · MESIR" top={300} size={170} />
    <Pill text="Ramses II" sub="FIRAUN MESIR KUNO" x={540} y={760} at={7.2} out={9.25} dy={500} noLine dot={K.yellow} size={44} />
    <Pill text="Dipahat di tebing batu" sub="TEPI SUNGAI NIL" x={540} y={760} at={9.4} out={11.85} dy={-420} noLine dot={K.cyan} />
    <At name="E.measure" text="±20 m" sub="TIAP PATUNG" at={13.7} out={15.8} dx={-200} dy={-520} dot={K.orange} size={46} />
    <Pill text="Bendungan Tinggi Aswan" sub="DIBANGUN TAHUN 1960-AN" x={540} y={760} at={18.2} out={20.55} dy={-420} noLine dot={K.cyan} />
    <At name="G.lake" text="permukaan danau nanti" at={21.84} out={24.6} dy={-120} dot={K.blue} />
    <Tag text="ILUSTRASI" at={24.64} out={27.65} />
    {/* HAMBATAN */}
    <Pill text="Bukan bangunan" sub="DIPAHAT MENYATU DENGAN GUNUNG" x={540} y={760} at={28.8} out={30.65} dy={-440} noLine dot={K.red} />
    <At name="J.hall" text="ruang dipahat di dalam batu" at={31.0} out={35.4} dy={-300} dot={K.yellow} size={34} />
    <At name="J.sanct" text="ruang terdalam" at={32.0} out={35.4} dy={260} dot={K.yellow} size={34} />
    {/* PENANGANAN */}
    <BigNum at={35.77} out={40.1} num="1964" sub="TIM DARI BANYAK NEGARA · UNESCO" top={300} size={190} />
    <Step n={1} text="Bendungan sementara" at={40.17} out={45.8} />
    <At name="L.cofferdam" text="menahan air yang naik" at={42.0} out={45.8} dy={-260} dot={K.cyan} />
    <Step n={2} text="Gali batu di atas kuil" at={45.85} out={51.95} />
    <Step n={3} text="Potong" at={52.02} out={75.4} />
    <At name="N.saw" text="gergaji tangan" sub="BUKAN GERGAJI MESIN" at={55.0} out={57.95} dy={-420} dot={K.orange} />
    <Pill text="potongan > 8 mm" sub="AKAN TERLIHAT SAAT DISUSUN" x={540} y={760} at={59.4} out={63.5} dy={-440} noLine dot={K.red} />
    <BigNum at={65.39} out={69.5} num="1.000+" unit="BLOK" sub="BERAT SAMPAI 30 TON PER BLOK" top={300} size={170} />
    <At name="R.block" text="tiap blok diberi nomor" at={72.8} out={75.4} dy={-330} dot={K.red} />
    {/* KLIMAKS */}
    <At name="S.mid" text="65 m lebih tinggi · 200 m" at={75.6} out={79.8} dy={-200} dot={K.orange} size={40} />
    <At name="S.old" text="lokasi lama" at={76.4} out={79.8} dx={160} dy={180} dot={K.blue} size={32} />
    <At name="S.new" text="lokasi baru" at={77.8} out={79.8} dy={-160} dot={K.green} size={32} />
    <At name="V.dome" text="kubah beton" at={84.9} out={86.88} dy={-330} dot={K.cyan} />
    <Pill text="Gunung buatan" sub="SUPAYA TAMPAK SEPERTI SEMULA" x={540} y={760} at={87.9} out={91.6} dy={-430} noLine dot={K.orange} />
    <BigNum at={91.64} out={97.1} num="22 Sep 1968" sub="KUIL BERDIRI LAGI" top={300} size={140} color="white" />
    <Pill text="Tempat lama tenggelam" x={540} y={760} at={97.9} out={100.25} dy={-430} noLine dot={K.blue} />
    {/* TWIST */}
    <At name="AA.sanct" text="22 Feb · 22 Okt" sub="2× SETAHUN" at={108.8} out={112.8} dy={-380} dot={K.yellow} size={44} />
    <At name="AB.lit" text="dulu 21 → sekarang 22" sub="DISEBUT BERGESER SEHARI" at={114.1} out={117.5} dy={-430} dot={K.yellow} />
    <Source text="SUMBER: AHRAM ONLINE" at={114.1} out={117.5} />
    <Credit at={125.9} out={130.2} />
  </AbsoluteFill>
);

export const _u = { mono };

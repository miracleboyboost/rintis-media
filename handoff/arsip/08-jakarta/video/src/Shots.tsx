import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip } from "./theme";
import { BigNum, Pill, Source } from "./ui/Kit";
import { PROJ } from "./proj";

const useT = () => useCurrentFrame() / useVideoConfig().fps;

/* ------------------------------------------------------------------
   Blender shots (Colab L4). Each cut lands with a short whip: blur + slight zoom.
------------------------------------------------------------------- */
export const View: React.FC<{ id: string; whip?: boolean }> = ({ id, whip = true }) => {
  const f = useCurrentFrame();
  const b = whip ? ip(f, [0, 5], [14, 0]) : 0;
  const s = whip ? ip(f, [0, 6], [1.07, 1]) : 1;
  return (
    <AbsoluteFill style={{ background: "#0b0f12" }}>
      <Video src={staticFile(`shots/${id}.mp4`)} muted style={{ width: "100%", height: "100%", objectFit: "cover", filter: b > 0.1 ? `blur(${b}px)` : undefined, transform: `scale(${s})` }} />
    </AbsoluteFill>
  );
};

/** projected 3D anchor (Blender camera -> 1080x1920 px) for the current frame of a shot */
const useAnchor = (shot: string, name: string): [number, number] => {
  const f = useCurrentFrame();
  const tab = PROJ[shot]?.[name];
  if (!tab || !tab.length) return [540, 960];
  return tab[Math.max(0, Math.min(tab.length - 1, f))];
};

type O = React.FC<{ t0: number }>;
const A = (t0: number, abs: number) => abs - t0;

const Tracked: React.FC<{ shot: string; name: string } & Omit<React.ComponentProps<typeof Pill>, "x" | "y">> = ({ shot, name, ...p }) => {
  const [x, y] = useAnchor(shot, name);
  return <Pill x={x} y={y} {...p} />;
};

/** 2000 -> 2012 year counter (time-lapse) */
const Years: React.FC<{ at: number; to: number }> = ({ at, to }) => {
  const t = useT();
  const k = Math.round(ip(t, [at, to], [2000, 2012], (x) => x));
  return <BigNum at={at} num={String(k)} sub="AIR LAUT MULAI MASUK" size={180} />;
};

export const OVERLAYS: Record<string, O> = {
  A2: ({ t0 }) => <Tracked shot="A2" name="mosque" text="Masjid Wal Adhuna" sub="MUARA BARU · JAKARTA UTARA" at={A(t0, 6.3)} dy={-260} dot={K.cyan} />,
  B1: ({ t0 }) => <BigNum at={A(t0, 10.9)} num="1996" sub="MASIH DI DARATAN" size={180} />,
  C1: ({ t0 }) => <Years at={A(t0, 15.79)} to={A(t0, 20.6)} />,
  D1: ({ t0 }) => <Tracked shot="D1" name="sea" text="Laut naik" sub="± 3–4 mm / TAHUN" at={A(t0, 24.65)} dx={170} dy={-300} dot={K.cyan} />,
  D2: ({ t0 }) => <Tracked shot="D2" name="land" text="Tanah turun" sub="> 20 cm / TAHUN (DULU)" at={A(t0, 31.89)} dx={-180} dy={-320} dot={K.red} />,
  E1: ({ t0 }) => (
    <>
      <Tracked shot="E1" name="well" text="Sumur bor" at={A(t0, 38.77)} out={A(t0, 41.3)} dx={200} dy={-120} dot={K.orange} />
      <Tracked shot="E1" name="aq1" text="Air tanah" at={A(t0, 41.45)} dx={160} dy={-160} dot={K.cyan} />
    </>
  ),
  E2: ({ t0 }) => <Tracked shot="E2" name="clay" text="Lapisan lempung" sub="KEMPES SAAT AIRNYA DISEDOT" at={A(t0, 42.6)} dx={120} dy={-200} dot={K.orange} />,
  F1: ({ t0 }) => (
    <>
      <Tracked shot="F1" name="pluit" text="Lebih rendah dari laut" at={A(t0, 48.85)} out={A(t0, 51.8)} dx={60} dy={-200} dot={K.blue} />
      <Tracked shot="F1" name="tanggul" text="Tanggul laut" at={A(t0, 51.97)} dx={160} dy={-180} dot={K.cyan} />
    </>
  ),
  G1: ({ t0 }) => <Tracked shot="G1" name="tap" text="Air pipa (PAM)" at={A(t0, 56.2)} dx={-120} dy={-330} dot={K.cyan} />,
  G2: ({ t0 }) => <BigNum at={A(t0, 58.87)} num="82%" sub="WARGA SUDAH PAKAI AIR PIPA" size={210} />,
  G3: ({ t0 }) => (
    <>
      <BigNum at={A(t0, 64.79)} num="3,9" unit="cm" sub="RATA-RATA TURUN / TAHUN (2023)" size={200} />
      <Source text="DATA: DINAS SDA DKI × ITB · 255 TITIK" at={A(t0, 64.79)} />
    </>
  ),
};

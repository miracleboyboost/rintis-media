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

/** rupiah per US dollar, Jul 1997 -> Jan 1998 (market rate) */
const Rupiah: React.FC<{ at: number; to: number; out: number }> = ({ at, to, out }) => {
  const t = useT();
  const v = Math.round(ip(t, [at + 0.3, to], [2400, 17000], (x) => x * x) / 100) * 100;
  const s = v.toLocaleString("id-ID");
  return <BigNum at={at} out={out} num={`Rp ${s}`} sub="PER DOLAR AS · JUL 1997 → JAN 1998" size={150} color={K.red} />;
};

export const OVERLAYS: Record<string, O> = {
  A: ({ t0 }) => (
    <>
      <Tracked shot="A" name="habibie" text="B.J. Habibie" sub="MENRISTEK · DIRUT IPTN" at={A(t0, 0.84)} out={A(t0, 5.7)} dx={-120} dy={-300} dot={K.yellow} />
      <Tracked shot="A" name="nose" text="N250 Gatotkaca" sub="PROTOTIPE PA-1" at={A(t0, 6.97)} out={A(t0, 10.6)} dx={120} dy={-260} dot={K.cyan} />
      <Tracked shot="A" name="iptn" text="IPTN · Bandung" at={A(t0, 9.85)} out={A(t0, 12.3)} dx={0} dy={-200} dot={K.blue} />
      <BigNum at={A(t0, 12.9)} out={A(t0, 16.6)} num="1995" sub="10 AGUSTUS · TERBANG PERDANA" size={190} />
      <Tracked shot="A" name="plane" text="Hampir 1 jam di udara" at={A(t0, 16.78)} out={A(t0, 18.4)} dx={0} dy={-260} dot={K.cyan} />
      <Tracked shot="A" name="plane" text="Hari Kebangkitan" sub="TEKNOLOGI NASIONAL · 10 AGUSTUS" at={A(t0, 19.3)} out={A(t0, 23.2)} dx={0} dy={-300} dot={K.yellow} />
    </>
  ),
  B: ({ t0 }) => (
    <>
      <Tracked shot="B" name="plane" text="50 penumpang" at={A(t0, 24.11)} out={A(t0, 25.8)} dx={-60} dy={-280} dot={K.cyan} />
      <Tracked shot="B" name="aileron" text="Fly-by-wire" sub="KENDALI ELEKTRONIK" at={A(t0, 26.35)} out={A(t0, 31.8)} dx={-80} dy={-330} dot={K.cyan} />
      <Rupiah at={A(t0, 34.6)} to={A(t0, 36.6)} out={A(t0, 38.3)} />
      <Source text="KURS PASAR · DETIK, CNN INDONESIA" at={A(t0, 34.6)} out={A(t0, 38.3)} />
    </>
  ),
  D: ({ t0 }) => (
    <>
      <BigNum at={A(t0, 39.33)} out={A(t0, 42.0)} num="15 Jan 1998" sub="JALAN CENDANA · JAKARTA" size={150} />
      <Tracked shot="D" name="soeharto" text="Presiden Soeharto" at={A(t0, 42.45)} out={A(t0, 45.3)} dx={170} dy={-330} dot={K.red} />
      <Tracked shot="D" name="camdessus" text="Michel Camdessus" sub="DIREKTUR PELAKSANA IMF" at={A(t0, 43.0)} out={A(t0, 45.3)} dx={-60} dy={-260} dot={K.blue} />
      <Tracked shot="D" name="doc" text="Dana negara untuk IPTN" sub="DIHENTIKAN" at={A(t0, 46.45)} out={A(t0, 50.4)} dx={0} dy={-380} dot={K.yellow} />
      <Source text="LETTER OF INTENT IMF · 15 JAN 1998" at={A(t0, 46.45)} out={A(t0, 50.4)} />
    </>
  ),
  E: ({ t0 }) => (
    <>
      <Tracked shot="E" name="n250" text="Uji terbang lanjut" sub="PAKAI DANA SENDIRI" at={A(t0, 52.7)} out={A(t0, 55.9)} dx={0} dy={-300} dot={K.cyan} />
      <Tracked shot="E" name="n250" text="Sertifikasi" sub="TIDAK PERNAH SELESAI" at={A(t0, 56.07)} out={A(t0, 58.7)} dx={0} dy={-300} dot={K.red} />
      <BigNum at={A(t0, 58.95)} out={A(t0, 62.6)} num="Ribuan" sub="PEGAWAI IPTN DIRUMAHKAN" size={170} color={K.red} />
      <Pill text="Boeing" sub="AS" x={360} y={900} at={A(t0, 66.07)} out={A(t0, 68.1)} dx={0} dy={-260} dot={K.blue} />
      <Pill text="Embraer" sub="BRASIL" x={720} y={900} at={A(t0, 66.95)} out={A(t0, 68.1)} dx={0} dy={-120} dot={K.green} />
    </>
  ),
  G: ({ t0 }) => (
    <>
      <BigNum at={A(t0, 68.55)} out={A(t0, 72.6)} num="2017" sub="IPTN KINI BERNAMA PTDI" size={190} />
      <Tracked shot="G" name="n219" text="N219" sub="PTDI · 19 PENUMPANG" at={A(t0, 74.87)} out={A(t0, 78.2)} dx={0} dy={-280} dot={K.cyan} />
    </>
  ),
  H: ({ t0 }) => (
    <>
      <BigNum at={A(t0, 78.8)} out={A(t0, 82.0)} num="2020" sub="DIBONGKAR, DIBAWA LEWAT DARAT" size={190} />
      <Tracked shot="H" name="truck" text="Bandung → Yogyakarta" at={A(t0, 82.15)} out={A(t0, 84.9)} dx={0} dy={-300} dot={K.yellow} />
    </>
  ),
  I: ({ t0 }) => <Tracked shot="I" name="museum" text="Museum Dirgantara Mandala" sub="YOGYAKARTA" at={A(t0, 85.9)} out={A(t0, 88.2)} dx={0} dy={-260} dot={K.cyan} />,
};

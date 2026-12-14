import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono, sans } from "./theme";
import { BigNum, Pill, Source } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   ONE continuous Blender camera (Colab L4), played back to back, no cuts.
------------------------------------------------------------------- */
export const View: React.FC<{ id: string }> = ({ id }) => (
  <AbsoluteFill style={{ background: "#0b0f12" }}>
    <Video src={staticFile(`shots/${id}.mp4`)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
  </AbsoluteFill>
);

const useT = () => useCurrentFrame() / useVideoConfig().fps;

/** projected 3D anchor (global frame); null when off screen / hidden */
const useAnchor = (name: string): [number, number] | null => {
  const f = useCurrentFrame();
  const tab = PROJ[name];
  if (!tab) return null;
  const [x, y] = tab[Math.max(0, Math.min(tab.length - 1, f))];
  if (x < -40 || x > 1120 || y < 120 || y > 1880) return null;
  return [x, y];
};

/** label pinned to a 3D point; falls back to a fixed spot when the point is not on screen */
const Tracked: React.FC<{ name: string; fx?: number; fy?: number } & Omit<React.ComponentProps<typeof Pill>, "x" | "y">> = ({ name, fx, fy, ...p }) => {
  const a = useAnchor(name);
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (a) return <Pill x={a[0]} y={a[1]} {...p} />;
  // anchor off screen: hold the nearest on-screen position inside the label window (no jump), without the pointer line
  const tab = PROJ[name];
  const f0 = Math.round(p.at * fps), f1 = Math.round((p.out ?? p.at + 4) * fps);
  if (tab) {
    for (let d = 1; d <= f1 - f0; d++) {
      for (const g of [f - d, f + d]) {
        if (g < f0 || g > f1 || g < 0 || g >= tab.length) continue;
        const [x, y] = tab[g];
        if (x >= -40 && x <= 1120 && y >= 120 && y <= 1880) return <Pill x={x} y={y} noLine {...p} />;
      }
    }
  }
  return fx !== undefined && fy !== undefined ? <Pill x={fx} y={fy} noLine {...p} /> : null;
};

/** "LANGKAH 1/2/3" chip, top centre: the handling, step by step */
const Step: React.FC<{ n: number; text: string; at: number; out: number }> = ({ n, text, at, out }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.3], [0, 1]) * ip(t, [out - 0.3, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 160, display: "flex", justifyContent: "center", opacity: p, transform: `translateY(${(1 - p) * -20}px)` }}>
      <div style={{ display: "flex", alignItems: "center", background: "rgba(255,255,255,0.96)", borderRadius: 999, boxShadow: "0 6px 18px rgba(0,0,0,0.35)", overflow: "hidden" }}>
        <span style={{ background: K.yellow, color: K.ink, fontFamily: sans, fontWeight: 800, fontSize: 40, padding: "10px 24px 12px" }}>LANGKAH {n}</span>
        <span style={{ color: K.ink, fontFamily: sans, fontWeight: 800, fontSize: 40, padding: "10px 28px 12px 22px" }}>{text}</span>
      </div>
    </div>
  );
};

/** closing callback: 3 HARI -> 3 MENIT */
const Contrast: React.FC<{ at: number; mid: number; out: number }> = ({ at, mid, out }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.3], [0, 1]) * ip(t, [out - 0.5, out], [1, 0]);
  if (p <= 0) return null;
  const k = ip(t, [mid, mid + 0.5], [0, 1]);
  const stroke = { WebkitTextStroke: "12px #12171a", paintOrder: "stroke fill" as const };
  const row = (num: string, unit: string, color: string, o: number, s: number) => (
    <div style={{ display: "flex", alignItems: "baseline", gap: 18, opacity: o, transform: `scale(${s})` }}>
      <span style={{ fontFamily: sans, fontWeight: 800, fontSize: 190, lineHeight: 1, color, ...stroke }}>{num}</span>
      <span style={{ fontFamily: sans, fontWeight: 800, fontSize: 92, color, ...stroke, WebkitTextStroke: "8px #12171a" }}>{unit}</span>
    </div>
  );
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 300, display: "flex", flexDirection: "column", alignItems: "center", gap: 6, opacity: p }}>
      {row("3", "HARI", "white", 1 - 0.4 * k, 1)}
      <div style={{ fontFamily: mono, fontWeight: 700, fontSize: 34, color: "white", textShadow: "0 2px 6px rgba(0,0,0,0.85)", opacity: k }}>DISANDERA · DISELESAIKAN DALAM</div>
      {row("3", "MENIT", K.yellow, k, 0.8 + 0.2 * k)}
    </div>
  );
};

/** map credits (CC BY 4.0 / open data): shown small wherever the real map is on screen */
const MapCredit: React.FC<{ at: number; out: number; big?: boolean }> = ({ at, out, big }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.4], [0, 1]) * ip(t, [out - 0.4, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: big ? 300 : 70, display: "flex", justifyContent: "center", opacity: p * 0.92 }}>
      <div style={{ fontFamily: mono, fontWeight: 600, fontSize: big ? 22 : 17, letterSpacing: 0.4, color: "white", textShadow: "0 2px 4px rgba(0,0,0,0.85)", textAlign: "center", lineHeight: 1.5 }}>
        Peta: © ESA WorldCover 2021 (CC BY 4.0) · Elevasi: Mapzen Terrain Tiles
        {big ? (
          <>
            <br />
            Visualisasi 3D, bukan rekaman asli · Sumber: Kompas, Liputan6, Historia, Tirto
          </>
        ) : null}
      </div>
    </div>
  );
};

/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    {/* MASALAH */}
    <BigNum at={1.4} out={4.4} num="28 Maret 1981" sub="PUKUL 10.00 · DI ATAS SUMATRA SELATAN" size={130} color="white" />
    <Pill text="Garuda DC-9 “Woyla”" sub="PALEMBANG → MEDAN" x={540} y={760} at={5.9} out={8.9} dy={-420} noLine dot={K.cyan} />
    <Pill text="5 penumpang berdiri" sub="MENGELUARKAN SENJATA" x={540} y={700} at={10.2} out={13.0} dy={-380} noLine dot={K.red} />
    <BigNum at={14.3} out={18.6} num="48 + 5" sub="PENUMPANG + AWAK DISANDERA" size={180} color={K.red} />
    <Tracked name="pin_pen" text="Penang" sub="MALAYSIA · ISI BAHAN BAKAR" at={21.2} out={23.0} dy={-300} dot={K.cyan} fx={540} fy={760} />
    <Tracked name="pin_dmk" text="Bangkok" sub="BANDARA DON MUEANG" at={22.9} out={24.6} dy={-300} dot={K.yellow} fx={540} fy={760} />
    <BigNum at={24.8} out={27.5} num="80" sub="TAHANAN HARUS DIBEBASKAN" size={200} />
    <BigNum at={27.7} out={31.1} num="US$1,5 juta" sub="UANG TEBUSAN" size={140} />
    <Pill text="Batas waktu: malam berikutnya" x={540} y={820} at={29.9} out={32.4} dy={-160} noLine dot={K.red} />
    <Source text="SUMBER: KOMPAS, HISTORIA, WIKIPEDIA" at={24.8} out={31.1} />
    <Pill text="Thailand menolak" sub="PASUKAN ASING DI BANDARANYA" x={540} y={800} at={36.3} out={39.6} dy={-420} noLine dot={K.red} />
    {/* PENANGANAN */}
    <Pill text="Benny Moerdani" sub="PEMIMPIN OPERASI" x={540} y={700} at={41.2} out={43.6} dy={-300} noLine dot={K.yellow} />
    <Tracked name="sintong" text="Letkol Sintong Panjaitan" sub="KOMANDAN LAPANGAN · KOPASSANDHA" at={43.6} out={46.4} dy={-330} dot={K.yellow} size={34} fx={540} fy={800} />
    <Tracked name="sintong" text="Kaki cedera" sub="MEMIMPIN DENGAN DUA TONGKAT" at={46.6} out={50.4} dy={-330} dot={K.red} fx={540} fy={800} />
    <Step n={1} text="Hafalkan pesawat" at={50.8} out={64.3} />
    <Pill text="Hanggar Garuda" sub="KEMAYORAN, JAKARTA" x={540} y={820} at={54.2} out={56.6} dy={-200} noLine dot={K.cyan} />
    <Pill text="DC-9 sejenis Woyla" sub="PINTU · LANGKAH · KURSI" x={540} y={820} at={56.8} out={60.4} dy={-200} noLine dot={K.cyan} />
    <Step n={2} text="Senjata" at={64.6} out={84.8} />
    <Pill text="M16 dilarang" sub="TERLALU BERBAHAYA DI KABIN" x={540} y={820} at={67.0} out={70.4} dy={-200} noLine dot={K.red} />
    <Tracked name="benny_rng" text="MP5 · buatan Jerman" sub="UNTUK RUANG SEMPIT" at={72.0} out={75.2} dy={-300} dot={K.yellow} fx={540} fy={800} />
    <Pill text="Macet!" sub="PELURU TERLALU LAMA DISIMPAN" x={540} y={820} at={77.1} out={80.9} dy={-200} noLine dot={K.red} />
    <Pill text="Peluru baru · berfungsi" x={540} y={820} at={83.7} out={84.9} dy={-200} noLine dot={K.green} />
    <Step n={3} text="Izin" at={85.1} out={100.3} />
    <Tracked name="escapee" text="Satu penumpang kabur" sub="LEWAT PINTU DARURAT" at={91.0} out={94.0} dy={-300} dot={K.orange} fx={540} fy={820} />
    <BigNum at={96.6} out={100.3} num="30 Maret" sub="THAILAND MEMBERI LAMPU HIJAU" size={150} color={K.green} />
    {/* KLIMAKS */}
    <BigNum at={100.5} out={103.1} num="31 Maret" sub="DINI HARI" size={150} color="white" />
    <BigNum at={107.9} out={111.8} num="02.40" sub="PINTU-PINTU DIBUKA BERSAMAAN" size={190} />
    <Tracked name="untung" text="Kapten Untung Suroso" sub="TIM PERTAMA" at={113.4} out={116.2} dy={-320} dot={K.yellow} fx={540} fy={800} />
    <Pill text="Perosotan darurat" sub="DITAHAN TIM LAIN" x={540} y={820} at={117.3} out={120.2} dy={-200} noLine dot={K.cyan} />
    <BigNum at={120.5} out={124.9} num="2:49" sub="2 MENIT 49 DETIK" size={230} />
    <Source text="SUMBER: KESAKSIAN UNTUNG SUROSO (PIKIRAN RAKYAT, VIVA)" at={120.5} out={124.9} />
    <Pill text="Semua penumpang selamat" x={540} y={820} at={125.1} out={127.2} dy={-200} noLine dot={K.green} />
    {/* HARGANYA */}
    <Pill text="Capt. Herman Rante" sub="PILOT · GUGUR" x={540} y={760} at={129.3} out={135.4} dy={-420} noLine dot={K.red} />
    <Pill text="Achmad Kirang" sub="PRAJURIT KOPASSANDHA · GUGUR" x={540} y={760} at={131.1} out={135.4} dy={-280} noLine dot={K.red} />
    <Contrast at={135.7} mid={138.2} out={141.0} />
    <MapCredit at={19.4} out={32.0} />
    <MapCredit at={144.2} out={148.7} big />
  </AbsoluteFill>
);

export const _u = { mono };

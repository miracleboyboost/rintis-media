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

/** projected 3D anchor (global frame); null when off screen */
const useAnchor = (name: string): [number, number] | null => {
  const f = useCurrentFrame();
  const tab = PROJ[name];
  if (!tab) return null;
  const [x, y] = tab[Math.max(0, Math.min(tab.length - 1, f))];
  if (x < -40 || x > 1120 || y < 120 || y > 1880) return null;
  return [x, y];
};

const Tracked: React.FC<{ name: string } & Omit<React.ComponentProps<typeof Pill>, "x" | "y">> = ({ name, ...p }) => {
  const a = useAnchor(name);
  if (!a) return null;
  return <Pill x={a[0]} y={a[1]} {...p} />;
};

/** map credit (ODbL): required wherever the real Jakarta map is shown, kept small at the bottom */
const MapCredit: React.FC<{ at: number; out: number; big?: boolean }> = ({ at, out, big }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.4], [0, 1]) * ip(t, [out - 0.4, out], [1, 0]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: big ? 300 : 70, display: "flex", justifyContent: "center", opacity: p * 0.92 }}>
      <div style={{ fontFamily: mono, fontWeight: 600, fontSize: big ? 24 : 18, letterSpacing: 0.5, color: "white", textShadow: "0 2px 4px rgba(0,0,0,0.85)", textAlign: "center", lineHeight: 1.5 }}>
        Data peta © OpenStreetMap contributors, Overture Maps Foundation (ODbL)
        {big ? (
          <>
            <br />
            Angka titik banjir: Pemprov DKI Jakarta
          </>
        ) : null}
      </div>
    </div>
  );
};

/** red pulse dot counter for the closing line */
const Drop: React.FC<{ at: number; out: number }> = ({ at, out }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.3], [0, 1]) * ip(t, [out - 0.5, out], [1, 0]);
  if (p <= 0) return null;
  const k = ip(t, [at + 1.2, at + 2.2], [0, 1]);
  const stroke = { WebkitTextStroke: "12px #12171a", paintOrder: "stroke fill" as const };
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 330, display: "flex", flexDirection: "column", alignItems: "center", opacity: p }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: 26 }}>
        <span style={{ fontFamily: sans, fontWeight: 800, fontSize: 150, letterSpacing: -4, color: K.red, ...stroke, opacity: 1 - 0.45 * k }}>2.200</span>
        <span style={{ fontFamily: sans, fontWeight: 800, fontSize: 100, color: "white", ...stroke, opacity: k }}>→</span>
        <span style={{ fontFamily: sans, fontWeight: 800, fontSize: 190, letterSpacing: -4, color: K.yellow, ...stroke, opacity: k, transform: `scale(${0.8 + 0.2 * k})` }}>80</span>
      </div>
      <div style={{ marginTop: 14, background: "rgba(255,255,255,0.96)", color: K.ink, fontFamily: sans, fontWeight: 800, fontSize: 34, padding: "8px 24px 10px", borderRadius: 999 }}>
        TITIK BANJIR JAKARTA · 2012 → 2017
      </div>
    </div>
  );
};

/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <Tracked name="monas" text="Monas" sub="JAKARTA PUSAT" at={0.6} out={2.6} dx={0} dy={-330} dot={K.cyan} size={34} />
    <BigNum at={2.8} out={5.3} num="2.200" sub="TITIK BANJIR · 2012" size={190} color={K.red} />
    <BigNum at={8.3} out={9.75} num="80" sub="TITIK BANJIR · 2017" size={190} />
    <Source text="SUMBER: PEMPROV DKI JAKARTA" at={2.8} out={9.75} />
    <Tracked name="ahok" text="Basuki Tjahaja Purnama" sub="AHOK · WAKIL GUBERNUR 2012" at={10.8} out={15.2} dx={0} dy={-330} dot={K.yellow} />
    <Tracked name="ahok" text="Ahok" sub="GUBERNUR · AKHIR 2014" at={15.6} out={18.2} dx={0} dy={-300} dot={K.yellow} />
    <Tracked name="kp" text="Kali Ciliwung" sub="KAMPUNG PULO · JAKARTA TIMUR" at={21.9} out={25.9} dx={0} dy={-420} dot={K.cyan} />
    <Tracked name="turap" text="Turap beton" at={32.0} out={34.6} dx={-80} dy={-360} dot={K.cyan} />
    <Tracked name="kp" text="Kampung Pulo" sub="WARGA DIPINDAH KE RUSUNAWA" at={34.8} out={37.3} dx={0} dy={-520} dot={K.yellow} />
    <Pill text="Banyak yang menolak" x={300} y={760} at={37.4} out={38.9} dx={120} dy={-260} dot={K.red} />
    <Tracked name="waduk" text="Waduk Pluit" sub="DIKERUK, DIKEMBALIKAN JADI PENAMPUNG" at={40.8} out={45.4} dx={0} dy={-380} dot={K.cyan} />
    <Tracked name="pump" text="Rumah pompa Pluit" at={46.3} out={47.4} dx={0} dy={-300} dot={K.yellow} />
    <BigNum at={47.5} out={50.7} num="Feb 2015" sub="LISTRIK POMPA DIPADAMKAN" size={150} />
    <Pill text="Air naik sampai dekat Istana" x={540} y={980} at={52.9} out={54.25} dx={0} dy={-560} dot={K.red} />
    <Pill text="Listrik pompa jangan dimatikan" sub="PERMINTAAN AHOK" x={540} y={900} at={55.4} out={58.3} dx={0} dy={-520} noLine dot={K.yellow} />
    <Pill text="Pasukan oranye" sub="PPSU · BERSIHKAN GOT TIAP HARI" x={540} y={1060} at={63.0} out={66.0} dx={0} dy={-600} noLine dot={K.orange} />
    <Tracked name="culvert" text="Berton-ton kulit kabel" sub="GORONG-GORONG DEPAN BALAI KOTA" at={66.3} out={69.2} dx={0} dy={-480} dot={K.orange} />
    <BigNum at={70.8} out={75.6} num="480" sub="TITIK BANJIR · 2016" size={190} color={K.orange} />
    <BigNum at={75.8} out={79.0} num="80" sub="TITIK BANJIR · FEBRUARI 2017" size={190} />
    <Source text="SUMBER: PEMPROV DKI JAKARTA" at={70.8} out={79.0} />
    <Tracked name="cm" text="Cipinang Melayu" sub="SUNGAI BELUM DINORMALISASI" at={82.9} out={85.2} dx={0} dy={-420} dot={K.red} />
    <Drop at={87.4} out={94.4} />
    <MapCredit at={0.3} out={9.6} />
    <MapCredit at={90.9} out={95.0} big />
  </AbsoluteFill>
);

export const _u = { mono };

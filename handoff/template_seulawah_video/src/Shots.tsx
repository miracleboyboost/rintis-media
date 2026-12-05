import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, sans } from "./theme";
import { BigNum, DataTag, Label } from "./ui/Kit";
import { SHOT_FILES } from "./shotfiles";

const useT = () => useCurrentFrame() / useVideoConfig().fps;

/* ------------------------------------------------------------------
   Blender shot: rendered mp4 (Colab) when present, else the preview still
------------------------------------------------------------------- */
const Clip: React.FC<{ id: string }> = ({ id }) => {
  const f = useCurrentFrame();
  const kind = SHOT_FILES[id];
  if (kind === "mp4") {
    return (
      <AbsoluteFill>
        <Video src={staticFile(`shots/${id}.mp4`)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
    );
  }
  const s = 1 + f * 0.0006; // preview only: tiny push so a still does not look frozen
  return (
    <AbsoluteFill style={{ background: "#111" }}>
      {kind === "png" ? <Img src={staticFile(`stills/${id}.png`)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${s})` }} /> : null}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------
   Maps: Web-Mercator relief images (make_maps.py), points by lon/lat
------------------------------------------------------------------- */
type MapMeta = { file: string; z: number; ox: number; oy: number; w: number; h: number };
const MAPS: Record<string, MapMeta> = {
  aceh: { file: "maps/aceh.png", z: 8, ox: 49664, oy: 31488, w: 1280, h: 1024 },
  bengal: { file: "maps/bengal.png", z: 6, ox: 11520, oy: 6656, w: 2304, h: 2048 },
  java: { file: "maps/java.png", z: 7, ox: 25600, oy: 16640, w: 1536, h: 768 },
};
const proj = (m: MapMeta, lon: number, lat: number) => {
  const n = 256 * 2 ** m.z;
  const x = ((lon + 180) / 360) * n - m.ox;
  const r = (lat * Math.PI) / 180;
  const y = ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n - m.oy;
  return { x, y };
};
const P = {
  kutaraja: [95.32, 5.55],
  kalkuta: [88.36, 22.57],
  rangoon: [96.17, 16.84],
  yogya: [110.36, -7.8],
} as const;

const CY = 870; // middle of the band between header (290) and captions (1450)

/** camera over a map: centre (lon,lat) + scale, eased between keys [t, lon, lat, scale] */
const useMapCam = (m: MapMeta, keys: [number, number, number, number][]) => {
  const t = useT();
  const ts = keys.map((k) => k[0]);
  const lon = ip(t, ts, keys.map((k) => k[1]));
  const lat = ip(t, ts, keys.map((k) => k[2]));
  // never show the map's edge: scale >= cover scale, centre kept inside the image
  const s = Math.max(Math.exp(ip(t, ts, keys.map((k) => Math.log(k[3])))), 1080 / m.w, 1920 / m.h) * 1.001;
  const c0 = proj(m, lon, lat);
  const c = {
    x: Math.min(m.w - 540 / s, Math.max(540 / s, c0.x)),
    y: Math.min(m.h - (1920 - CY) / s, Math.max(CY / s, c0.y)),
  };
  const scr = (lo: number, la: number) => {
    const p = proj(m, lo, la);
    return { x: 540 + (p.x - c.x) * s, y: CY + (p.y - c.y) * s };
  };
  return { s, c, scr };
};

const MapBase: React.FC<{ m: MapMeta; cam: ReturnType<typeof useMapCam> }> = ({ m, cam }) => (
  <AbsoluteFill style={{ background: "#0d2740", overflow: "hidden" }}>
    <Img
      src={staticFile(m.file)}
      style={{ position: "absolute", left: 540 - cam.c.x * cam.s, top: CY - cam.c.y * cam.s, width: m.w * cam.s, height: m.h * cam.s, maxWidth: "none" }}
    />
  </AbsoluteFill>
);

const Pin: React.FC<{ x: number; y: number; at: number; text?: string; tone?: string; side?: "left" | "right" | "up" | "down"; pulse?: boolean }> = ({ x, y, at, text, tone = K.red, side = "right", pulse = false }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.25], [0, 1]);
  if (p <= 0) return null;
  const ring = pulse ? ((t - at) % 1.2) / 1.2 : 0;
  const off = { right: [28, -24], left: [-28, -24], up: [0, -78], down: [0, 34] }[side];
  return (
    <>
      {pulse ? <div style={{ position: "absolute", left: x - 14 - ring * 40, top: y - 14 - ring * 40, width: 28 + ring * 80, height: 28 + ring * 80, borderRadius: "50%", border: `4px solid ${tone}`, opacity: (1 - ring) * p }} /> : null}
      <div style={{ position: "absolute", left: x - 13, top: y - 13, width: 26, height: 26, borderRadius: "50%", background: tone, border: "4px solid white", boxShadow: "0 2px 8px rgba(0,0,0,0.5)", transform: `scale(${p})` }} />
      {text ? (
        <div
          style={{
            position: "absolute",
            left: x + off[0],
            top: y + off[1],
            transform: side === "left" ? "translateX(-100%)" : side === "up" || side === "down" ? "translateX(-50%)" : undefined,
            opacity: p,
            background: "rgba(22,30,27,0.86)",
            color: "white",
            fontFamily: sans,
            fontWeight: 800,
            fontSize: 34,
            padding: "4px 14px 6px",
            borderRadius: 10,
            whiteSpace: "nowrap",
          }}
        >
          {text}
        </div>
      ) : null}
    </>
  );
};

/** dashed flight path on a gentle arc + small plane icon riding it */
const Route: React.FC<{ a: { x: number; y: number }; b: { x: number; y: number }; t0: number; t1: number; bend?: number }> = ({ a, b, t0, t1, bend = 0.18 }) => {
  const t = useT();
  const k = ip(t, [t0, t1], [0, 1], (x) => x * x * (3 - 2 * x));
  if (t < t0) return null;
  const mx = (a.x + b.x) / 2 - (b.y - a.y) * bend;
  const my = (a.y + b.y) / 2 + (b.x - a.x) * bend;
  const pt = (u: number) => ({ x: (1 - u) ** 2 * a.x + 2 * (1 - u) * u * mx + u * u * b.x, y: (1 - u) ** 2 * a.y + 2 * (1 - u) * u * my + u * u * b.y });
  const N = 60;
  const pts = Array.from({ length: Math.max(2, Math.round(N * k) + 1) }, (_, i) => pt((i / N) * (k > 0 ? 1 : 0)));
  const d = pts.map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
  const head = pt(k);
  const ahead = pt(Math.min(1, k + 0.01));
  const ang = (Math.atan2(ahead.y - head.y, ahead.x - head.x) * 180) / Math.PI;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <path d={d} stroke="rgba(0,0,0,0.35)" strokeWidth={10} fill="none" strokeLinecap="round" />
      <path d={d} stroke={K.yellow} strokeWidth={6} fill="none" strokeDasharray="16 12" strokeLinecap="round" />
      {k < 1 ? (
        <g transform={`translate(${head.x},${head.y}) rotate(${ang})`}>
          {/* top-view DC-3 silhouette pointing +x */}
          <path d="M22,0 L14,-3 L2,-3 L-2,-26 L-7,-26 L-6,-3 L-18,-2 L-21,-10 L-24,-10 L-23,0 L-24,10 L-21,10 L-18,2 L-6,3 L-7,26 L-2,26 L2,3 L14,3 Z" fill="#d8d8d2" stroke="#1b211e" strokeWidth={2.5} />
        </g>
      ) : null}
    </svg>
  );
};

const MapM1: React.FC = () => {
  const m = MAPS.aceh;
  const cam = useMapCam(m, [
    [0, 96.0, 4.6, 1.9],
    [2.6, 95.4, 5.4, 3.0],
  ]);
  const k = cam.scr(...P.kutaraja);
  return (
    <AbsoluteFill>
      <MapBase m={m} cam={cam} />
      <Pin x={k.x} y={k.y} at={0.7} text="KUTARAJA" side="right" pulse />
      <DataTag text="SEKARANG: BANDA ACEH" at={1.2} top={392} />
    </AbsoluteFill>
  );
};

const MapM2: React.FC = () => {
  const m = MAPS.bengal;
  const cam = useMapCam(m, [
    [0, 95.0, 6.5, 1.6],
    [2.2, 91.83, 14.0, 1.0],
    [6.8, 91.83, 14.0, 0.98],
  ]);
  const a = cam.scr(...P.kutaraja);
  const b = cam.scr(...P.kalkuta);
  return (
    <AbsoluteFill>
      <MapBase m={m} cam={cam} />
      <Pin x={a.x} y={a.y} at={0.1} text="ACEH" side="right" />
      <Route a={a} b={b} t0={0.8} t1={3.6} bend={-0.15} />
      <Pin x={b.x} y={b.y} at={3.5} text="KALKUTA, INDIA" side="left" pulse />
      <DataTag text="TUJUAN: PERAWATAN PESAWAT" at={4.2} top={392} />
    </AbsoluteFill>
  );
};

const MapM3: React.FC = () => {
  const m = MAPS.java;
  const cam = useMapCam(m, [
    [0, 110.0, -7.3, 2.55],
    [4.0, 110.35, -7.7, 3.4],
  ]);
  const y = cam.scr(...P.yogya);
  const t = useT();
  const flash = t > 1.6 ? 0.18 + 0.12 * Math.sin((t - 1.6) * 6) : 0;
  return (
    <AbsoluteFill>
      <MapBase m={m} cam={cam} />
      <AbsoluteFill style={{ background: `rgba(160,20,20,${flash})` }} />
      <Pin x={y.x} y={y.y} at={0.5} text="YOGYAKARTA" side="up" pulse />
      <Label text="19 DES 1948 · DIDUDUKI BELANDA" at={1.6} x={540} y={y.y + 120} tone="red" size={32} />
      <DataTag text="IBU KOTA RI SAAT ITU" at={0.9} top={392} />
    </AbsoluteFill>
  );
};

const MapM4: React.FC = () => {
  const m = MAPS.bengal;
  const cam = useMapCam(m, [
    [0, 88.8, 21.8, 1.9],
    [2.0, 92.27, 19.0, 1.5],
    [8.0, 92.27, 19.0, 1.45],
  ]);
  const a = cam.scr(...P.kalkuta);
  const b = cam.scr(...P.rangoon);
  return (
    <AbsoluteFill>
      <MapBase m={m} cam={cam} />
      <Pin x={a.x} y={a.y} at={0.1} text="KALKUTA" side="left" />
      <Route a={a} b={b} t0={1.0} t1={4.0} bend={-0.2} />
      <Pin x={b.x} y={b.y} at={3.9} text="RANGOON, BURMA" side="down" pulse />
      <Label text="INDONESIAN AIRWAYS" at={4.6} x={540} y={1300} tone="green" size={40} />
      <DataTag text="MASKAPAI PERTAMA MILIK REPUBLIK" at={5.4} top={392} />
    </AbsoluteFill>
  );
};

const MAP_VIEWS: Record<string, React.FC> = { M1: MapM1, M2: MapM2, M3: MapM3, M4: MapM4 };

export const View: React.FC<{ id: string }> = ({ id }) => {
  const M = MAP_VIEWS[id];
  return M ? <M /> : <Clip id={id} />;
};

/* ------------------------------------------------------------------
   Overlays on the Blender shots (labels, numbers)
------------------------------------------------------------------- */
const Big: React.FC<{ at: number; text: string; sub?: string; top?: number; color?: string; size?: number }> = ({ at, text, sub, top = 430, color = K.yellow, size = 120 }) => (
  <BigNum at={at} num={text} sub={sub} top={top} color={color} size={size} />
);

export const OVERLAYS: Record<string, React.FC<{ t0: number }>> = {
  F1: () => <DataTag text="DOUGLAS DC-3 · ACEH" at={0.6} />,
  G1: () => <DataTag text="EMAS RAKYAT ACEH" at={0.3} />,
  G4: () => <Big at={0.4} text="±20" sub="KILOGRAM EMAS" size={170} />,
  A1: () => <DataTag text="DOUGLAS DC-3 DAKOTA" at={0.4} />,
  A2: () => (
    <>
      <Big at={0.5} text="SEULAWAH" size={118} />
      <Label text="= GUNUNG EMAS" at={1.2} x={540} y={600} tone="dark" size={40} />
    </>
  ),
  A4: () => <Label text="DISEWAKAN" at={1.6} x={540} y={520} tone="orange" size={44} />,
  A5: () => <DataTag text="DARI KALKUTA" at={0.4} />,
  F3: () => <Big at={0.6} text="26 JANUARI" sub="HARI LAHIR GARUDA INDONESIA" size={110} />,
  P1: () => <DataTag text="REPLIKA RI-001 · BANDA ACEH" at={0.4} />,
};


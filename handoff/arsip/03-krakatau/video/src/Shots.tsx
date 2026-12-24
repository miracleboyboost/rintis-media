import React, { useCallback, useEffect, useState } from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useDelayRender, useVideoConfig } from "remotion";
import { K, RENDER_Q, ip, mono, sans } from "./theme";
import { BigNum, DataTag, Label } from "./ui/Kit";
import { usePreload } from "./k3d/core";
import { mapPoints, rodPoints, wavePoints } from "./k3d/scenes/maps";
import { collapseCoast } from "./k3d/scenes/landscape";

const pad = (n: number) => String(n).padStart(4, "0");
const useT = () => useCurrentFrame() / useVideoConfig().fps;

/** Blender PNG sequence: local frame 0 -> file 0001 */
export const Plate: React.FC<{ shot: string; n: number }> = ({ shot, n }) => {
  const f = useCurrentFrame();
  const idx = Math.max(1, Math.min(n, f + 1));
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Img src={staticFile(`renders/${RENDER_Q}/${shot}/${pad(idx)}.png`)} style={{ width: 1080, height: 1920 }} />
    </AbsoluteFill>
  );
};

type Pt = [number, number, number];
type Pts = Record<string, Record<string, Pt | Pt[] | number[][]>>;

/** screen positions exported by Blender (renders/points/<shot>.json), keyed by Blender frame */
export const usePoints = (shot: string) => {
  const [data, setData] = useState<Pts | null>(null);
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [h] = useState(() => delayRender("points " + shot));
  const load = useCallback(async () => {
    try {
      const r = await fetch(staticFile(`renders/points/${shot}.json`));
      setData(await r.json());
      continueRender(h);
    } catch (e) {
      cancelRender(e);
    }
  }, [shot, continueRender, cancelRender, h]);
  useEffect(() => {
    load();
  }, [load]);
  const f = useCurrentFrame();
  if (!data) return null;
  const keys = Object.keys(data).map(Number);
  const k = Math.max(Math.min(...keys), Math.min(Math.max(...keys), f + 1));
  return data[String(k)];
};

const at = (p: Pt | undefined) => (p ? { x: p[0], y: p[1] } : null);

/** crisp polyline (visible parts only), drawn up to fraction `upto` */
const GeoLine: React.FC<{ pts: Pt[]; upto?: number; color?: string; width?: number; dash?: string }> = ({ pts, upto = 1, color = K.yellow, width = 6, dash }) => {
  const m = Math.max(2, Math.floor(pts.length * upto));
  const segs: string[] = [];
  let cur = "";
  for (let i = 0; i < m; i++) {
    const p = pts[i];
    if (p[2]) cur += (cur ? " L " : "M ") + p[0] + " " + p[1];
    else if (cur) {
      segs.push(cur);
      cur = "";
    }
  }
  if (cur) segs.push(cur);
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {segs.map((d, i) => (
        <g key={i}>
          <path d={d} stroke="rgba(20,25,22,0.75)" strokeWidth={width + 5} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={dash} />
          <path d={d} stroke={color} strokeWidth={width} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={dash} />
        </g>
      ))}
    </svg>
  );
};

/* ------------------------------------------------------------ per-scene overlays (times are absolute seconds minus scene start) */
export const OVERLAYS: Record<string, React.FC<{ t0: number }>> = {
  Map: () => {
    const ok = usePreload(["k3d/sunda_meta.json"]);
    const t = useT();
    if (!ok) return null;
    const P = mapPoints(t);
    const k = P.krakatau, su = P.sumatra, jw = P.jawa;
    const on = (q: number[]) => q[2] && q[0] > 140 && q[0] < 940 && q[1] > 560 && q[1] < 1650;
    return (
      <>
        <DataTag text="27 AGUSTUS 1883" at={0.15} />
        {k[2] ? <Label text="KRAKATAU" at={1.2} x={k[0]} y={k[1] - 170} to={at(k)} tone="red" /> : null}
        {on(su) ? <Label text="SUMATRA" at={0.5} x={su[0]} y={su[1]} /> : null}
        {on(jw) ? <Label text="JAWA" at={0.5} x={jw[0]} y={jw[1]} /> : null}
      </>
    );
  },
  Ship: () => <Label text="±64 KM DARI KRAKATAU" at={0.6} x={540} y={560} tone="dark" />,
  Gauge: ({ t0 }) => (
    <>
      <DataTag text="BATAVIA · ±160 KM" at={0.2} />
      <BigNum at={25.33 - t0} num="170+" unit="dB" sub="DI BATAVIA, 160 KM JAUHNYA" top={470} />
      <Bars at={25.9 - t0} />
    </>
  ),
  Rodrigues: ({ t0 }) => {
    const t = useT();
    const P = rodPoints(t);
    const k = P.krakatau, r = P.rodrigues;
    return (
      <>
        <GeoLine pts={P.reach} upto={ip(t, [32.55 - t0, 34.0 - t0], [0, 1])} color="rgba(255,212,59,0.9)" width={4} dash="14 12" />
        <GeoLine pts={P.arc} upto={ip(t, [28.9 - t0, 31.0 - t0], [0, 1])} />
        {k[2] ? <Label text="KRAKATAU" at={0.2} x={k[0] + 60} y={k[1] - 140} to={at(k)} tone="red" /> : null}
        {r[2] ? <Label text="PULAU RODRIGUES" at={29.15 - t0} x={r[0]} y={r[1] + 150} to={at(r)} /> : null}
        <BigNum at={32.55 - t0} num="±4.800" unit="km" sub="DIKIRA BUNYI MERIAM" top={470} size={150} />
      </>
    );
  },
  Wave: () => {
    const t = useT();
    return <GeoLine pts={wavePoints(t).ring} color="#ffd43b" width={6} />;
  },
  Baro: () => <DataTag text="CATATAN BAROMETER · AGUSTUS 1883" at={0.1} />,
  Tsunami: ({ t0 }) => <BigNum at={50.91 - t0} num="±36.000" sub="ORANG MENINGGAL" top={470} size={160} />,
  Collapse: ({ t0 }) => {
    const ok = usePreload(["k3d/krk_meta.json"]);
    const t = useT();
    if (!ok) return null;
    const o = ip(t, [55.2 - t0, 55.6 - t0], [0, 1]);
    return (
      <>
        <div style={{ opacity: o }}>
          {collapseCoast(t).map((line, i) => (
            <GeoLine key={i} pts={line} color="#ffffff" width={4} dash="12 10" />
          ))}
        </div>
        <Label text="GARIS PANTAI SEBELUM 1883" at={55.6 - t0} x={540} y={1330} tone="dark" size={28} />
        <BigNum at={54.44 - t0} num="70%+" sub="PULAUNYA HILANG" top={470} size={170} />
      </>
    );
  },
  RedSky: ({ t0 }) => <DataTag text="NOVEMBER 1883 · AMERIKA SERIKAT" at={65.22 - t0} />,
  Anak: () => <DataTag text="1927 · MUNCUL DARI LAUT" at={0.3} />,
  Post: ({ t0 }) => <Label text="DIPANTAU 24 JAM" at={79.0 - t0} x={540} y={1330} tone="green" size={36} />,
};

const Bars: React.FC<{ at: number }> = ({ at }) => {
  const t = useT();
  const rows: [string, number, string][] = [
    ["KONSER ROCK", 110, "#8fa39a"],
    ["MESIN JET", 140, "#e0a33a"],
    ["KRAKATAU", 172, K.red],
  ];
  return (
    <div style={{ position: "absolute", left: 90, right: 90, top: 860, display: "flex", flexDirection: "column", gap: 16 }}>
      {rows.map(([name, db, col], i) => {
        const p = ip(t, [at + i * 0.25, at + i * 0.25 + 0.5], [0, 1]);
        if (p <= 0) return null;
        return (
          <div key={name} style={{ display: "flex", alignItems: "center", gap: 14, opacity: Math.min(1, p * 2) }}>
            <div style={{ width: 230, fontFamily: sans, fontWeight: 800, fontSize: 28, color: "white", textShadow: "0 2px 4px rgba(0,0,0,0.6)" }}>{name}</div>
            <div style={{ flex: 1, background: "rgba(20,26,23,0.55)", borderRadius: 10, height: 44, overflow: "hidden", border: "2px solid rgba(255,255,255,0.7)" }}>
              <div style={{ width: `${(db / 180) * 100 * p}%`, height: "100%", background: col }} />
            </div>
            <div style={{ width: 120, fontFamily: mono, fontWeight: 800, fontSize: 28, color: "white", textShadow: "0 2px 4px rgba(0,0,0,0.6)" }}>±{db} dB</div>
          </div>
        );
      })}
    </div>
  );
};

import React from "react";
import * as THREE from "three";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { K, ip, mono, sans } from "./theme";
import { BigNum, DataTag, Label } from "./ui/Kit";
import { V3, project } from "./k3d/core";
import { ll2v } from "./k3d/earth";
import { ENGINE_FRONT, ENGINE_Y, ENGINE_Z } from "./k3d/plane";
import { L, OUT_L, OUT_R, outCam, ratCam } from "./k3d/scenes/air";
import { DRIP, W, dripCam } from "./k3d/scenes/apron";
import { PLACES, glideTrack, llw, mapCam } from "./k3d/scenes/map";
import { CITIES, R, routeCam } from "./k3d/scenes/route";
import { landCam, noseAt, slipCam, slipPose, stripCam } from "./k3d/scenes/gimli";

const useT = () => useCurrentFrame() / useVideoConfig().fps;
type P3 = [number, number, number];
const xy = (p: P3) => ({ x: p[0], y: p[1] });

/** crisp polyline (visible parts only), drawn up to fraction `upto` */
const GeoLine: React.FC<{ pts: P3[]; upto?: number; color?: string; width?: number; dash?: string; opacity?: number }> = ({ pts, upto = 1, color = K.yellow, width = 6, dash, opacity = 1 }) => {
  const m = Math.max(2, Math.floor(pts.length * upto));
  let d = "";
  for (let i = 0; i < m; i++) d += (i ? " L " : "M ") + pts[i][0].toFixed(1) + " " + pts[i][1].toFixed(1);
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity }}>
      <path d={d} stroke="rgba(14,18,16,0.8)" strokeWidth={width + 5} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={dash} />
      <path d={d} stroke={color} strokeWidth={width} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={dash} />
    </svg>
  );
};

/** great-circle arc between two lon/lat points on the globe (km) */
const arc = (a: [number, number], b: [number, number], n = 60): V3[] => {
  const va = new THREE.Vector3(...ll2v(a[0], a[1], 1)), vb = new THREE.Vector3(...ll2v(b[0], b[1], 1));
  const ang = va.angleTo(vb);
  return Array.from({ length: n + 1 }, (_, i) => {
    const k = i / n;
    const v = va.clone().multiplyScalar(Math.sin((1 - k) * ang)).add(vb.clone().multiplyScalar(Math.sin(k * ang))).divideScalar(Math.sin(ang));
    const h = R + 25 + 260 * Math.sin(k * Math.PI) * (ang / 0.5);
    return v.normalize().multiplyScalar(h).toArray() as V3;
  });
};

/** answer option row */
const Option: React.FC<{ letter: string; text: string; at: number; y: number; state?: "none" | "right" | "wrong" }> = ({ letter, text, at, y, state = "none" }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.25], [0, 1]);
  if (p <= 0) return null;
  const bg = state === "right" ? K.green : state === "wrong" ? "rgba(40,44,42,0.7)" : "rgba(22,30,27,0.9)";
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: y, display: "flex", justifyContent: "center", opacity: p, transform: `translateY(${(1 - p) * 20}px)` }}>
      <div style={{ display: "flex", alignItems: "center", gap: 18, background: bg, borderRadius: 16, padding: "12px 28px 12px 14px", border: "2px solid rgba(255,255,255,0.25)", minWidth: 560 }}>
        <div style={{ width: 58, height: 58, borderRadius: 12, background: state === "right" ? "white" : K.yellow, color: state === "right" ? K.green : K.ink, fontFamily: sans, fontWeight: 800, fontSize: 38, display: "flex", alignItems: "center", justifyContent: "center" }}>{letter}</div>
        <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 42, color: "white", textDecoration: state === "wrong" ? "line-through" : undefined, opacity: state === "wrong" ? 0.7 : 1 }}>{text}</div>
        {state === "right" ? <div style={{ marginLeft: "auto", fontSize: 40, color: "white", fontWeight: 900 }}>✓</div> : null}
      </div>
    </div>
  );
};

/** the dripstick arithmetic */
const CalcCard: React.FC<{ t0: number }> = ({ t0 }) => {
  const t = useT() + t0;
  const p1 = ip(t, [25.3, 25.65], [0, 1]);
  const p2 = ip(t, [26.6, 26.95], [0, 1]);
  const p3 = ip(t, [27.4, 27.75], [0, 1]);
  const p4 = ip(t, [28.9, 29.25], [0, 1]);
  if (p1 <= 0) return null;
  const row = (p: number, children: React.ReactNode) => <div style={{ opacity: p, transform: `translateY(${(1 - p) * 14}px)`, marginTop: 14 }}>{children}</div>;
  const n = { fontFamily: mono, fontWeight: 800, fontSize: 44, color: "white" } as const;
  return (
    <div style={{ position: "absolute", left: 54, right: 54, top: 1000, background: "rgba(16,20,18,0.92)", border: "2px solid rgba(255,212,59,0.55)", borderRadius: 22, padding: "18px 30px 26px", opacity: p1 }}>
      <div style={{ fontFamily: mono, fontWeight: 700, fontSize: 24, letterSpacing: 2, color: "rgba(242,240,233,0.7)" }}>ISI TANGKI DARI DRIPSTICK</div>
      {row(
        p1,
        <div style={n}>
          7.682 L × <span style={{ color: K.yellow }}>1,77</span> = 13.597
        </div>,
      )}
      {row(
        p2,
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <span style={{ background: K.red, color: "white", fontFamily: sans, fontWeight: 800, fontSize: 30, padding: "4px 14px", borderRadius: 8 }}>1,77 = PON per liter</span>
          <span style={{ fontFamily: sans, fontWeight: 800, fontSize: 30, color: "#ff9d93" }}>✕ dikira kilogram</span>
        </div>,
      )}
      {row(
        p3,
        <div style={{ height: 2, background: "rgba(255,255,255,0.18)", marginTop: 4 }} />,
      )}
      {row(
        p4,
        <div style={{ ...n, fontSize: 40 }}>
          Seharusnya × <span style={{ color: K.greenLite }}>0,803</span> kg/L <span style={{ color: K.greenLite }}>✓</span>
        </div>,
      )}
    </div>
  );
};

/** pilot card (map shot) */
const Pilot: React.FC<{ at: number; name: string; note: string; top: number }> = ({ at, name, note, top }) => {
  const t = useT();
  const p = ip(t, [at, at + 0.3], [0, 1]);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 54, right: 54, top, opacity: p, transform: `translateX(${(1 - p) * -30}px)` }}>
      <div style={{ display: "inline-flex", flexDirection: "column", background: "rgba(16,20,18,0.9)", borderLeft: `8px solid ${K.yellow}`, borderRadius: 14, padding: "12px 24px 14px" }}>
        <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 40, color: "white" }}>{name}</div>
        <div style={{ fontFamily: mono, fontWeight: 700, fontSize: 24, letterSpacing: 1.5, color: K.yellow, marginTop: 4 }}>{note}</div>
      </div>
    </div>
  );
};

export const OVERLAYS: Record<string, React.FC<{ t0: number }>> = {
  Hook: () => <BigNum at={2.65} out={7.6} num="12" unit="km" sub="41.000 KAKI DI ATAS KANADA" top={470} size={200} />,
  Route: () => {
    const t = useT();
    const cam = routeCam(t);
    const pr = (p: V3) => project(p, cam) as P3;
    const leg1 = arc(CITIES.montreal, CITIES.ottawa, 12).map(pr);
    const leg2 = arc(CITIES.ottawa, CITIES.edmonton, 80).map(pr);
    const m = pr(ll2v(...CITIES.montreal, R)), o = pr(ll2v(...CITIES.ottawa, R)), e = pr(ll2v(...CITIES.edmonton, R));
    return (
      <>
        <GeoLine pts={leg1} upto={ip(t, [0.2, 0.6], [0, 1])} width={6} />
        <GeoLine pts={leg2} upto={ip(t, [0.6, 2.2], [0, 1])} width={6} />
        <Label text="MONTREAL" at={0.15} x={m[0] + 40} y={m[1] + 120} to={xy(m)} tone="dark" size={28} />
        <Label text="OTTAWA" at={0.5} x={o[0] - 60} y={o[1] - 110} to={xy(o)} tone="dark" size={28} />
        <Label text="EDMONTON" at={1.9} x={e[0]} y={e[1] - 120} to={xy(e)} tone="red" size={30} />
      </>
    );
  },
  Apron: ({ t0 }) => (
    <>
      <DataTag text="C-GAUN · DIKIRIM MARET 1983" at={0.3} />
      <BigNum at={14.55 - t0} num="69" unit="orang" sub="61 PENUMPANG · 8 KRU" top={470} size={170} />
    </>
  ),
  Gauge: ({ t0 }) => <Label text="RUSAK · TIDAK ADA ANGKA" at={18.4 - t0} x={540} y={1330} tone="red" size={34} />,
  Drip: ({ t0 }) => {
    const t = useT();
    const tip = project(W([DRIP[0], DRIP[1] - 1.25, DRIP[2]]), dripCam(t));
    return (
      <>
        <Label text="DRIPSTICK" at={1.4} x={tip[0] + 120} y={tip[1] + 260} to={xy(tip)} tone="dark" />
        <BigNum at={20.95 - t0} num="7.682" unit="liter" sub="SISA DI TANGKI" top={470} size={150} />
        <Label text="LALU DIHITUNG PAKAI KALKULATOR" at={22.9 - t0} x={540} y={1360} tone="dark" size={30} />
      </>
    );
  },
  Calc: ({ t0 }) => (
    <>
      <DataTag text="1983: KANADA BARU PINDAH KE SISTEM METRIK" at={0.3} />
      <CalcCard t0={t0} />
    </>
  ),
  Quiz: ({ t0 }) => (
    <>
      <Option letter="A" text="90 persen" at={33.95 - t0} y={1650} />
      <Option letter="B" text="70 persen" at={35.4 - t0} y={1738} />
      <Option letter="C" text="Kurang dari setengah" at={36.6 - t0} y={1826} />
    </>
  ),
  Out: () => {
    const t = useT();
    const cam = outCam(t);
    const l = project(L([ENGINE_FRONT, ENGINE_Y, -ENGINE_Z]), cam);
    const r = project(L([ENGINE_FRONT, ENGINE_Y, ENGINE_Z]), cam);
    return (
      <>
        <Label text="MESIN KIRI MATI" at={OUT_L + 0.15} x={l[0]} y={l[1] + 300} to={xy(l)} tone="red" />
        <Label text="MESIN KANAN MATI" at={OUT_R + 0.15} x={r[0]} y={r[1] - 260} to={xy(r)} tone="red" />
      </>
    );
  },
  Dark: () => <DataTag text="LISTRIK DARI MESIN IKUT HILANG" at={0.5} />,
  Rat: ({ t0 }) => {
    const t = useT();
    const p = project(L([-5.0, -3.0, 1.55]), ratCam(t));
    return (
      <>
        <Label text="KIPAS DARURAT (RAT)" at={47.9 - t0} x={p[0]} y={p[1] + 280} to={xy(p)} tone="dark" />
        <DataTag text="TANPA MESIN · MELUNCUR ±17 MENIT" at={0.4} />
      </>
    );
  },
  Map: ({ t0 }) => {
    const t = useT();
    const cam = mapCam(t);
    const track = glideTrack(80).map((p) => project(p, cam) as P3);
    const rl = project(llw(...PLACES.redLake), cam), wp = project(llw(...PLACES.winnipeg), cam), gm = project(llw(...PLACES.gimli), cam);
    return (
      <>
        <GeoLine pts={track} upto={ip(t, [0.2, 6.5], [0, 1], (x) => x)} color={K.yellow} width={6} dash="18 12" />
        <Label text="MESIN MATI" at={0.3} x={rl[0]} y={rl[1] + 130} to={xy(rl)} tone="red" size={28} />
        <Label text="WINNIPEG · TERLALU JAUH" at={2.2} out={7.6} x={wp[0]} y={wp[1] + 150} to={xy(wp)} tone="dark" size={28} cross />
        <Label text="GIMLI" at={57.3 - t0} x={gm[0] + 60} y={gm[1] - 150} to={xy(gm)} tone="green" size={34} />
        <Pilot at={50.5 - t0} name="Kapten Bob Pearson" note="HOBI: PILOT GLIDER" top={1150} />
        <Pilot at={53.2 - t0} name="Kopilot Maurice Quintal" note="DULU BERTUGAS DI RCAF GIMLI" top={1290} />
      </>
    );
  },
  Strip: ({ t0 }) => {
    const t = useT();
    const cam = stripCam(t);
    const rail = project([0, 0.6, -420], cam);
    const crowd = project([46, 1, -330], cam);
    return (
      <>
        <DataTag text="23 JULI 1983 · SORE · BALAP MOBIL" at={0.3} />
        <Label text="PEMBATAS LINTASAN BALAP" at={60.9 - t0} x={rail[0] + 80} y={rail[1] + 260} to={xy(rail)} tone="dark" size={28} />
        <Label text="PENONTON & KELUARGA" at={63.3 - t0} x={crowd[0] - 40} y={crowd[1] + 230} to={xy(crowd)} tone="red" size={28} />
      </>
    );
  },
  Slip: ({ t0 }) => {
    const t = useT();
    const c = project(slipPose(t).pos, slipCam(t));
    return (
      <>
        <DataTag text="KECEPATAN & KETINGGIAN BERLEBIH" at={1.4} out={4.2} />
        <Label text="FORWARD SLIP" at={67.4 - t0} x={540} y={Math.min(1380, c[1] + 330)} to={xy(c)} tone="dark" />
      </>
    );
  },
  Land: ({ t0 }) => {
    const t = useT();
    const cam = landCam(t);
    const n = project(noseAt(Math.max(t, 1.1)), cam);
    return (
      <>
        <Label text="RODA DEPAN PATAH" at={72.3 - t0} out={75.4 - t0} x={n[0] + 80} y={n[1] + 330} to={xy(n)} tone="red" />
        <Label text="BERHENTI SEBELUM KERUMUNAN" at={76.9 - t0} x={540} y={1360} tone="green" size={30} />
      </>
    );
  },
  Answer: ({ t0 }) => (
    <>
      <BigNum at={81.1 - t0} num="45%" sub="DARI YANG DIBUTUHKAN" top={470} size={190} color={K.yellow} />
      <Option letter="A" text="90 persen" at={0.1} y={1650} state="wrong" />
      <Option letter="B" text="70 persen" at={0.1} y={1738} state="wrong" />
      <AnswerC t0={t0} />
    </>
  ),
  Safe: ({ t0 }) => <BigNum at={83.55 - t0} num="69" unit="selamat" sub="HANYA LUKA RINGAN" top={470} size={170} />,
  Again: ({ t0 }) => <BigNum at={88.9 - t0} num="2008" sub="TERBANG LAGI 25 TAHUN" top={470} size={170} />,
  Final: () => <DataTag text="AIR CANADA 143 · 23 JULI 1983" at={0.3} />,
};

/** C turns green on "Jawabannya C" */
const AnswerC: React.FC<{ t0: number }> = ({ t0 }) => {
  const t = useT();
  return <Option letter="C" text="Kurang dari setengah" at={0.1} y={1826} state={t < 80.0 - t0 ? "none" : "right"} />;
};

export const _unused = { sans };

import React from "react";
import * as THREE from "three";
import { Cam, CameraRig, Stage, V3, lensFov, project, rnd, smooth, sunDir, usePreload, useT } from "../core";
import { SkySea } from "../sea";
import { KRK_FILES, Terrain, krk, krkRect } from "../terrain";
import { Puff, SMOKE_FILES, Smoke, column } from "../smoke";

/* Blender (x, y-north, z-up) BU -> three (x, y-up, z-south) */
export const b2t = (x: number, y: number, z: number): V3 => [x, z, -y];

/* ======================================================================= S1 hook: the island explodes */
const HOOK_BOOM = 13 / 24;
export const hookCam = (t: number): Cam => {
  const d = krk().places.danan;
  const k = t / 5.05;
  return {
    pos: [d[0] + 760 - 60 * k, 45 - 4 * k, d[1] - 90 + 10 * k],
    look: [d[0], 150 + 30 * k, d[1]],
    fov: lensFov(32),
  };
};

const hookPuffs = (t: number): Puff[] => {
  const d = krk().places.danan;
  const vent: V3 = [d[0], 25, d[1]];
  const out: Puff[] = [
    ...column({ t, vent, height: 330, radius: 75, t0: HOOK_BOOM, rise: 4.0, n: 90, seed: 3, spread: 0.9, umbrella: 0.5, drift: [3, 2, 0], dark: 0.25 }),
    ...column({ t, vent: [d[0], 15, d[1]], height: 120, radius: 42, t0: HOOK_BOOM + 0.08, rise: 2.1, n: 26, seed: 11, spread: 0.6, dark: 1, glow: 1.2 }),
  ];
  // base surge rolling out over the sea: low, wide, darker
  for (let i = 0; i < 24; i++) {
    const s = 500 + i * 13;
    const tb = HOOK_BOOM + 0.2 + rnd(s) * 0.3;
    if (t < tb) continue;
    const age = t - tb;
    const a = (i / 24) * Math.PI * 2 + (rnd(s + 1) - 0.5) * 0.2;
    const dist = 45 + 110 * (1 - Math.exp(-age / 1.8)) * (0.7 + 0.6 * rnd(s + 9));
    out.push({
      p: [d[0] + Math.cos(a) * dist, 10 + age * 4, d[1] + Math.sin(a) * dist],
      r: (22 + rnd(s + 2) * 14) * (0.4 + 0.6 * Math.min(1, age / 0.8)) * (1 + age * 0.12),
      rot: rnd(s + 3) * 6.28,
      cell: Math.floor(rnd(s + 4) * 8),
      a: Math.min(1, age * 4) * 0.85,
      dark: 0.1 + 0.2 * rnd(s + 5),
    });
  }
  return out;
};

export const Hook: React.FC = () => {
  const ok = usePreload([...KRK_FILES(["before"]), ...SMOKE_FILES]);
  const t = useT();
  if (!ok) return null;
  const cam = hookCam(t);
  const sun = sunDir(45, 70);
  return (
    <Stage exposure={0.62}>
      <CameraRig cam={cam} near={1} far={80000} />
      <SkySea t={t} sun={sun} shallow={{ file: "k3d/krk_s_before.png", rect: krkRect() }} turbidity={2.2} rayleigh={1.2} />
      <Terrain a="before" />
      <Smoke puffs={hookPuffs(t)} camPos={cam.pos} look={{ sun, ambient: "#8a8c8e", albedo: "#9e9d9a", albedoDark: "#4a4846", lightK: 7.5 }} />
    </Stage>
  );
};

/* ======================================================================= S3 plume: 'meledak' */
const PLUME_BOOM = 10.81 - 8.7 - 0.12;
export const plumeCam = (t: number): Cam => {
  const d = krk().places.danan;
  const k = t / 3.2;
  return {
    pos: [d[0] + 430 - 35 * k, 16, d[1] + 70 - 8 * k],
    look: [d[0], t < PLUME_BOOM ? 90 + 6 * t : 102 + 70 * Math.min(1, (t - PLUME_BOOM) / 1.2), d[1]],
    fov: lensFov(35),
  };
};
const BOLTS = Array.from({ length: 4 }, (_, k) => {
  const pts: V3[] = [];
  let x = (rnd(k + 1) - 0.5) * 60, y = 80 + rnd(k + 2) * 80, z = (rnd(k + 3) - 0.5) * 60;
  for (let s = 0; s < 14; s++) {
    pts.push([x, y, z]);
    x += (rnd(k * 31 + s) - 0.5) * 18;
    z += (rnd(k * 37 + s) - 0.5) * 18;
    y -= 4 + rnd(k * 41 + s) * 5;
  }
  return { pts, at: PLUME_BOOM + 0.75 + k * 0.45 + rnd(k + 9) * 0.1 };
});
const Bolt: React.FC<{ pts: V3[]; base: V3 }> = ({ pts, base }) => {
  const geo = React.useMemo(() => {
    const c = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(p[0] + base[0], p[1] + base[1], p[2] + base[2])), false, "catmullrom", 0.1);
    return new THREE.TubeGeometry(c, 60, 0.45, 5, false);
  }, [pts, base]);
  return (
    <mesh geometry={geo} renderOrder={20}>
      <meshBasicMaterial color={new THREE.Color(1.6, 1.7, 2.2)} toneMapped={false} transparent opacity={0.95} depthWrite={false} />
    </mesh>
  );
};
const plumePuffs = (t: number): Puff[] => {
  const d = krk().places.danan;
  const vent: V3 = [d[0], 52, d[1]];
  // steady pre-blast plume (erupting since May): grey-brown, leaning downwind
  const pre: Puff[] = Array.from({ length: 16 }, (_, i) => {
    const u = i / 15;
    const s = 900 + i * 5;
    return {
      p: [vent[0] + 20 + u * 110 + (rnd(s) - 0.5) * 20, vent[1] + 15 + u * 230 + t * 6, vent[2] + 10 + u * 45],
      r: 20 + u * 48 + rnd(s + 1) * 8,
      rot: rnd(s + 2) * 6.28 + t * 0.03,
      cell: Math.floor(rnd(s + 3) * 8),
      a: 0.9,
      dark: 0.25,
    };
  });
  return [
    ...pre,
    ...column({ t, vent, height: 300, radius: 50, t0: PLUME_BOOM, rise: 2.3, n: 64, seed: 21, spread: 0.8, dark: 0.3 }),
    ...column({ t, vent: [vent[0], vent[1] - 5, vent[2]], height: 150, radius: 36, t0: PLUME_BOOM + 0.05, rise: 1.3, n: 22, seed: 22, spread: 0.6, dark: 1, glow: 1.4 }),
  ];
};
export const Plume: React.FC = () => {
  const ok = usePreload([...KRK_FILES(["before"]), ...SMOKE_FILES]);
  const t = useT();
  if (!ok) return null;
  const cam = plumeCam(t);
  const sun = sunDir(45, 70);
  const d = krk().places.danan;
  return (
    <Stage exposure={0.62}>
      <CameraRig cam={cam} near={1} far={80000} />
      <SkySea t={t + 9} sun={sun} shallow={{ file: "k3d/krk_s_before.png", rect: krkRect() }} turbidity={2.2} rayleigh={1.2} />
      <Terrain a="before" />
      <Smoke puffs={plumePuffs(t)} camPos={cam.pos} look={{ sun, ambient: "#8a8c8e", albedo: "#9e9d9a", albedoDark: "#484643", lightK: 7.5 }} />
      {BOLTS.filter((b) => t >= b.at && t < b.at + 2 / 24).map((b, i) => (
        <Bolt key={i} pts={b.pts} base={[d[0], 52, d[1]]} />
      ))}
    </Stage>
  );
};

/* ======================================================================= S9 collapse: 70% of the island gone */
export const COLLAPSE = { c0: 54.4 - 53.64, c1: 55.9 - 53.64 };
export const collapseCam = (t: number): Cam => {
  const c = krk().places.center;
  const k = t / 3.6;
  return { pos: [c[0] + 380 - 50 * k, 1150 - 100 * k, c[1] + 1250 - 130 * k], look: [c[0] - 10, 0, c[1] - 40], fov: lensFov(30) };
};
const churnTex = (() => {
  let tx: THREE.DataTexture | null = null;
  return () => {
    if (tx) return tx;
    const N = 256;
    const d = new Uint8Array(N * N * 4);
    for (let y = 0; y < N; y++)
      for (let x = 0; x < N; x++) {
        const dx = x / N - 0.5, dy = y / N - 0.5;
        const r = Math.hypot(dx, dy) * 2;
        let n = 0;
        for (let o = 0; o < 4; o++) {
          const f = 4 << o;
          n += (Math.sin(dx * f * 9.1 + Math.cos(dy * f * 7.3) * 2) * Math.cos(dy * f * 8.7 + Math.sin(dx * f * 6.1) * 2)) / (1 << o);
        }
        const a = Math.max(0, Math.min(1, (1 - r) * 1.6 + n * 0.25)) * 0.85;
        const i = (y * N + x) * 4;
        d[i] = 92 + n * 18; d[i + 1] = 104 + n * 16; d[i + 2] = 82 + n * 10; d[i + 3] = a * 255;
      }
    tx = new THREE.DataTexture(d, N, N);
    tx.colorSpace = THREE.SRGBColorSpace;
    tx.needsUpdate = true;
    return tx;
  };
})();
export const Collapse: React.FC = () => {
  const ok = usePreload([...KRK_FILES(["before", "collapse"]), ...SMOKE_FILES]);
  const t = useT();
  if (!ok) return null;
  const cam = collapseCam(t);
  const sun = sunDir(35, 70);
  const k = smooth((t - COLLAPSE.c0) / (COLLAPSE.c1 - COLLAPSE.c0));
  const c = krk().places.center;
  const churn = smooth((t - COLLAPSE.c0 - 0.4) / 1.2);
  return (
    <Stage exposure={0.6}>
      <CameraRig cam={cam} near={5} far={90000} />
      <SkySea t={t + 50} sun={sun} shallow={{ file: "k3d/krk_s_collapse.png", rect: krkRect() }} turbidity={2.0} rayleigh={1.1} size={1.2} distortion={1} />
      <Terrain a="before" b="collapse" k={k * k} />
      <mesh position={[c[0] - 40, 0.6, c[1] - 40]} rotation={[-Math.PI / 2, 0, t * 0.05]} renderOrder={5}>
        <planeGeometry args={[520 * (0.6 + 0.4 * churn), 620 * (0.6 + 0.4 * churn)]} />
        <meshStandardMaterial map={churnTex()} transparent opacity={churn * 0.8} depthWrite={false} roughness={0.6} />
      </mesh>
    </Stage>
  );
};
export const collapseCoast = (t: number) => krk().before_coast.map((line) => line.map(([x, z]) => project([x, 0.5, z], collapseCam(t))));

/* ======================================================================= S11 Anak Krakatau is born (1927) */
const ANAK_GROW = [20 / 24, 150 / 24];
export const anakCam = (t: number): Cam => {
  const a = krk().places.anak;
  const k = t / 6.9;
  return { pos: [a[0] - 70 + 10 * k, 4.5, a[1] - 300 + 30 * k], look: [a[0] + 10, 16 + 6 * k, a[1] + 20], fov: lensFov(45) };
};
const anakPuffs = (t: number): Puff[] => {
  const a = krk().places.anak;
  const out: Puff[] = [];
  // cock's-tail jets: bursts of 3-5 dark fingers; each burst fades as it falls back
  for (let b = 0; b < 8; b++) {
    const tb = (8 + b * 19 + (rnd(b) - 0.5) * 6) / 24;
    if (t < tb) continue;
    const age = t - tb;
    const fade = 1 - smooth((age - 1.0) / 0.7);
    if (fade <= 0) continue;
    const nf = 3 + Math.floor(rnd(b + 50) * 3);
    for (let f = 0; f < nf; f++) {
      const s = b * 100 + f * 10;
      const ang = rnd(s) * 6.28, tilt = 0.05 + rnd(s + 1) * 0.55;
      const L = 25 + rnd(s + 2) * 25;
      for (let k = 0; k < 11; k++) {
        const u = (k + 1) / 11;
        const reach = smooth(age / (0.25 + u * 0.35));
        if (reach <= 0) continue;
        const uu = u * reach;
        if (fade < 0.12) continue;
        out.push({
          p: [a[0] + Math.cos(ang) * Math.sin(tilt) * L * uu, 2 + Math.cos(tilt) * L * uu - 6 * uu * uu * tilt + age * 2, a[1] + Math.sin(ang) * Math.sin(tilt) * L * uu],
          // fade by shrinking (an alpha fade over the bright sky turns blue after tone mapping)
          r: (2.6 + 6.5 * u) * (0.6 + 0.4 * reach) * (1 + age * 0.35) * fade,
          rot: rnd(s + k) * 6.28,
          cell: Math.floor(rnd(s + k + 3) * 8),
          a: 1,
          dark: 1,
        });
      }
    }
  }
  // grey steam cloud building above the vent, drifting downwind
  for (let i = 0; i < 36; i++) {
    const tb = (14 + i * 4) / 24;
    if (t < tb) continue;
    const age = t - tb;
    const s = 3000 + i * 9;
    const k = smooth(age / 1.5);
    out.push({
      p: [a[0] + (rnd(s) - 0.5) * 14 + age * 3, 6 + (25 + rnd(s + 1) * 45) * k + age * 4, a[1] + (rnd(s + 2) - 0.5) * 14 + age * 1.5],
      r: (14 + rnd(s + 3) * 12) * (0.35 + 0.65 * k) * (1 + age * 0.08),
      rot: rnd(s + 4) * 6.28,
      cell: Math.floor(rnd(s + 5) * 8),
      a: Math.min(1, age * 4),
      dark: 0.55,
    });
  }
  return out;
};
export const Anak: React.FC = () => {
  const ok = usePreload([...KRK_FILES(["collapse", "today"]), ...SMOKE_FILES]);
  const t = useT();
  if (!ok) return null;
  const cam = anakCam(t);
  const sun = sunDir(32, 90 - 200 + 360);
  const k = smooth((t - ANAK_GROW[0]) / (ANAK_GROW[1] - ANAK_GROW[0]));
  return (
    <Stage exposure={0.62}>
      <CameraRig cam={cam} near={0.5} far={80000} />
      <SkySea t={t + 70} sun={sun} shallow={{ file: "k3d/krk_s_collapse.png", rect: krkRect() }} turbidity={2.0} rayleigh={1.0} />
      <Terrain a="collapse" b="today" k={k} />
      <Smoke puffs={anakPuffs(t)} camPos={cam.pos} look={{ sun, ambient: "#8a8c8e", albedo: "#b2aea8", albedoDark: "#2a2826", lightK: 7.5 }} />
    </Stage>
  );
};

/* ======================================================================= S13 final: Anak Krakatau today at dusk */
export const finalCam = (t: number): Cam => {
  const a = krk().places.anak;
  const k = t / 8.1;
  return { pos: [a[0] + 720 + 120 * k, 18 + 3 * k, a[1] + 240 + 40 * k], look: [a[0] - 40, 30 + 4 * k, a[1] - 60], fov: lensFov(50) };
};
const finalPuffs = (t: number): Puff[] => {
  const a = krk().places.anak;
  const N = 90;
  // dense, overlapping wisp from the crater, bending away with the wind (no bead chain)
  return Array.from({ length: N }, (_, i) => {
    const u = i / (N - 1);
    const s = 7000 + i * 13;
    const bend = Math.pow(u, 1.3);
    const j = 6 + u * 40;
    return {
      p: [a[0] + 8 + bend * 50 + (rnd(s) - 0.5) * j, 24 + 120 * Math.pow(u, 0.6) + (rnd(s + 4) - 0.5) * j * 0.6 + t * 1.2, a[1] - 8 - bend * 300 + (rnd(s + 1) - 0.5) * j - t * 6 * u],
      r: (12 + u * 55) * (0.8 + 0.4 * rnd(s + 5)) * (1 + t * 0.02),
      rot: rnd(s + 2) * 6.28 + t * 0.02,
      cell: Math.floor(rnd(s + 3) * 8),
      a: 0.3 * (1 - 0.6 * u),
      dark: 0.15,
    };
  });
};
export const Final: React.FC = () => {
  const ok = usePreload([...KRK_FILES(["today"]), ...SMOKE_FILES]);
  const t = useT();
  if (!ok) return null;
  const cam = finalCam(t);
  const sun = sunDir(3, 252);
  return (
    <Stage exposure={0.75}>
      <CameraRig cam={cam} near={1} far={90000} />
      <SkySea t={t + 83} sun={sun} shallow={{ file: "k3d/krk_s_today.png", rect: krkRect() }} turbidity={3} rayleigh={1.6} mie={0.005} sunColor="#ffb27a" sunIntensity={2.2} ambient={0.35} ambientSky="#b89a8c" waterColor="#14262e" glint={0.2} />
      <Terrain a="today" />
      <Smoke puffs={finalPuffs(t)} camPos={cam.pos} look={{ sun, sunColor: "#ffc59a", ambient: "#5e5658", albedo: "#a9a6a3", lightK: 3.5, erode: 0 }} />
    </Stage>
  );
};

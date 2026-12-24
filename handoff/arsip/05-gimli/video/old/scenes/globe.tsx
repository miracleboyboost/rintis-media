import React from "react";
import * as THREE from "three";
import { Cam, CameraRig, Stage, V3, lerp, project, smooth, usePreload, useT } from "../core";
import { EARTH_FILES, Earth, ll2v } from "../earth";
import { PalapaSat } from "../sat";

/* Globe shots. Units: km, earth centre at the origin, north = +y. */
export const R = 6371;
export const GEO = 42164;
export const LEO = R + 400;
export const MEO = R + 3600;
/** sun over the western Pacific in the morning (Indonesian forenoon), July declination */
export const GLOBE_SUN = new THREE.Vector3(...ll2v(150, 18)).normalize();

const v = (a: V3) => new THREE.Vector3(...a);
const add = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];

/** camera above (lon, lat) at altitude alt (km), looking at a surface point (lonT, latT) */
export const overCam = (lon: number, lat: number, alt: number, lonT: number, latT: number, fov = 40): Cam => ({
  pos: ll2v(lon, lat, R + alt),
  look: ll2v(lonT, latT, R),
  fov,
  up: [0, 1, 0],
});

/** true if p (km) is not hidden behind the earth as seen from the camera */
export const seen = (p: V3, cam: Cam) => {
  const o = v(cam.pos), d = v(p).sub(o);
  const L = d.length();
  d.normalize();
  const b = o.dot(d), c = o.lengthSq() - R * R;
  const disc = b * b - c;
  if (disc < 0) return true;
  const t0 = -b - Math.sqrt(disc);
  return !(t0 > 0 && t0 < L - 1);
};

/** screen polyline of a circle in the equatorial plane, radius r: [x, y, visible][] */
export const ringPts = (r: number, cam: Cam, n = 360): [number, number, number][] =>
  Array.from({ length: n + 1 }, (_, i) => {
    const a = (i / n) * Math.PI * 2;
    const p: V3 = [r * Math.cos(a), 0, -r * Math.sin(a)];
    const s = project(p, cam);
    return [s[0], s[1], s[2] && seen(p, cam) ? 1 : 0];
  });

/** lon/lat outline on the surface (slightly above it) -> screen polyline */
export const llPts = (ll: [number, number][], cam: Cam, spin = 0): [number, number, number][] =>
  ll.map(([lo, la]) => {
    const p = ll2v(lo + spin, la, R * 1.002);
    const s = project(p, cam);
    return [s[0], s[1], s[2] && seen(p, cam) ? 1 : 0];
  });

const GlobeStage: React.FC<{ cam: Cam; children: React.ReactNode }> = ({ cam, children }) => (
  <Stage logDepth>
    <CameraRig cam={cam} near={10} far={2e6} />
    <color attach="background" args={["#000000"]} />
    {children}
  </Stage>
);

/* ------------------------------------------------------------------ Islands: high over the archipelago, descending into Nusa Tenggara */
export const islandsCam = (t: number): Cam => {
  const k = smooth(t / 8.4);
  const alt = Math.exp(lerp(Math.log(12500), Math.log(3200), k));
  return overCam(lerp(118, 122.5, k), lerp(-5, -12.5, k), alt, lerp(118, 121.5, k), lerp(-0.5, -7.2, k), 40);
};
export const Islands: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const t = useT();
  if (!ok) return null;
  return (
    <GlobeStage cam={islandsCam(t)}>
      <Earth radius={R} sun={GLOBE_SUN} spin={0} segments={512} />
    </GlobeStage>
  );
};

/* ------------------------------------------------------------------ Quiz: pull back from low orbit to geostationary distance */
export const QUIZ_T = { A: 18.815 - 15.2, B: 21.135 - 15.2, C: 23.695 - 15.2 };
export const quizCam = (t: number): Cam => {
  const k1 = smooth((t - 1.0) / 4.0), k2 = smooth((t - 5.0) / 3.4), k3 = smooth((t - 8.0) / 4.0);
  const d = Math.exp(Math.log(21000) + (Math.log(48000) - Math.log(21000)) * k1 + (Math.log(150000) - Math.log(48000)) * k2 + (Math.log(215000) - Math.log(150000)) * k3);
  const lat = lerp(16, 24, k2);
  const p = ll2v(112, lat, d);
  return { pos: p, look: [0, lerp(-1800, -9000, k2), 0], fov: 40, up: [0, 1, 0] };
};
export const Quiz: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const t = useT();
  if (!ok) return null;
  return (
    <GlobeStage cam={quizCam(t)}>
      <Earth radius={R} sun={GLOBE_SUN} spin={0} />
    </GlobeStage>
  );
};

/* ------------------------------------------------------------------ Orbit: GEO explained. Earth turns, Palapa turns with it (stays over 83E) */
export const PALAPA_LON = 83;
export const orbitSpin = (t: number) => ((-40 + t * 9) * Math.PI) / 180; // time-lapse: 9 deg per second
export const orbitCam = (t: number): Cam => {
  // wide oblique view of the ring, then glide in behind the satellite to the classic full-disc view
  const k = smooth((t - 8.6) / 5.2);
  const s = (orbitSpin(t) * 180) / Math.PI;
  const lonC = lerp(90, PALAPA_LON + s, k);
  const wide = ll2v(lonC, 38, 205000);
  const near = ll2v(PALAPA_LON + s + 12, 6, GEO + 16000);
  const pos: V3 = [lerp(wide[0], near[0], k), lerp(wide[1], near[1], k), lerp(wide[2], near[2], k)];
  const look: V3 = [0, lerp(-9000, -400, k), 0];
  return { pos, look, fov: 40, up: [0, 1, 0] };
};
export const satPos = (t: number): V3 => ll2v(PALAPA_LON + (orbitSpin(t) * 180) / Math.PI, 0, GEO);
export const Orbit: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const t = useT();
  if (!ok) return null;
  const sp = satPos(t);
  const cam = orbitCam(t);
  // spacecraft drawn at a symbolic size (~1100 km) so it is visible at this scale
  const dist = v(cam.pos).distanceTo(v(sp));
  const sc = dist * 0.0068;
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, -1), v(sp).normalize().negate());
  return (
    <GlobeStage cam={cam}>
      <Earth radius={R} sun={GLOBE_SUN} spin={orbitSpin(t)} />
      <directionalLight position={[GLOBE_SUN.x * 1e5, GLOBE_SUN.y * 1e5, GLOBE_SUN.z * 1e5]} intensity={3} />
      <ambientLight intensity={0.25} />
      <group position={sp} quaternion={q} scale={sc}>
        <PalapaSat spin={t * 3} />
      </group>
    </GlobeStage>
  );
};

/* ------------------------------------------------------------------ Cover: full disc from Palapa's slot, footprint over Nusantara */
export const coverCam = (t: number): Cam => {
  const k = smooth(t / 5.2);
  const pos = ll2v(PALAPA_LON, 2, GEO + lerp(9000, 4000, k));
  return { pos, look: add(ll2v(108, -4, R * 0.5), [0, 0, 0]), fov: 26, up: [0, 1, 0] };
};
export const Cover: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const t = useT();
  if (!ok) return null;
  return (
    <GlobeStage cam={coverCam(t)}>
      <Earth radius={R} sun={GLOBE_SUN} spin={0} />
    </GlobeStage>
  );
};

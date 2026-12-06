import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Cam, CameraRig, Stage, V3, lerp, path3, smooth, usePreload, useT } from "../core";
import { EARTH_FILES, Earth, faceQuat, useSpaceEnv } from "../earth";
import { PALAPA, PalapaSat, SatriaSat } from "../sat";

/* Space shots near a geostationary satellite. Units: metres around the satellite.
   The earth is drawn at a reduced distance with the true angular size seen from GEO
   (radius / distance = 6371 / 42164), always behind the spacecraft. */
export const GEO_RATIO = 6371 / 42164;
export const DE = 4000; // earth centre distance (scene units)
export const RE = DE * GEO_RATIO;

/** direction from the satellite to the earth centre: behind (-z) and a little below */
export const EARTH_DIR = new THREE.Vector3(0, -0.36, -1).normalize();
/** sun: from the camera side, upper right (local morning over the western half of the disc) */
export const SPACE_SUN = new THREE.Vector3(0.55, 0.35, 0.76).normalize();

/** camera at `pos` framing `target` at vertical screen offset `dy` (fraction of half-height, + = above centre) and `dx` */
export const frame = (pos: V3, target: V3, fov: number, dy = 0, dx = 0): Cam => {
  const p = new THREE.Vector3(...pos);
  const d = new THREE.Vector3(...target).sub(p).normalize();
  const right = new THREE.Vector3().crossVectors(d, new THREE.Vector3(0, 1, 0)).normalize();
  const up = new THREE.Vector3().crossVectors(right, d).normalize();
  const t = Math.tan((fov * Math.PI) / 360);
  const asp = 1080 / 1920;
  // move the look point so that the target lands at (dx, dy)
  const look = d.clone().sub(up.clone().multiplyScalar(dy * t)).sub(right.clone().multiplyScalar(dx * t * asp)).normalize().multiplyScalar(10).add(p);
  return { pos, look: [look.x, look.y, look.z], fov };
};

const SunLight: React.FC<{ dir: THREE.Vector3; intensity?: number; size?: number }> = ({ dir, intensity = 3.2, size = 4 }) => {
  const ref = useRef<THREE.DirectionalLight>(null);
  const { scene } = useThree();
  useLayoutEffect(() => {
    const l = ref.current!;
    l.position.copy(dir).multiplyScalar(40);
    l.target.position.set(0, 0, 0);
    scene.add(l.target);
    l.shadow.camera.left = -size;
    l.shadow.camera.right = size;
    l.shadow.camera.top = size;
    l.shadow.camera.bottom = -size;
    l.shadow.camera.near = 1;
    l.shadow.camera.far = 100;
    l.shadow.mapSize.set(2048, 2048);
    l.shadow.bias = -0.0004;
    l.shadow.normalBias = 0.02;
    l.shadow.camera.updateProjectionMatrix();
  });
  return <directionalLight ref={ref} intensity={intensity} castShadow color="#fff6ea" />;
};

/** the earth as seen from a satellite at sub-satellite longitude `lon` */
export const GeoEarth: React.FC<{ lon: number; lat?: number; sun: THREE.Vector3; dir?: THREE.Vector3 }> = ({ lon, lat = 0, sun, dir = EARTH_DIR }) => {
  const q = useMemo(() => faceQuat(lon, lat, dir.clone().negate()), [lon, lat, dir]);
  const p = dir.clone().multiplyScalar(DE);
  return <Earth radius={RE} pos={[p.x, p.y, p.z]} quat={q} sun={sun} />;
};

export const SpaceStage: React.FC<{ cam: Cam; children: React.ReactNode; exposure?: number }> = ({ cam, children, exposure = 1 }) => (
  <Stage exposure={exposure} logDepth>
    <CameraRig cam={cam} near={0.05} far={DE * 4} />
    <color attach="background" args={["#000000"]} />
    {children}
  </Stage>
);

const SatWithEnv: React.FC<{ spin: number; kind?: "palapa" | "satria"; wing?: number }> = ({ spin, kind = "palapa", wing = 1 }) => {
  const env = useSpaceEnv(EARTH_DIR, 0.16, 1);
  return kind === "palapa" ? <PalapaSat spin={spin} env={env} /> : <SatriaSat env={env} wing={wing} />;
};

/** slow, readable spin (the real HS-333 spins ~90 rpm) */
export const spinAt = (t: number) => t * Math.PI * 2 * 0.12;
const SAT_C: V3 = [0, 0.55, 0];

const PalapaShot: React.FC<{ cam: Cam; t: number; lon?: number }> = ({ cam, t, lon = 83 }) => (
  <SpaceStage cam={cam}>
    <SunLight dir={SPACE_SUN} />
    <ambientLight intensity={0.015} />
    <SatWithEnv spin={spinAt(t)} />
    <GeoEarth lon={lon} sun={SPACE_SUN} />
  </SpaceStage>
);

/* ------------------------------------------------------------------ S1 hook: Palapa above the earth, slow push */
export const hookCam = (t: number): Cam => {
  const k = smooth(t / 6.8);
  return frame([lerp(-0.4, 0.4, k), lerp(2.6, 2.1, k), lerp(25, 20, k)], SAT_C, 30, 0.3, 0);
};
export const Hook: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const t = useT();
  if (!ok) return null;
  return <PalapaShot cam={hookCam(t)} t={t} />;
};

/* ------------------------------------------------------------------ S7 detail: drum, then up to the reflector */
export const detailCam = (t: number): Cam => {
  const pos = path3(
    [
      [0, [4.6, 0.5, 4.8]],
      [4.0, [4.4, 1.4, 3.0]],
      [7.9, [3.9, 2.3, 1.3]],
    ],
    t,
  );
  const tg = path3(
    [
      [0, [0, 0.4, 0]],
      [4.0, [0, 1.1, 0]],
      [7.9, [0, 1.75, -0.1]],
    ],
    t,
  );
  return frame(pos, tg, 34, 0.12);
};
export const Detail: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const t = useT();
  if (!ok) return null;
  return <PalapaShot cam={detailCam(t)} t={t + 20} />;
};

/* ------------------------------------------------------------------ final: pull back, Nusantara on the disc */
export const finalCam = (t: number): Cam => {
  const k = smooth(t / 7.4);
  return frame([lerp(0.6, 0.2, k), lerp(1.6, 3.4, k), lerp(12, 30, k)], SAT_C, 30, lerp(0.3, 0.42, k), 0);
};
export const Final: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const t = useT();
  if (!ok) return null;
  return <PalapaShot cam={finalCam(t)} t={t + 50} />;
};

/* ------------------------------------------------------------------ SATRIA-1 above Papua (146E) */
const SATRIA_EARTH = new THREE.Vector3(0.25, -0.5, -1).normalize();
export const satriaCam = (t: number): Cam => {
  const k = smooth(t / 6.2);
  return frame([lerp(-19, -15, k), lerp(16, 14, k), lerp(64, 56, k)], [0, 0, 0], 32, 0.36);
};
export const Satria: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const t = useT();
  if (!ok) return null;
  return (
    <SpaceStage cam={satriaCam(t)}>
      <SunLight dir={SPACE_SUN} size={20} />
      <ambientLight intensity={0.015} />
      <SatWithEnv spin={0} kind="satria" />
      <GeoEarth lon={146} sun={SPACE_SUN} dir={SATRIA_EARTH} />
    </SpaceStage>
  );
};

/* ------------------------------------------------------------------ Sep: Palapa + spherical third stage leave the Delta second stage (parking orbit, ~185 km) */
const LEO_RATIO = 6371 / (6371 + 9000);
const SEP_EARTH = new THREE.Vector3(0.12, -0.64, -0.76).normalize();
const LeoEarth: React.FC = () => {
  const q = useMemo(() => faceQuat(14, -4, SEP_EARTH.clone().negate(), new THREE.Vector3(0, 0, -1)), []);
  const re = DE * LEO_RATIO;
  const p = SEP_EARTH.clone().multiplyScalar(DE);
  return <Earth radius={re} pos={[p.x, p.y, p.z]} quat={q} sun={SPACE_SUN} atmo={1} segments={512} />;
};
const SecondStage: React.FC<{ env: THREE.Texture }> = ({ env }) => {
  const m = useMemo(
    () => ({
      body: new THREE.MeshStandardMaterial({ color: "#c9c7c0", roughness: 0.55, metalness: 0.1, envMap: env }),
      band: new THREE.MeshStandardMaterial({ color: "#2b2c2e", roughness: 0.6, envMap: env }),
      alu: new THREE.MeshStandardMaterial({ color: "#a9adb1", roughness: 0.4, metalness: 0.8, envMap: env }),
      noz: new THREE.MeshStandardMaterial({ color: "#3b3835", roughness: 0.7, metalness: 0.4, side: THREE.DoubleSide }),
    }),
    [env],
  );
  // axis along +x (flight direction), forward end at x = 0
  return (
    <group rotation={[0, 0, -Math.PI / 2]}>
      <mesh position={[0, -3.0, 0]} material={m.body} castShadow receiveShadow>
        <cylinderGeometry args={[0.76, 0.76, 6, 64]} />
      </mesh>
      <mesh position={[0, -1.0, 0]} material={m.band}>
        <cylinderGeometry args={[0.765, 0.765, 0.5, 64]} />
      </mesh>
      <mesh position={[0, 0.15, 0]} material={m.alu} castShadow>
        <cylinderGeometry args={[0.45, 0.76, 0.3, 48]} />
      </mesh>
      {/* spin table */}
      <mesh position={[0, 0.38, 0]} material={m.alu}>
        <cylinderGeometry args={[0.5, 0.5, 0.16, 48]} />
      </mesh>
      <mesh position={[0, -6.6, 0]} material={m.noz}>
        <cylinderGeometry args={[0.18, 0.55, 1.2, 40, 1, true]} />
      </mesh>
    </group>
  );
};
/** Palapa on top of its spherical TE-364-4 kick motor, axis along +x */
const UpperStack: React.FC<{ env: THREE.Texture; spin: number }> = ({ env, spin }) => {
  const m = useMemo(
    () => ({
      motor: new THREE.MeshStandardMaterial({ color: "#2e2c2a", roughness: 0.75, metalness: 0.2, envMap: env }),
      adapt: new THREE.MeshStandardMaterial({ color: "#b0b3b6", roughness: 0.4, metalness: 0.8, envMap: env }),
      noz: new THREE.MeshStandardMaterial({ color: "#3b3835", roughness: 0.7, metalness: 0.3, side: THREE.DoubleSide }),
    }),
    [env],
  );
  return (
    <group rotation={[spin, 0, 0]}>
      <group rotation={[0, 0, -Math.PI / 2]}>
        <mesh position={[0, 0.25, 0]} material={m.noz}>
          <cylinderGeometry args={[0.12, 0.3, 0.45, 32, 1, true]} />
        </mesh>
        <mesh position={[0, 0.95, 0]} material={m.motor} castShadow>
          <sphereGeometry args={[0.47, 48, 32]} />
        </mesh>
        <mesh position={[0, 1.55, 0]} material={m.adapt}>
          <cylinderGeometry args={[0.9, 0.35, 0.5, 48, 1, true]} />
        </mesh>
        <group position={[0, 1.8 + PALAPA.drumH / 2 + 0.12, 0]}>
          <PalapaSat spin={0} env={env} />
        </group>
      </group>
    </group>
  );
};
/** separation distance (m) of the upper stack from the second stage */
export const sepDx = (t: number) => {
  const ts = Math.max(0, t - 1.2);
  return 0.35 * ts * ts * 0.5 + 0.25 * ts;
};
export const sepCam = (t: number): Cam => {
  const k = smooth(t / 4.5);
  return frame([lerp(-7, -4, k), lerp(6.5, 5.0, k), lerp(20, 17, k)], [lerp(2.6, 4.4, k), 0, 0], 34, 0.18, 0);
};
export const Sep: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const t = useT();
  if (!ok) return null;
  const dx = sepDx(t);
  return (
    <SpaceStage cam={sepCam(t)}>
      <SunLight dir={SPACE_SUN} size={12} />
      <ambientLight intensity={0.02} />
      <SepInner dx={dx} spin={t * 2.4} />
      <LeoEarth />
    </SpaceStage>
  );
};
const SepInner: React.FC<{ dx: number; spin: number }> = ({ dx, spin }) => {
  const env = useSpaceEnv(SEP_EARTH, 0.6, 1.4);
  return (
    <>
      <SecondStage env={env} />
      <group position={[0.46 + dx, 0, 0]}>
        <UpperStack env={env} spin={spin} />
      </group>
    </>
  );
};

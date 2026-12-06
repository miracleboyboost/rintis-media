import React from "react";
import * as THREE from "three";
import { Cam, CameraRig, Stage, V3, lerp, path3, smooth, sunDir, usePreload, useT } from "../core";
import { Plane } from "../plane";
import { Ground } from "../world";
import { SkyDome, SkySpec, Sun, useSkyEnv } from "../util";

/* The jet sits at the world origin and flies west (nose toward -x); the ground slides under it. */
export const HEADING = Math.PI; // rotation about y: local +x (nose) -> world -x (west)
const Q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), HEADING);
/** plane-local point -> world */
export const L = (p: V3): V3 => {
  const v = new THREE.Vector3(...p).applyQuaternion(Q);
  return [v.x, v.y, v.z];
};
export const localCam = (pos: V3, look: V3, fov: number): Cam => ({ pos: L(pos), look: L(look), fov });

/* evening over north-western Ontario, 41,000 ft: deep blue zenith, saturated blue at the horizon (never white) */
export const SKY_HIGH: SkySpec = { zen: "#0b2f6e", hor: "#4a7bbd", warm: "#6c86b0", hpow: 0.42 };
export const SUN_EVE = sunDir(17, 292);
/* 2008, midday */
export const SKY_DAY: SkySpec = { zen: "#13408c", hor: "#5384c5", hpow: 0.5 };
export const SUN_DAY = sunDir(52, 200);

export const CRUISE_FILES = ["k3d/cruise_col.jpg"];
const RED_LAKE: [number, number] = [81.9, -3.3]; // km east / north of the texture centre (-95.0, 51.0)
const SPEED = 230; // m/s ground speed

type AirProps = {
  cam: Cam;
  t: number;
  alt?: number;
  sky?: SkySpec;
  sun?: THREE.Vector3;
  sunColor?: string;
  sunI?: number;
  fanL?: number;
  fanR?: number;
  rat?: number;
  ratSpin?: number;
  pitch?: number;
  bank?: number;
  start?: [number, number]; // km offset of the jet over the texture centre at t=0
  light?: number;
};

const Inner: React.FC<AirProps> = ({ cam, t, alt = 12500, sky = SKY_HIGH, sun = SUN_EVE, sunColor = "#ffe6c4", sunI = 2.6, fanL = 0, fanR = 0, rat = 0, ratSpin = 0, pitch = -0.035, bank = 0, start = RED_LAKE, light = 0.95 }) => {
  const env = useSkyEnv(sky, sun, "#848a8a");
  // texture centre in world coordinates: the jet (origin) is `start` km from it, and the ground slides east as the jet flies west
  const cx = -start[0] * 1000 + SPEED * t;
  const cz = start[1] * 1000;
  return (
    <>
      <CameraRig cam={cam} near={0.5} far={2.5e6} />
      <SkyDome sky={sky} sun={sun} radius={2e6} center={cam.pos} />
      <hemisphereLight args={[sky.hor, "#6f7a72", 0.9]} />
      <Sun dir={sun} intensity={sunI} color={sunColor} size={36} />
      <directionalLight position={[0, -100, 0]} intensity={0.5} color="#aeb2b4" />
      <Ground file="k3d/cruise_col.jpg" half={230} center={[cx, -alt, cz]} camPos={cam.pos} haze={sky.hor} hazeDist={alt > 8000 ? 130000 : 60000} hazeMax={0.97} light={light} />
      <group rotation={[0, HEADING, 0]}>
        <group rotation={[bank, 0, pitch]}>
          <Plane env={env} gear="up" fanL={fanL} fanR={fanR} rat={rat} ratSpin={ratSpin} />
        </group>
      </group>
    </>
  );
};

const AirStage: React.FC<AirProps> = (p) => {
  const ok = usePreload(CRUISE_FILES);
  return <Stage logDepth exposure={1.0}>{ok ? <Inner {...p} /> : null}</Stage>;
};

/* windmilling fans of dead engines turn slowly; running engines turn fast */
const fanAngle = (t: number, rpm: (t: number) => number) => {
  let a = 0;
  const dt = 1 / 24;
  for (let s = 0; s < t; s += dt) a += rpm(s) * dt;
  return a;
};

/* ------------------------------------------------------------------ shots */
export const hookCam = (t: number) => {
  const k = smooth(t / 8);
  return localCam([lerp(-150, -128, k), lerp(40, 33, k), lerp(100, 116, k)], [lerp(0, 1, k), -1.5, 0], 30);
};
export const Hook: React.FC = () => {
  const t = useT();
  return <AirStage cam={hookCam(t)} t={t + 40} fanL={fanAngle(t, () => 1.1)} fanR={fanAngle(t, () => 1.3) + 1} rat={1} ratSpin={t * 40} />;
};

/** both engines run down one after the other (left first) */
export const outCam = (t: number) => {
  const k = smooth(t / 3.9);
  return localCam([lerp(134.8, 131.9, k), lerp(-6.6, -1.9, k), lerp(-82.2, -97.8, k)], [lerp(1.1, -1.3, k), -2.5, lerp(-7.1, -4.8, k)], 30);
};
export const OUT_L = 1.0, OUT_R = 2.1; // seconds into the shot when each engine dies
export const Out: React.FC = () => {
  const t = useT();
  const run = (die: number) => (s: number) => (s < die ? 9 : 1.1 + 7.9 * Math.exp(-(s - die) * 1.6));
  return <AirStage cam={outCam(t)} t={t} fanL={fanAngle(t, run(OUT_L))} fanR={fanAngle(t, run(OUT_R))} />;
};

/** the ram air turbine drops out of the right wing-root fairing and spins up; camera pulls back to the whole jet */
export const ratCam = (t: number): Cam => {
  const k = smooth(Math.max(0, (t - 1.6) / 3.6));
  return localCam(path3([[0, [-10.5, -6.6, 8.2]], [1.6, [-11.5, -7.4, 9.8]], [5.2, [-81.3, -42.6, 135.6]]], t), mix([-4.9, -3.9, 1.55], [-2.6, -2, -1.5], k), lerp(40, 32, k));
};
const mix = (a: V3, b: V3, k: number): V3 => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];
export const Rat: React.FC = () => {
  const t = useT();
  const dep = smooth(Math.max(0, (t - 0.3) / 0.9));
  return <AirStage cam={ratCam(t)} t={t + 60} alt={9000} fanL={fanAngle(t, () => 1.1)} fanR={fanAngle(t, () => 1.2)} rat={dep} ratSpin={fanAngle(t, (s) => 28 * smooth((s - 0.8) / 0.8))} start={[20, -10]} pitch={-0.05} />;
};

/** 2008: the same jet back in service on a bright day */
export const againCam = (t: number) => {
  const k = smooth(t / 4.3);
  return localCam([lerp(112.1, 96.7, k), lerp(17, 22.3, k), lerp(-132.9, -149.5, k)], [lerp(-1.5, -0.9, k), -1.5, lerp(-1.3, -0.6, k)], 30);
};
export const Again: React.FC = () => {
  const t = useT();
  return <AirStage cam={againCam(t)} t={t} sky={SKY_DAY} sun={SUN_DAY} sunColor="#fff4e6" sunI={2.4} fanL={fanAngle(t, () => 9)} fanR={fanAngle(t, () => 9) + 0.6} pitch={0.02} start={[-60, 40]} light={1.05} />;
};

/** callback to the hook: the glide at 12 km, camera slowly rising away */
export const finalCam = (t: number) => {
  const k = smooth(t / 8.5);
  return localCam([lerp(-128, -170, k), lerp(33, 58, k), lerp(116, 150, k)], [0, lerp(-1.5, -6, k), 0], 30);
};
export const Final: React.FC = () => {
  const t = useT();
  return <AirStage cam={finalCam(t)} t={t + 48} fanL={fanAngle(t, () => 1.1)} fanR={fanAngle(t, () => 1.3) + 1} rat={1} ratSpin={t * 40} />;
};

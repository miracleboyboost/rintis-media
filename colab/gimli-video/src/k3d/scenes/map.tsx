import React from "react";
import * as THREE from "three";
import { Cam, CameraRig, Stage, V3, lerp, smooth, usePreload, useT } from "../core";
import { Ground } from "../world";
import { CRUISE_FILES } from "./air";

/* Manitoba / north-western Ontario from high above (real lakes from elevation data). World metres, texture centre (-95, 51) at the origin, north = -z. */
export const llw = (lon: number, lat: number, h = 0): V3 => [(lon + 95) * 111.2 * Math.cos((lat * Math.PI) / 180) * 1000, h, -(lat - 51) * 111200];
export const PLACES = {
  redLake: [-93.83, 50.97] as [number, number],
  winnipeg: [-97.14, 49.9] as [number, number],
  gimli: [-97.04, 50.63] as [number, number],
  turn: [-96.35, 50.42] as [number, number],
};
/** illustrative glide track: west toward Winnipeg, then the turn north-west to Gimli */
export const glideTrack = (n = 80): V3[] => {
  const a = llw(...PLACES.redLake, 300), b = llw(...PLACES.turn, 300), c = llw(...PLACES.gimli, 300);
  const curve = new THREE.QuadraticBezierCurve3(new THREE.Vector3(...a), new THREE.Vector3(...b), new THREE.Vector3(...c));
  return curve.getPoints(n).map((p) => [p.x, p.y, p.z] as V3);
};

export const mapCam = (t: number): Cam => {
  const k = smooth(t / 9.5);
  const mid = llw(lerp(-95.2, -96.05, k), lerp(50.74, 50.62, k));
  // looking down from the east-southeast, west is "up" on screen
  return { pos: [mid[0] + lerp(80000, 58000, k), lerp(290000, 215000, k), mid[2] + lerp(22000, 16000, k)], look: [mid[0] - 6000, 0, mid[2]], fov: 40, up: [-1, 0, -0.12] };
};

const Inner: React.FC<{ cam: Cam }> = ({ cam }) => (
  <>
    <CameraRig cam={cam} near={100} far={3e6} />
    <color attach="background" args={["#0d1c2c"]} />
    <Ground file="k3d/cruise_col.jpg" half={230} center={[0, 0, 0]} camPos={cam.pos} haze="#4a7bbd" hazeDist={1e9} hazeMax={0} light={1.12} curv={0} detail={0.3} size={480000} />
  </>
);

export const MapView: React.FC = () => {
  const ok = usePreload(CRUISE_FILES);
  const cam = mapCam(useT());
  return <Stage logDepth exposure={1.0}>{ok ? <Inner cam={cam} /> : null}</Stage>;
};

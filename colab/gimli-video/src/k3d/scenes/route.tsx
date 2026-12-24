import React from "react";
import * as THREE from "three";
import { Cam, CameraRig, Stage, lerp, smooth, usePreload, useT } from "../core";
import { EARTH_FILES, Earth, ll2v } from "../earth";

/* Globe: Canada, the planned route Montreal -> Ottawa -> Edmonton. Units km, earth centre at the origin. */
export const R = 6371;
export const SUN_GLOBE = new THREE.Vector3(...ll2v(-95, 22)).normalize();
export const CITIES = {
  montreal: [-73.74, 45.47] as [number, number],
  ottawa: [-75.67, 45.32] as [number, number],
  edmonton: [-113.58, 53.31] as [number, number],
};
export const routeCam = (t: number): Cam => {
  const k = smooth(t / 3);
  return { pos: ll2v(lerp(-84, -94, k), lerp(26, 33, k), R + lerp(17000, 9800, k)), look: ll2v(lerp(-88, -94, k), lerp(44, 49, k), R), fov: 34, up: [0, 1, 0] };
};
export const Route: React.FC = () => {
  const ok = usePreload(EARTH_FILES);
  const cam = routeCam(useT());
  return (
    <Stage logDepth>
      <CameraRig cam={cam} near={10} far={2e6} />
      <color attach="background" args={["#000000"]} />
      {ok ? <Earth radius={R} sun={SUN_GLOBE} spin={0} segments={512} /> : null}
    </Stage>
  );
};

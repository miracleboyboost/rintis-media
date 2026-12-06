import React from "react";
import * as THREE from "three";
import { useCurrentFrame } from "remotion";
import { Cam, CameraRig, Stage, sunDir } from "../core";
import { Plane, GROUND_Y } from "../plane";
import { SkyDome, Sun, speckle, useSkyEnv, SkySpec } from "../util";

const SKY: SkySpec = { zen: "#2a5fa8", hor: "#7ea6d6", below: "#5b6150" };
const SUN = sunDir(48, 210);

const CAMS: Cam[] = [
  { pos: [-38, 4, 52], look: [-2, 1, 0], fov: 38 }, // rear 3/4 left (like the Toronto photo, mirrored)
  { pos: [72, 0, 2], look: [0, 1.5, 0], fov: 34 }, // head-on (Gimli photo)
  { pos: [0, 2, 92], look: [0, 2.5, 0], fov: 34 }, // side
  { pos: [40, 30, 40], look: [0, 0, 0], fov: 40 }, // high front 3/4
  { pos: [24, -1, 14], look: [18, 0, 0], fov: 40 }, // nose close
  { pos: [-10, 6, 20], look: [-17, 6, 0], fov: 40 }, // tail close
];

const Inner: React.FC<{ cam: Cam }> = ({ cam }) => {
  const env = useSkyEnv(SKY, SUN, "#6b6c62");
  const conc = React.useMemo(() => speckle("#a9a69c", "#6f6c64", "#c9c6bc", 30000, [30, 30]), []);
  return (
    <>
      <CameraRig cam={cam} near={0.3} far={30000} />
      <SkyDome sky={SKY} sun={SUN} />
      <hemisphereLight args={["#bcd3ef", "#6d6a5c", 0.9]} />
      <Sun dir={SUN} intensity={3.0} color="#fff3e2" size={40} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, GROUND_Y, 0]} receiveShadow>
        <planeGeometry args={[2000, 2000]} />
        <meshStandardMaterial map={conc} roughness={0.95} />
      </mesh>
      <Plane env={env} gear="down" />
    </>
  );
};

export const Studio: React.FC = () => {
  const f = useCurrentFrame();
  const cam = CAMS[Math.min(CAMS.length - 1, f)];
  return (
    <Stage exposure={1.0}>
      <Inner cam={cam} />
    </Stage>
  );
};
export const _unused = THREE;

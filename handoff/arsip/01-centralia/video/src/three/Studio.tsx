import React, { useLayoutEffect } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

/** soft studio / interior lighting: room environment reflections + key light with fixed shadow camera */
export const StudioEnv: React.FC<{
  bg?: string;
  exposure?: number;
  env?: number;
  keyI?: number;
  keyPos?: [number, number, number];
  target?: [number, number, number];
  shadowSize?: number;
  hemi?: number;
  fog?: [string, number, number];
  clip?: boolean;
}> = ({ bg = "#c9d0d6", exposure = 0.9, env = 0.8, keyI = 2.2, keyPos = [60, 120, 80], target = [0, 0, 0], shadowSize = 80, hemi = 0.4, fog, clip = false }) => {
  const { gl, scene } = useThree();
  useLayoutEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = exposure;
    gl.shadowMap.enabled = true;
    gl.shadowMap.type = THREE.PCFSoftShadowMap;
    gl.localClippingEnabled = clip;
    const pm = new THREE.PMREMGenerator(gl);
    const tex = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environment = tex;
    scene.environmentIntensity = env;
    scene.background = new THREE.Color(bg);
    scene.fog = fog ? new THREE.Fog(fog[0], fog[1], fog[2]) : null;
    return () => {
      tex.dispose();
      pm.dispose();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gl, scene, bg, exposure, env, fog?.[0], fog?.[1], fog?.[2], clip]);
  const p: [number, number, number] = [target[0] + keyPos[0], target[1] + keyPos[1], target[2] + keyPos[2]];
  return (
    <>
      <directionalLight
        position={p}
        target-position={target}
        intensity={keyI}
        color="#fff4e6"
        castShadow
        shadow-mapSize-width={4096}
        shadow-mapSize-height={4096}
        shadow-camera-left={-shadowSize}
        shadow-camera-right={shadowSize}
        shadow-camera-top={shadowSize}
        shadow-camera-bottom={-shadowSize}
        shadow-camera-near={1}
        shadow-camera-far={Math.hypot(...keyPos) * 2.5}
        shadow-bias={-0.0004}
        shadow-normalBias={0.05}
      />
      <hemisphereLight args={["#e8eef5", "#6b6f72", hemi]} />
    </>
  );
};

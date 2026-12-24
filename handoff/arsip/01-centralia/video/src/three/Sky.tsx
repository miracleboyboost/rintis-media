import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";

export type Mood = "overcast" | "winter" | "dusk" | "night";

const PAL: Record<Mood, { top: string; hor: string; ground: string; fog: string; sun: string; sunI: number; hemiSky: string; hemiGnd: string; hemi: number; exp: number; glow: string; glowA: number }> = {
  overcast: { top: "#8f98a3", hor: "#d5d9dc", ground: "#5d6650", fog: "#c9cfd3", sun: "#f2f1ec", sunI: 1.25, hemiSky: "#d9dee4", hemiGnd: "#55604a", hemi: 1.25, exp: 0.95, glow: "#ffffff", glowA: 0.0 },
  winter: { top: "#8c949c", hor: "#cfd3d6", ground: "#6b6656", fog: "#c4c9cc", sun: "#eef0f2", sunI: 1.1, hemiSky: "#d6dbe0", hemiGnd: "#6a6452", hemi: 1.25, exp: 0.95, glow: "#ffffff", glowA: 0.0 },
  dusk: { top: "#3b4150", hor: "#b98a6a", ground: "#3a3a34", fog: "#7d6f68", sun: "#ffb98a", sunI: 1.2, hemiSky: "#8d8fa0", hemiGnd: "#3d3a33", hemi: 0.9, exp: 0.9, glow: "#ff9a5a", glowA: 0.55 },
  night: { top: "#0d1118", hor: "#2a2c33", ground: "#15161a", fog: "#22242a", sun: "#9fb0d0", sunI: 0.35, hemiSky: "#4a5468", hemiGnd: "#1a1a1c", hemi: 0.45, exp: 1.0, glow: "#ff7a2a", glowA: 0.2 },
};
export const moodFog = (m: Mood) => PAL[m].fog;

const domeMat = (m: Mood) =>
  new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
    uniforms: {
      top: { value: new THREE.Color(PAL[m].top) },
      hor: { value: new THREE.Color(PAL[m].hor) },
      gnd: { value: new THREE.Color(PAL[m].fog) },
      glow: { value: new THREE.Color(PAL[m].glow) },
      glowA: { value: PAL[m].glowA },
    },
    vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); vec4 p = modelViewMatrix*vec4(position,1.0); gl_Position = projectionMatrix*p; gl_Position.z = gl_Position.w; }`,
    fragmentShader: `uniform vec3 top; uniform vec3 hor; uniform vec3 gnd; uniform vec3 glow; uniform float glowA; varying vec3 vD;
      // soft, banding-free gradient with a broad warm glow toward -x (setting sun side)
      float h(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,37.719)))*43758.5453); }
      void main(){
        float y = vD.y;
        vec3 c = y > 0.0 ? mix(hor, top, pow(clamp(y,0.0,1.0), 0.55)) : mix(hor, gnd, clamp(-y*6.0,0.0,1.0));
        float g = pow(max(0.0, dot(normalize(vec3(-1.0,0.08,-0.35)), vD)), 3.0) * glowA * (1.0 - clamp(y*2.5,0.0,1.0));
        c = mix(c, glow, g);
        c += (h(vD*913.0) - 0.5) / 255.0;
        gl_FragColor = vec4(c, 1.0);
        #include <colorspace_fragment>
      }`,
  });

/** Overcast / winter / dusk sky: gradient dome, soft key light, sky-matched IBL + fog. 1 unit = 1 m. */
export const Sky: React.FC<{ mood?: Mood; center?: [number, number, number]; size?: number; fogNear?: number; fogFar?: number; sunDir?: [number, number, number] }> = ({
  mood = "overcast",
  center = [0, 0, 0],
  size = 300,
  fogNear = 250,
  fogFar = 2600,
  sunDir = [-0.45, 0.75, 0.5],
}) => {
  const { gl, scene } = useThree();
  const P = PAL[mood];
  const dome = useMemo(() => domeMat(mood), [mood]);
  useLayoutEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = P.exp;
    gl.shadowMap.enabled = true;
    gl.shadowMap.type = THREE.PCFSoftShadowMap;
    gl.localClippingEnabled = true;
    const pmrem = new THREE.PMREMGenerator(gl);
    const env = new THREE.Scene();
    const m = domeMat(mood);
    env.add(new THREE.Mesh(new THREE.SphereGeometry(100, 48, 24), m));
    const tex = pmrem.fromScene(env, 0.02).texture;
    scene.environment = tex;
    scene.environmentIntensity = 0.7;
    scene.background = new THREE.Color(P.fog);
    scene.fog = new THREE.Fog(P.fog, fogNear, fogFar);
    return () => {
      tex.dispose();
      pmrem.dispose();
    };
  }, [gl, scene, mood, P, fogNear, fogFar]);
  const d = new THREE.Vector3(...sunDir).normalize().multiplyScalar(size * 2.2);
  return (
    <>
      <mesh material={dome} frustumCulled={false} renderOrder={-10}>
        <sphereGeometry args={[9000, 64, 32]} />
      </mesh>
      <directionalLight
        position={[center[0] + d.x, center[1] + d.y, center[2] + d.z]}
        target-position={center}
        intensity={P.sunI}
        color={P.sun}
        castShadow
        shadow-mapSize-width={4096}
        shadow-mapSize-height={4096}
        shadow-camera-left={-size}
        shadow-camera-right={size}
        shadow-camera-top={size}
        shadow-camera-bottom={-size}
        shadow-camera-near={1}
        shadow-camera-far={size * 5}
        shadow-bias={-0.0004}
        shadow-normalBias={Math.max(0.02, size / 4096)}
        shadow-radius={6}
      />
      <hemisphereLight args={[P.hemiSky, P.hemiGnd, P.hemi]} />
    </>
  );
};

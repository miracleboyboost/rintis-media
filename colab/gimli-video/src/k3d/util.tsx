import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { V3, rnd } from "./core";

/* ------------------------------------------------------------------ sky: saturated gradient, never a white horizon */
const SKY_VS = `
#include <common>
#include <logdepthbuf_pars_vertex>
varying vec3 vD;
void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
#include <logdepthbuf_vertex>
}`;
const SKY_FS = `
#include <logdepthbuf_pars_fragment>
uniform vec3 zen; uniform vec3 hor; uniform vec3 warm; uniform vec3 sun; uniform float hpow; uniform vec3 below; varying vec3 vD;
void main(){
#include <logdepthbuf_fragment>
  vec3 d = normalize(vD);
  float h = max(d.y, 0.0);
  vec3 c = mix(hor, zen, pow(h, hpow));
  float s = max(dot(normalize(vec3(d.x, 0.0, d.z)), normalize(vec3(sun.x, 0.0, sun.z))), 0.0);
  c = mix(c, warm, pow(s, 6.0) * pow(1.0 - h, 6.0) * 0.45);
  if (d.y < 0.0) c = below;
  gl_FragColor = vec4(c, 1.0);
}`;
const col = (h: string) => new THREE.Color(h);

export type SkySpec = { zen: string; hor: string; warm?: string; below?: string; hpow?: number };

const skyMat = (s: SkySpec, sun: THREE.Vector3, side: THREE.Side) =>
  new THREE.ShaderMaterial({
    vertexShader: SKY_VS,
    fragmentShader: SKY_FS,
    side,
    depthWrite: false,
    uniforms: {
      zen: { value: col(s.zen) },
      hor: { value: col(s.hor) },
      warm: { value: col(s.warm ?? s.hor) },
      below: { value: col(s.below ?? s.hor) },
      sun: { value: sun.clone() },
      hpow: { value: s.hpow ?? 0.55 },
    },
  });

export const SkyDome: React.FC<{ sky: SkySpec; sun: THREE.Vector3; radius?: number; center?: V3 }> = ({ sky, sun, radius = 20000, center = [0, 0, 0] }) => {
  const mat = useMemo(() => skyMat(sky, sun, THREE.BackSide), [sky, sun]);
  return (
    <mesh material={mat} renderOrder={-1} position={center} frustumCulled={false}>
      <sphereGeometry args={[radius, 64, 32]} />
    </mesh>
  );
};

/** PMREM environment from the same sky over a ground colour */
export const useSkyEnv = (sky: SkySpec, sun: THREE.Vector3, ground = "#3a3d35") => {
  const { gl } = useThree();
  return useMemo(() => {
    const s = new THREE.Scene();
    s.add(new THREE.Mesh(new THREE.SphereGeometry(10, 64, 32), skyMat({ ...sky, warm: sky.hor }, sun, THREE.BackSide)));
    const g = new THREE.Mesh(new THREE.CircleGeometry(9.9, 48), new THREE.MeshBasicMaterial({ color: ground }));
    g.rotation.x = -Math.PI / 2;
    g.position.y = -0.3;
    s.add(g);
    const pm = new THREE.PMREMGenerator(gl);
    const rt = pm.fromScene(s, 0.02);
    pm.dispose();
    return rt.texture;
  }, [gl, sky, sun, ground]);
};

export const Sun: React.FC<{ dir: THREE.Vector3; intensity: number; color: string; size: number; target?: V3; far?: number; dist?: number; map?: number }> = ({
  dir,
  intensity,
  color,
  size,
  target = [0, 0, 0],
  far = 600,
  dist = 250,
  map = 4096,
}) => {
  const ref = useRef<THREE.DirectionalLight>(null);
  const { scene } = useThree();
  useLayoutEffect(() => {
    const l = ref.current!;
    l.position.set(target[0] + dir.x * dist, target[1] + dir.y * dist, target[2] + dir.z * dist);
    l.target.position.set(...target);
    scene.add(l.target);
    Object.assign(l.shadow.camera, { left: -size, right: size, top: size, bottom: -size, near: 1, far });
    l.shadow.mapSize.set(map, map);
    l.shadow.bias = -0.0002;
    l.shadow.normalBias = 0.04;
    l.shadow.camera.updateProjectionMatrix();
  });
  return <directionalLight ref={ref} intensity={intensity} color={color} castShadow />;
};

export const canvasTex = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, rep: [number, number] = [1, 1], flipY = true) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(...rep);
  t.anisotropy = 16;
  t.flipY = flipY;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  return t;
};

/** speckled surface (concrete, asphalt, grass) */
export const speckle = (base: string, dark: string, light: string, n = 9000, rep: [number, number] = [1, 1], size = 1024) =>
  canvasTex(
    size,
    size,
    (g) => {
      g.fillStyle = base;
      g.fillRect(0, 0, size, size);
      for (let i = 0; i < n; i++) {
        g.fillStyle = rnd(i * 1.3) > 0.5 ? dark : light;
        g.globalAlpha = 0.1 + 0.25 * rnd(i * 2.1);
        const s = 1 + rnd(i * 3.7) * 4;
        g.fillRect(rnd(i) * size, rnd(i * 7.9) * size, s, s);
      }
      g.globalAlpha = 1;
    },
    rep,
  );

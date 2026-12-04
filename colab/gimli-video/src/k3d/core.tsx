import React, { useEffect, useLayoutEffect, useState } from "react";
import * as THREE from "three";
import { GLTFLoader, GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { staticFile, useCurrentFrame, useDelayRender, useVideoConfig } from "remotion";
import { Post } from "./Post";
import { HEIGHT, WIDTH } from "../theme";

/* ------------------------------------------------------------------ assets (cached, blocking via delayRender) */
const P: Record<string, Promise<unknown>> = {};
const C: Record<string, unknown> = {};
const load = (file: string): Promise<unknown> => {
  if (!P[file]) {
    const url = staticFile(file);
    if (file.endsWith(".glb")) P[file] = new GLTFLoader().loadAsync(url);
    else if (file.endsWith(".bin")) P[file] = fetch(url).then((r) => r.arrayBuffer()).then((b) => new Float32Array(b));
    else if (file.endsWith(".json")) P[file] = fetch(url).then((r) => r.json());
    else P[file] = new THREE.TextureLoader().loadAsync(url);
    P[file] = P[file].then((v) => (C[file] = v));
  }
  return P[file];
};

/** call in the DOM part (outside the canvas) of a scene; blocks rendering until all files are loaded */
export const usePreload = (files: string[]) => {
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [h] = useState(() => (files.every((f) => f in C) ? null : delayRender("k3d " + files.join(","), { timeoutInMilliseconds: 120000 })));
  const [, force] = useState(0);
  useEffect(() => {
    if (h === null) return;
    Promise.all(files.map(load))
      .then(() => {
        force(1);
        requestAnimationFrame(() => requestAnimationFrame(() => continueRender(h)));
      })
      .catch((e) => cancelRender(e));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [h]);
  return files.every((f) => f in C);
};

const texDone: Record<string, THREE.Texture> = {};
export const tex = (file: string, srgb = true, repeat = false) => {
  const key = file + srgb + repeat;
  if (texDone[key]) return texDone[key];
  const t = (C[file] as THREE.Texture).clone();
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = 8;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.needsUpdate = true;
  texDone[key] = t;
  return t;
};
export const bin = (file: string) => C[file] as Float32Array;
export const json = <T,>(file: string) => C[file] as T;
export const glb = (file: string) => C[file] as GLTF;

/* ------------------------------------------------------------------ time helpers */
export const useT = () => useCurrentFrame() / useVideoConfig().fps;
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
export const smooth = (x: number) => {
  const k = clamp01(x);
  return k * k * (3 - 2 * k);
};
export type V3 = [number, number, number];
export const mix3 = (a: V3, b: V3, k: number): V3 => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];
/** piecewise smooth path through keys [[t, value], ...] */
export const path3 = (keys: [number, V3][], t: number): V3 => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const k = (t - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]);
      return mix3(keys[i - 1][1], keys[i][1], smooth(k) * 0.5 + k * 0.5);
    }
  }
  return keys[keys.length - 1][1];
};
/** deterministic random */
export const rnd = (seed: number) => {
  const s = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return s - Math.floor(s);
};

/* ------------------------------------------------------------------ camera */
export type Cam = { pos: V3; look: V3; fov: number; roll?: number; up?: V3 };
/** Blender lens (mm, portrait 36 mm sensor height) -> vertical fov degrees */
export const lensFov = (mm: number) => (2 * Math.atan(18 / mm) * 180) / Math.PI;

export const CameraRig: React.FC<{ cam: Cam; near?: number; far?: number }> = ({ cam, near = 0.5, far = 60000 }) => {
  const { camera } = useThree();
  useLayoutEffect(() => {
    const c = camera as THREE.PerspectiveCamera;
    c.position.set(...cam.pos);
    const r = cam.roll ?? 0;
    if (cam.up) c.up.set(...cam.up);
    else c.up.set(Math.sin(r), Math.cos(r), 0);
    c.lookAt(...cam.look);
    c.fov = cam.fov;
    c.near = near;
    c.far = far;
    c.aspect = WIDTH / HEIGHT;
    c.updateProjectionMatrix();
    c.updateMatrixWorld(true);
  });
  return null;
};

const _pc = new THREE.PerspectiveCamera();
/** world point -> screen px for a Cam; [x, y, visible] */
export const project = (p: V3, cam: Cam): [number, number, number] => {
  _pc.fov = cam.fov;
  _pc.aspect = WIDTH / HEIGHT;
  _pc.near = 0.5;
  _pc.far = 1e6;
  _pc.position.set(...cam.pos);
  const r = cam.roll ?? 0;
  if (cam.up) _pc.up.set(...cam.up);
  else _pc.up.set(Math.sin(r), Math.cos(r), 0);
  _pc.lookAt(...cam.look);
  _pc.updateProjectionMatrix();
  _pc.updateMatrixWorld(true);
  const v = new THREE.Vector3(...p).project(_pc);
  const vis = v.z < 1 && Math.abs(v.x) < 1.2 && Math.abs(v.y) < 1.2 ? 1 : 0;
  return [(v.x * 0.5 + 0.5) * WIDTH, (-v.y * 0.5 + 0.5) * HEIGHT, vis];
};

/* ------------------------------------------------------------------ stage */
export const Stage: React.FC<{ children: React.ReactNode; bloom?: number; threshold?: number; ao?: number; exposure?: number; tone?: THREE.ToneMapping; logDepth?: boolean }> = ({
  children,
  bloom = 0,
  threshold = 0.95,
  ao = 0,
  exposure = 1,
  tone = THREE.ACESFilmicToneMapping,
  logDepth = false,
}) => {
  const { width, height } = useVideoConfig();
  return (
    <ThreeCanvas width={width} height={height} shadows camera={{ fov: 40, near: 0.5, far: 60000 }} gl={{ antialias: true, preserveDrawingBuffer: true, logarithmicDepthBuffer: logDepth }} dpr={1}>
      <Tone exposure={exposure} tone={tone} />
      {children}
      <Post ao={ao} bloom={bloom} threshold={threshold} />
    </ThreeCanvas>
  );
};

const Tone: React.FC<{ exposure: number; tone: THREE.ToneMapping }> = ({ exposure, tone }) => {
  const { gl } = useThree();
  useLayoutEffect(() => {
    gl.toneMapping = tone;
    gl.toneMappingExposure = exposure;
    gl.shadowMap.type = THREE.PCFSoftShadowMap;
  }, [gl, exposure, tone]);
  return null;
};

/** sun direction (unit, pointing TO the sun) from elevation / azimuth in degrees; azimuth 0 = north (-z), 90 = east (+x) */
export const sunDir = (elev: number, az: number) => {
  const e = (elev * Math.PI) / 180, a = (az * Math.PI) / 180;
  return new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e));
};

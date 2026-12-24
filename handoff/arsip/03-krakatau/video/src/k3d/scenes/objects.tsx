import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { Cam, CameraRig, Stage, V3, bin, glb, json, rnd, usePreload, useT } from "../core";
import { SkySea, waterNormals } from "../sea";
import { Puff, SMOKE_FILES, Smoke } from "../smoke";
import { KRK_FILES, Terrain, krk, krkHeight } from "../terrain";

/* ------------------------------------------------------------------ shared: Blender camera / lights / models */
type CamData = {
  f0: number;
  frames: { p: V3; l: V3; u: V3; fov: number }[];
  lights: { name: string; type: string; pos: V3; dir: V3; energy: number; color: number[]; size: number }[];
  world: { color: number[]; strength: number } | null;
};
const camData = (name: string) => json<CamData>(`k3d/cam_${name}.json`);
const lerp3 = (a: V3, b: V3, k: number): V3 => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
/** camera at scene-local time t (24 fps Blender frames, frame 1 = t 0) */
export const blenderCam = (name: string, t: number): Cam => {
  const F = camData(name).frames;
  const x = Math.max(0, Math.min(F.length - 1, t * 24));
  const i = Math.min(F.length - 2, Math.floor(x));
  const k = x - i;
  const a = F[i], b = F[i + 1];
  return { pos: lerp3(a.p, b.p, k), look: lerp3(a.l, b.l, k), up: lerp3(a.u, b.u, k), fov: a.fov + (b.fov - a.fov) * k };
};

export type MatSpec = THREE.MeshPhysicalMaterialParameters & { patch?: (sh: THREE.WebGLProgramParametersWithUniforms) => void; vary?: number };

/** GLB scene with materials overridden by name, animation driven by time, optional hidden nodes */
const useModel = (file: string, mats: Record<string, MatSpec>, hide: string[] = []) => {
  const g = glb(file);
  return useMemo(() => {
    const scene = g.scene;
    const cache: Record<string, THREE.Material> = {};
    const make = (name: string, old: THREE.MeshStandardMaterial) => {
      const spec = mats[name];
      if (!spec) return old;
      const { patch, vary, ...p } = spec;
      if (!cache[name]) {
        const m = new THREE.MeshPhysicalMaterial({ map: old.map ?? null, ...p });
        if (patch) {
          m.onBeforeCompile = patch;
          // patches bake constants into GLSL: one program per material name
          m.customProgramCacheKey = () => file + ":" + name;
        }
        cache[name] = m;
      }
      if (vary) {
        const c = (cache[name] as THREE.MeshPhysicalMaterial).clone();
        const s = 1 + (Math.random() - 0.5) * vary;
        c.color.multiplyScalar(s);
        return c;
      }
      return cache[name];
    };
    scene.traverse((o) => {
      if (hide.some((h) => o.name === h || (h.endsWith("*") && o.name.startsWith(h.slice(0, -1))))) o.visible = false;
      const m = o as THREE.Mesh;
      if (m.isMesh) {
        m.castShadow = true;
        m.receiveShadow = true;
        m.material = Array.isArray(m.material) ? m.material.map((x) => make(x.name, x as THREE.MeshStandardMaterial)) : make(m.material.name, m.material as THREE.MeshStandardMaterial);
      }
    });
    const mixer = new THREE.AnimationMixer(scene);
    for (const c of g.animations) mixer.clipAction(c).play();
    return { scene, mixer };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [g]);
};
const Model: React.FC<{ file: string; t: number; mats: Record<string, MatSpec>; hide?: string[]; onReady?: (s: THREE.Object3D) => void }> = ({ file, t, mats, hide, onReady }) => {
  const { scene, mixer } = useModel(file, mats, hide);
  useLayoutEffect(() => {
    mixer.setTime(t + 1 / 24);
    scene.updateMatrixWorld(true);
    onReady?.(scene);
  });
  return <primitive object={scene} />;
};

/** studio environment for metal reflections (indoor shots) */
const Room: React.FC<{ bg: string; env?: number }> = ({ bg, env = 0.35 }) => {
  const { gl, scene } = useThree();
  const tex = useMemo(() => {
    const pm = new THREE.PMREMGenerator(gl);
    const rt = pm.fromScene(new RoomEnvironment(), 0.04);
    pm.dispose();
    return rt.texture;
  }, [gl]);
  useLayoutEffect(() => {
    scene.environment = tex;
    scene.environmentIntensity = env;
    scene.background = new THREE.Color(bg);
    scene.fog = null;
  });
  return null;
};

/** Blender area lights -> spot lights aimed at `target` (key light casts shadows) */
const AreaRig: React.FC<{ name: string; target: V3; k?: number; shadowName?: string; shadowSize?: number }> = ({ name, target, k = 0.3, shadowName = "Key", shadowSize = 1024 }) => {
  const L = camData(name).lights;
  const tgt = useMemo(() => {
    const o = new THREE.Object3D();
    o.position.set(...target);
    return o;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return (
    <>
      <primitive object={tgt} />
      {L.filter((l) => l.type === "AREA" || l.type === "SPOT" || l.type === "POINT").map((l) => (
        <spotLight
          key={l.name}
          position={l.pos}
          target={tgt}
          intensity={l.energy * k}
          color={new THREE.Color(l.color[0], l.color[1], l.color[2])}
          angle={1.0}
          penumbra={1}
          decay={2}
          castShadow={l.name === shadowName}
          shadow-mapSize-width={shadowSize}
          shadow-mapSize-height={shadowSize}
          shadow-bias={-0.0002}
          shadow-normalBias={0.002}
          shadow-radius={6}
        />
      ))}
    </>
  );
};

/* tiny GLSL value-noise used by material patches */
const NOISE = /* glsl */ `
float h3(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7))) * 43758.5453); }
float vn3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
  return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm3(vec3 p){ return vn3(p)*0.5 + vn3(p*2.03)*0.25 + vn3(p*4.01)*0.15 + vn3(p*8.1)*0.1; }`;

/** colour = mix(c0, c1, noise(objectPos*scale)), optional roughness variation */
const noisy = (c0: string, c1: string, scale: number, lo = 0.3, hi = 0.7) => (sh: THREE.WebGLProgramParametersWithUniforms) => {
  sh.uniforms.c0 = { value: new THREE.Color(c0) };
  sh.uniforms.c1 = { value: new THREE.Color(c1) };
  sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vOP;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvOP = position;");
  sh.fragmentShader = sh.fragmentShader
    .replace("#include <common>", `#include <common>\nvarying vec3 vOP; uniform vec3 c0; uniform vec3 c1;${NOISE}`)
    .replace("#include <color_fragment>", `#include <color_fragment>\n diffuseColor.rgb = mix(c0, c1, smoothstep(${lo.toFixed(3)}, ${hi.toFixed(3)}, fbm3(vOP * ${scale.toFixed(3)})));`);
};
/** wood grain along object x */
const woodGrain = (c0: string, c1: string, sx: number, sy: number) => (sh: THREE.WebGLProgramParametersWithUniforms) => {
  sh.uniforms.c0 = { value: new THREE.Color(c0) };
  sh.uniforms.c1 = { value: new THREE.Color(c1) };
  sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vOP;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvOP = position;");
  sh.fragmentShader = sh.fragmentShader
    .replace("#include <common>", `#include <common>\nvarying vec3 vOP; uniform vec3 c0; uniform vec3 c1;${NOISE}`)
    .replace(
      "#include <color_fragment>",
      `#include <color_fragment>
       vec3 q = vec3(vOP.x * ${sx.toFixed(3)}, vOP.y * ${sy.toFixed(3)}, vOP.z * ${sy.toFixed(3)});
       float g = fbm3(q) * 6.0; g = fract(g); g = smoothstep(0.0, 0.5, g) * smoothstep(1.0, 0.5, g);
       diffuseColor.rgb = mix(c0, c1, g * 0.8 + 0.2 * vn3(q * 3.0));`,
    );
};

const BRASS: MatSpec = { color: "#c99a4e", metalness: 1, roughness: 0.3, patch: noisy("#8a6428", "#d8a95a", 40, 0.3, 0.65) };
const BRASS_DARK: MatSpec = { color: "#8c6a34", metalness: 1, roughness: 0.4, patch: noisy("#5e4420", "#9c7740", 40, 0.3, 0.65) };

/* ======================================================================= S4 the ship (1 u = 1 m) */
const SHIP_FILES = ["k3d/ship.glb", "k3d/cam_ship.json", ...SMOKE_FILES];
const HIT_T = 14.1 - 11.885;
const hullPatch = (sh: THREE.WebGLProgramParametersWithUniforms) => {
  sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vOP;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvOP = position;");
  sh.fragmentShader = sh.fragmentShader
    .replace("#include <common>", `#include <common>\nvarying vec3 vOP;${NOISE}`)
    .replace(
      "#include <color_fragment>",
      `#include <color_fragment>
       float z = vOP.y;
       vec3 red = vec3(0.16, 0.025, 0.018), blk = vec3(0.014, 0.014, 0.015), wht = vec3(0.6, 0.58, 0.53);
       vec3 c = z < 4.9 ? red : blk;
       if (z > 8.65 && z < 8.85) c = wht;
       float r = smoothstep(0.62, 0.8, fbm3(vOP * vec3(1.2, 0.1, 1.2)));
       c = mix(c, vec3(0.09, 0.04, 0.02), r * 0.5);
       diffuseColor.rgb = c;`,
    );
};
const SHIP_MATS: Record<string, MatSpec> = {
  HullPaint: { color: "#ffffff", roughness: 0.45, patch: hullPatch },
  Deck: { color: "#8a7a62", roughness: 0.85, patch: woodGrain("#5e5040", "#8a7860", 0.6, 6) },
  Spar: { color: "#5a4632", roughness: 0.7, patch: woodGrain("#3e2e20", "#6a523a", 0.4, 8) },
  ShipWhite: { color: "#c4bfb2", roughness: 0.5 },
  FunnelRed: { color: "#9c2a1c", roughness: 0.45 },
  ShipBlack: { color: "#1a1a1a", roughness: 0.5 },
  Rigging: { color: "#2a241c", roughness: 0.8 },
  FurledSail: { color: "#ada38f", roughness: 0.95 },
  Porthole: { color: "#1a1c20", roughness: 0.1, metalness: 0.5 },
  Lifeboat: { color: "#bdb7aa", roughness: 0.6 },
};
/** Krakatau column on the horizon: placed at half distance with half size (same angle) so it sits inside the sky dome */
const farColumn = (t: number): Puff[] => {
  const S = 0.5;
  const cx = (64000 * Math.cos((30 * Math.PI) / 180) - 150) * S, cy = (64000 * Math.sin((30 * Math.PI) / 180) - 150) * S;
  const out: Puff[] = [];
  for (let i = 0; i < 40; i++) {
    const u = i / 39;
    const s = 4100 + i * 7;
    out.push({
      p: [cx + (rnd(s) - 0.5) * 2200 * S, (400 + u * 21000) * S + (rnd(s + 1) - 0.5) * 800 * S, -cy + (rnd(s + 2) - 0.5) * 2200 * S],
      r: (2400 + u * 3600 + (rnd(s + 3) - 0.5) * 900) * S * (1 + t * 0.01),
      rot: rnd(s + 4) * 6.28 + t * 0.01,
      cell: Math.floor(rnd(s + 5) * 8),
      a: 0.85,
      dark: 0.35 * (1 - u),
    });
  }
  for (let i = 0; i < 18; i++) {
    const a = (i / 18) * Math.PI * 2;
    const s = 4500 + i * 7;
    const rr = (4000 + rnd(s) * 5000) * S;
    out.push({
      p: [cx + Math.cos(a) * rr, (24000 + (rnd(s + 1) - 0.5) * 2500) * S, -cy + Math.sin(a) * rr],
      r: (5200 + rnd(s + 2) * 1500) * S * (1 + t * 0.012),
      rot: rnd(s + 3) * 6.28,
      cell: Math.floor(rnd(s + 4) * 8),
      a: 0.85,
      dark: 0.1,
    });
  }
  return out;
};
/** ship root position (Blender keys: heading 200 deg, 0.25 m per frame) in three coords */
const shipPos = (t: number): V3 => {
  const f = t * 24 + 1, a = (200 * Math.PI) / 180;
  return [Math.cos(a) * f * 0.25, 0, -Math.sin(a) * f * 0.25];
};
/** Blender camera, aimed a bit more at the ship so the hull is not cut and the far column sits over open sea */
export const shipCam = (t: number): Cam => {
  const c = blenderCam("ship", t);
  const sp = shipPos(t);
  const look: V3 = [c.look[0] + (sp[0] + 10 - c.look[0]) * 0.12, c.look[1], c.look[2] + (sp[2] - c.look[2]) * 0.12];
  return { ...c, look };
};
export const Ship: React.FC = () => {
  const ok = usePreload(SHIP_FILES);
  const t = useT();
  if (!ok) return null;
  const cam = shipCam(t);
  const L = camData("ship").lights[0];
  const sun = new THREE.Vector3(...L.dir).multiplyScalar(-1).normalize();
  return (
    <Stage exposure={0.62}>
      <CameraRig cam={cam} near={0.5} far={200000} />
      <SkySea t={t + 12} sun={sun} size={1.6} distortion={3.0} glint={0.12} waterColor="#0b2c38" turbidity={1.8} rayleigh={1.6} sunIntensity={3.2} shadow={{ size: 80, center: [0, 0, 0], res: 2048 }} />
      <group userData={{ noReflect: true }}>
        <Model file="k3d/ship.glb" t={t} mats={SHIP_MATS} hide={["CamTarget"]} />
      </group>
      <group userData={{ noReflect: true }}>
      <Smoke puffs={farColumn(t)} camPos={cam.pos} look={{ sun, albedo: "#a19c95", albedoDark: "#4a4540", ambient: "#6a6e74", lightK: 5, hazeColor: "#9aa6b0", hazeDist: 40000, hazeMax: 0.1 }} />
      </group>
    </Stage>
  );
};
export const SHIP_HIT = HIT_T;

/* ======================================================================= S5 the gauge (1 u = 1 m) */
const GAUGE_FILES = ["k3d/gauge.glb", "k3d/cam_gauge.json"];
const GAUGE_MATS: Record<string, MatSpec> = {
  Brass: BRASS,
  BrassDark: BRASS_DARK,
  Brick: { color: "#5a2a1c", roughness: 0.9, vary: 0.35, patch: noisy("#3a1a10", "#6e3524", 60, 0.25, 0.75) },
  Mortar: { color: "#3a362e", roughness: 0.95, envMapIntensity: 0.1 },
  Iron: { color: "#2a2825", roughness: 0.6, metalness: 0.6, patch: noisy("#1e1c1a", "#4a2e1c", 25, 0.55, 0.85) },
  BluedSteel: { color: "#0f1420", roughness: 0.25, metalness: 0.9 },
  Glass: { color: "#ffffff", roughness: 0.04, metalness: 0, transparent: true, opacity: 0.08, envMapIntensity: 0.6, depthWrite: false },
  Dial: { color: "#ffffff", roughness: 0.45 },
};
export const Gauge: React.FC = () => {
  const ok = usePreload(GAUGE_FILES);
  const t = useT();
  if (!ok) return null;
  return (
    <Stage exposure={0.9} ao={1}>
      <Room bg="#0a0806" env={0.25} />
      <CameraRig cam={blenderCam("gauge", t)} near={0.02} far={50} />
      <AreaRig name="gauge" target={[0, 0, 0]} k={0.35} />
      <ambientLight intensity={0.06} color="#ffe8cc" />
      <Model file="k3d/gauge.glb" t={t} mats={GAUGE_MATS} hide={["CamTarget"]} />
    </Stage>
  );
};

/* ======================================================================= S7b the barograph (1 u = 1 m) */
const BARO_FILES = ["k3d/barograph.glb", "k3d/cam_barograph.json"];
const DR = 0.045, DH = 0.09, SPIKE_U = 0.62;
const trace = (u: number) => {
  const d = u - SPIKE_U;
  return 0.45 + 0.04 * Math.sin(u * 9) + 0.015 * Math.sin(u * 37) + 0.32 * Math.exp(-((d / 0.004) ** 2)) - 0.18 * Math.exp(-(((d - 0.009) / 0.005) ** 2)) + 0.06 * Math.exp(-(((d - 0.02) / 0.006) ** 2));
};
const U0 = SPIKE_U - 0.08, U1 = SPIKE_U + 0.03;
let _ink: { geo: THREE.TubeGeometry; n: number } | null = null;
const inkTube = () => {
  if (_ink) return _ink;
  const NS = 1400;
  const pts: THREE.Vector3[] = [];
  for (let i = 0; i <= NS; i++) {
    const u = U0 - 0.45 + ((U1 - U0 + 0.45) * i) / NS;
    const a = u * Math.PI * 2;
    const r = DR + 0.0004;
    // Blender drum-local (x, y, z) -> three (x, z, -y)
    pts.push(new THREE.Vector3(r * Math.cos(a), 0.002 + DH * (0.08 + 0.84 * trace(u)) - DH / 2, -r * Math.sin(a)));
  }
  const curve = new THREE.CatmullRomCurve3(pts);
  const geo = new THREE.TubeGeometry(curve, NS * 2, 0.00035, 6, false);
  _ink = { geo, n: geo.index!.count };
  return _ink;
};
const BARO_MATS: Record<string, MatSpec> = {
  Brass: BRASS,
  BrassDark: BRASS_DARK,
  Mahogany: { color: "#4a200f", roughness: 0.45, clearcoat: 0.3, clearcoatRoughness: 0.3, patch: woodGrain("#2a0f06", "#4e2210", 2, 40) },
  Table: { color: "#241e19", roughness: 0.75, envMapIntensity: 0.08, patch: noisy("#1c1714", "#2a231d", 30, 0.3, 0.7) },
  Chart: { color: "#ffffff", roughness: 0.7 },
  Ink: { color: "#3a1050", roughness: 0.2, metalness: 0.5 },
};
const inkMat = new THREE.MeshStandardMaterial({ color: "#2a0848", roughness: 0.4 });
export const Baro: React.FC = () => {
  const ok = usePreload(BARO_FILES);
  const t = useT();
  if (!ok) return null;
  const k = Math.min(1, Math.max(0, (t * 24) / 61));
  const u = U0 + (U1 - U0) * k;
  const ink = inkTube();
  const frac = (u - (U0 - 0.45)) / (U1 - U0 + 0.45);
  return (
    <Stage exposure={1.0} ao={1}>
      <Room bg="#0d0b09" env={0.18} />
      <CameraRig cam={blenderCam("barograph", t)} near={0.01} far={20} />
      <AreaRig name="barograph" target={[-0.06, 0.045, 0]} k={0.16} />
      <ambientLight intensity={0.05} color="#ffe8cc" />
      <Model
        file="k3d/barograph.glb"
        t={t}
        mats={BARO_MATS}
        hide={["CamTarget", "Ink"]}
        onReady={(s) => {
          const drum = s.getObjectByName("Drum");
          if (!drum) return;
          let m = drum.getObjectByName("InkTube") as THREE.Mesh | undefined;
          if (!m) {
            m = new THREE.Mesh(ink.geo, inkMat);
            m.name = "InkTube";
            // undo the drum mesh's own scale, if any
            drum.add(m);
          }
          m.geometry.setDrawRange(0, Math.floor((ink.n * frac) / 3) * 3);
        }}
      />
    </Stage>
  );
};

/* ======================================================================= S8 tsunami at Anjer (1 u = 1 m) */
const TSU_FILES = ["k3d/tsunami.glb", "k3d/cam_tsunami.json", ...["WX", "WY", "WG", "TURB", "TURB2"].map((k) => `k3d/tsu_${k}.bin`)];
const TSU_T0 = 44.353, TSU_HIT = 50.0;
const frontY = (t: number) => (t < TSU_HIT ? 3200 * Math.pow(Math.max(0, (TSU_HIT - t) / 3.6), 1.6) : -62 * (1 - Math.exp(-(t - TSU_HIT) / 1.4)));
const TSU_NX = 300, TSU_NY = 429;
type TsuWater = { geo: THREE.BufferGeometry; foam: THREE.BufferAttribute; mud: THREE.BufferAttribute };
let _tsu: TsuWater | null = null;
const tsuWater = (): TsuWater => {
  if (_tsu) return _tsu;
  const WX = bin("k3d/tsu_WX.bin"), WY = bin("k3d/tsu_WY.bin");
  const N = TSU_NX * TSU_NY;
  const pos = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) {
    pos[i * 3] = WX[i];
    pos[i * 3 + 2] = -WY[i];
  }
  const idx: number[] = [];
  for (let j = 0; j < TSU_NY - 1; j++)
    for (let i = 0; i < TSU_NX - 1; i++) {
      const a = j * TSU_NX + i, b = a + 1, c = a + TSU_NX + 1, d = a + TSU_NX;
      idx.push(a, b, c, a, c, d); // CCW seen from above (normal +y)
    }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const foam = new THREE.BufferAttribute(new Float32Array(N), 1);
  const mud = new THREE.BufferAttribute(new Float32Array(N), 1);
  geo.setAttribute("foam", foam);
  geo.setAttribute("mud", mud);
  geo.setIndex(idx);
  _tsu = { geo, foam, mud };
  return _tsu;
};
/** port of the Blender WATER_CODE water_state(t) (t absolute seconds) */
const updateTsu = (w: TsuWater, t: number) => {
  const WX = bin("k3d/tsu_WX.bin"), WY = bin("k3d/tsu_WY.bin"), WG = bin("k3d/tsu_WG.bin"), T1 = bin("k3d/tsu_TURB.bin"), T2 = bin("k3d/tsu_TURB2.bin");
  const pos = w.geo.attributes.position.array as Float32Array;
  const fo = w.foam.array as Float32Array, mu = w.mud.array as Float32Array;
  const yf = frontY(t);
  const dd = Math.min(1, Math.max(0, (t - 44.35) / 2.8));
  const dsm = dd * dd * (3 - 2 * dd);
  for (let i = 0; i < WX.length; i++) {
    const x = WX[i], y = WY[i], g = WG[i];
    const yp = Math.max(y, 0);
    const draw = -4 * dsm * Math.exp(-yp / 500);
    const swell = 0.18 * Math.sin(y / 9 - t * 1.7 + x / 40) + 0.1 * Math.sin(y / 4.3 - t * 2.3 - x / 23);
    let ahead = draw + swell;
    const H = 11 * Math.min(1, Math.max(0.35, 1 - yp / 4200));
    const ww = 3 + yp / 120;
    const s = 1 / (1 + Math.exp(-Math.min(60, Math.max(-60, (y - yf) / ww))));
    const hump = 3.5 * Math.exp(-(((y - (yf + 2.5 * ww)) / (3 * ww)) ** 2));
    const turb = T1[i] * 0.9 + T2[i] * 0.45;
    let behind = H + hump + turb * (0.4 + 0.6 * s);
    const land = y < 0;
    if (land) {
      const depth = Math.max(7 * (1 - -y / 75), 0.3) * Math.min(1, Math.max(0.3, (y - yf) / 25 + 0.3));
      behind = Math.min(behind, g + depth * (1 + 0.08 * turb));
      ahead = g - 1.5;
    }
    let z = ahead * (1 - s) + behind * s;
    if (land && s < 0.5) z = Math.min(z, g - 0.3);
    pos[i * 3 + 1] = z;
    fo[i] = Math.min(1, Math.max(0, Math.exp(-(((y - yf) / (2 * ww)) ** 2)) * 1.1 + s * 0.18 * (0.5 + 0.5 * Math.tanh(1.5 * turb))));
    mu[i] = Math.min(1, Math.max(0, s * 1.2 - 0.1 + (land ? 0.25 : 0)));
  }
  w.geo.attributes.position.needsUpdate = true;
  w.foam.needsUpdate = true;
  w.mud.needsUpdate = true;
  w.geo.computeVertexNormals();
  w.geo.computeBoundingSphere();
};
let _tsuMat: THREE.MeshPhysicalMaterial | null = null;
const tsuMat = () => {
  if (_tsuMat) return _tsuMat;
  const nm = waterNormals();
  const m = new THREE.MeshPhysicalMaterial({ color: "#ffffff", roughness: 0.14, metalness: 0, normalMap: nm, normalScale: new THREE.Vector2(0.3, 0.3), envMapIntensity: 1.0 });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = { value: 0 };
    m.userData.sh = sh;
    sh.vertexShader = sh.vertexShader
      .replace("#include <common>", "#include <common>\nattribute float foam; attribute float mud; varying float vFoam; varying float vMud; varying vec3 vWP;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvFoam = foam; vMud = mud; vWP = (modelMatrix * vec4(position, 1.0)).xyz;")
      .replace("#include <uv_vertex>", "#include <uv_vertex>\n#ifdef USE_NORMALMAP\nvNormalMapUv = (modelMatrix * vec4(position, 1.0)).xz / 9.0;\n#endif");
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", `#include <common>\nvarying float vFoam; varying float vMud; varying vec3 vWP; uniform float uTime;${NOISE}`)
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>
         vec3 wc = mix(vec3(0.008, 0.022, 0.024), vec3(0.035, 0.03, 0.021), vMud);
         float n = fbm3(vec3(vWP.xz * 0.09, uTime * 0.25).xzy);
         float f = smoothstep(0.45, 0.66, vFoam * n) * 0.8;
         // muddy, broken foam: dull grey-brown, never white
         diffuseColor.rgb = mix(wc, vec3(0.1, 0.092, 0.075), f);`,
      )
      .replace("#include <roughnessmap_fragment>", "#include <roughnessmap_fragment>\n roughnessFactor = mix(0.2, 0.55, max(smoothstep(0.45, 0.66, vFoam), vMud * 0.25));");
  };
  _tsuMat = m;
  return m;
};
const shorePatch = (sh: THREE.WebGLProgramParametersWithUniforms) => {
  sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWP2;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvWP2 = (modelMatrix * vec4(position, 1.0)).xyz;");
  sh.fragmentShader = sh.fragmentShader
    .replace("#include <common>", `#include <common>\nvarying vec3 vWP2;${NOISE}`)
    .replace(
      "#include <color_fragment>",
      `#include <color_fragment>
       float h = vWP2.y;
       vec3 wet = vec3(0.1, 0.085, 0.06), sand = vec3(0.2, 0.17, 0.12), veg = vec3(0.022, 0.038, 0.014), grass = vec3(0.045, 0.06, 0.022);
       vec3 c = mix(wet, sand, smoothstep(-0.3, 0.4, h));
       vec3 v = mix(veg, grass, smoothstep(0.48, 0.56, fbm3(vWP2 * 0.035)));
       c = mix(c, v, smoothstep(0.7, 1.5, h + (fbm3(vWP2 * 0.3) - 0.5) * 0.8));
       c *= 0.7 + 0.5 * fbm3(vWP2 * 1.2);
       diffuseColor.rgb = c;`,
    );
};
const TSU_MATS: Record<string, MatSpec> = {
  Shore: { color: "#ffffff", roughness: 0.9, envMapIntensity: 0.3, patch: shorePatch },
  Planks: { color: "#5a4632", roughness: 0.85, patch: woodGrain("#3a2a1a", "#5e4a34", 0.5, 6) },
  Posts: { color: "#3e2e1e", roughness: 0.9, patch: woodGrain("#2a1e12", "#45341f", 0.5, 6) },
  Thatch: { color: "#6b5a3a", roughness: 0.95, patch: noisy("#4a3c24", "#7a6644", 6, 0.3, 0.7) },
  Whitewash: { color: "#a9a395", roughness: 0.85, patch: noisy("#8a8476", "#aea898", 2, 0.3, 0.7) },
  Frond: { color: "#33441c", roughness: 0.6, side: THREE.DoubleSide, patch: noisy("#26341a", "#4a5524", 1.5, 0.3, 0.7) },
  Trunk: { color: "#5a4a3a", roughness: 0.9, patch: noisy("#3e3228", "#6a5848", 3, 0.3, 0.7) },
  Coconut: { color: "#4a3e14", roughness: 0.5 },
  Gallery: { color: "#1a1a1a", roughness: 0.35, metalness: 0.8 },
  LHDark: { color: "#141414", roughness: 0.4, metalness: 0.6 },
  LanternGlass: { color: "#7a8278", roughness: 0.05 },
};
const TsuWaterMesh: React.FC<{ t: number }> = ({ t }) => {
  const w = tsuWater();
  const m = tsuMat();
  useLayoutEffect(() => {
    updateTsu(w, TSU_T0 + t);
    if (m.userData.sh) m.userData.sh.uniforms.uTime.value = t;
  });
  return <mesh geometry={w.geo} material={m} castShadow={false} receiveShadow frustumCulled={false} />;
};
export const Tsunami: React.FC = () => {
  const ok = usePreload(TSU_FILES);
  const t = useT();
  if (!ok) return null;
  const L = camData("tsunami").lights[0];
  const sun = new THREE.Vector3(...L.dir).multiplyScalar(-1).normalize();
  return (
    <Stage exposure={0.78}>
      <CameraRig cam={blenderCam("tsunami", t)} near={0.3} far={150000} />
      <SkySea t={t} sun={sun} water={false} dome={["#8a8173", "#4a443c"]} sunColor="#ffc78c" sunIntensity={2.0} ambient={0.5} ambientSky="#9c9184" ambientGround="#3a3226" envIntensity={0.6} shadow={{ size: 160, center: [-20, 0, 20], res: 2048 }} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.2, -105000]}>
        <planeGeometry args={[200000, 200000]} />
        <meshStandardMaterial color="#0b2226" roughness={0.18} envMapIntensity={0.5} />
      </mesh>
      <Model file="k3d/tsunami.glb" t={t} mats={TSU_MATS} hide={["CamTarget"]} />
      {process.env.REMOTION_NOWATER ? null : <TsuWaterMesh t={t} />}
    </Stage>
  );
};

/* ======================================================================= S10b red sky over an American town, Nov 1883 */
const RED_FILES = ["k3d/redsky.glb", "k3d/cam_redsky.json"];
const redDomeMat = () =>
  new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: { gain: { value: 1 } },
    vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0); gl_Position = p.xyww; }`,
    fragmentShader: `uniform float gain; varying vec3 vD;${NOISE}
      vec3 ramp(float e){
        vec3 c0 = vec3(0.9, 0.12, 0.02), c1 = vec3(0.55, 0.06, 0.03), c2 = vec3(0.12, 0.03, 0.04), c3 = vec3(0.02, 0.015, 0.03);
        if (e < 0.12) return mix(c0, c1, e / 0.12);
        if (e < 0.35) return mix(c1, c2, (e - 0.12) / 0.23);
        return mix(c2, c3, clamp((e - 0.35) / 0.65, 0.0, 1.0));
      }
      void main(){
        float e = max(vD.y, 0.0);
        float w = dot(vD, vec3(0.0, 0.0, -1.0));            // west = toward the afterglow (-z)
        float b = mix(0.25, 1.4, clamp((w + 0.5) / 1.5, 0.0, 1.0));
        vec3 c = ramp(e) * b;
        // stratiform streaks lit from below, low over the western horizon
        float n = fbm3(vec3(vD.x * 1.8, vD.y * 27.0, vD.z * 1.8) * 1.6 + 3.0);
        float cl = smoothstep(0.52, 0.66, n) * (1.0 - smoothstep(0.04, 0.3, e)) * step(0.0, vD.y);
        c = mix(c, vec3(1.4, 0.32, 0.06) * mix(0.4, 1.0, clamp(w, 0.0, 1.0)), cl);
        if (vD.y < 0.0) c = vec3(0.02, 0.012, 0.01);
        gl_FragColor = vec4(c * gain, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
const RedDome: React.FC<{ gain: number; env: number }> = ({ gain, env }) => {
  const { gl, scene } = useThree();
  const dome = useMemo(() => new THREE.Mesh(new THREE.SphereGeometry(2500, 64, 32), redDomeMat()), []);
  const envTex = useMemo(() => {
    const pm = new THREE.PMREMGenerator(gl);
    const sc = new THREE.Scene();
    const m = redDomeMat();
    m.uniforms.gain.value = gain;
    sc.add(new THREE.Mesh(new THREE.SphereGeometry(100, 64, 32), m));
    const rt = pm.fromScene(sc, 0.04);
    pm.dispose();
    return rt.texture;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gl]);
  useLayoutEffect(() => {
    (dome.material as THREE.ShaderMaterial).uniforms.gain.value = gain;
    scene.background = null;
    scene.environment = envTex;
    scene.environmentIntensity = env;
    scene.fog = null;
  });
  return <primitive object={dome} />;
};
const brickPatch = (sh: THREE.WebGLProgramParametersWithUniforms) => {
  sh.vertexShader = sh.vertexShader
    .replace("#include <common>", "#include <common>\nvarying vec3 vWPb; varying vec3 vWNb;")
    .replace("#include <begin_vertex>", "#include <begin_vertex>\nvWPb = (modelMatrix * vec4(position, 1.0)).xyz; vWNb = normalize(mat3(modelMatrix) * normal);");
  sh.fragmentShader = sh.fragmentShader
    .replace("#include <common>", `#include <common>\nvarying vec3 vWPb; varying vec3 vWNb;${NOISE}`)
    .replace(
      "#include <color_fragment>",
      `#include <color_fragment>
       float u = abs(vWNb.x) > 0.5 ? vWPb.z : vWPb.x;
       float row = floor(vWPb.y / 0.075);
       float uu = u / 0.23 + 0.5 * mod(row, 2.0);
       vec2 f = vec2(fract(uu), fract(vWPb.y / 0.075));
       float mortar = 1.0 - step(0.06, f.x) * step(f.x, 0.96) * step(0.12, f.y) * step(f.y, 0.9);
       float id = h3(vec3(floor(uu), row, 1.0));
       vec3 bc = mix(vec3(0.12, 0.04, 0.025), vec3(0.09, 0.035, 0.02), id) * (0.8 + 0.4 * vn3(vWPb * 9.0));
       diffuseColor.rgb = mix(bc, vec3(0.05, 0.045, 0.04), mortar);`,
    );
};
const cobblePatch = (sh: THREE.WebGLProgramParametersWithUniforms) => {
  sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWPc;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvWPc = (modelMatrix * vec4(position, 1.0)).xyz;");
  sh.fragmentShader = sh.fragmentShader
    .replace("#include <common>", `#include <common>\nvarying vec3 vWPc;${NOISE}
      float edge2(vec2 p){ vec2 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 g = vec2(float(x), float(y));
          vec2 o = vec2(h3(vec3(i + g, 3.0)), h3(vec3(i + g, 7.0)));
          float d = length(g + o - f); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
        return d2 - d1; }`)
    .replace(
      "#include <color_fragment>",
      `#include <color_fragment>
       float e = edge2(vec2(vWPc.x * 11.0, vWPc.z * 11.0 / 1.6));
       float k = smoothstep(0.0, 0.08, e);
       diffuseColor.rgb = mix(vec3(0.008, 0.007, 0.006), vec3(0.04, 0.037, 0.034) * (0.75 + 0.5 * vn3(vWPc * 3.0)) * (0.8 + 0.4 * h3(vec3(floor(vWPc.xz * vec2(11.0, 11.0 / 1.6)), 5.0))), k);`,
    )
    .replace("#include <roughnessmap_fragment>", "#include <roughnessmap_fragment>\n roughnessFactor = mix(0.9, 0.62, smoothstep(0.0, 0.08, edge2(vec2(vWPc.x * 11.0, vWPc.z * 11.0 / 1.6))));");
};
const RED_MATS: Record<string, MatSpec> = {
  FacadeBrick: { color: "#ffffff", roughness: 0.85, patch: brickPatch },
  Cobbles: { color: "#ffffff", roughness: 0.55, patch: cobblePatch },
  Trim: { color: "#55524a", roughness: 0.7 },
  Sidewalk: { color: "#3e3c38", roughness: 0.8, patch: noisy("#33312d", "#46433e", 4, 0.3, 0.7) },
  LampIron: { color: "#1c1c1c", roughness: 0.6, metalness: 0.6 },
  Nickel: { color: "#c4c4bc", roughness: 0.18, metalness: 1 },
  Brass: BRASS,
  EngineRed: { color: "#8e1a10", roughness: 0.3, clearcoat: 0.6, clearcoatRoughness: 0.2 },
  Hose: { color: "#58483a", roughness: 0.8 },
  Pole: { color: "#5e4224", roughness: 0.6 },
  Black: { color: "#1a1a1a", roughness: 0.5 },
  DarkWindow: { color: "#0e0e10", roughness: 0.08, envMapIntensity: 1.2 },
  LampGlass: { color: "#2a2014", roughness: 0.4, emissive: new THREE.Color(1.0, 0.42, 0.1), emissiveIntensity: 0.45 },
  LitWindow: { color: "#3a2a14", roughness: 0.5, emissive: new THREE.Color(1.0, 0.42, 0.12), emissiveIntensity: 0.55 },
};
export const RedSky: React.FC = () => {
  const ok = usePreload(RED_FILES);
  const t = useT();
  if (!ok) return null;
  const cd = camData("redsky");
  const cam = blenderCam("redsky", t);
  const sunL = cd.lights.find((l) => l.type === "SUN")!;
  const gas = cd.lights
    .filter((l) => l.type === "POINT")
    .sort((a, b) => new THREE.Vector3(...a.pos).distanceTo(new THREE.Vector3(...cam.pos)) - new THREE.Vector3(...b.pos).distanceTo(new THREE.Vector3(...cam.pos)))
    .slice(0, 6);
  const sp = new THREE.Vector3(...sunL.dir).multiplyScalar(-200);
  return (
    <Stage exposure={1.0}>
      <CameraRig cam={cam} near={0.1} far={3000} />
      <RedDome gain={0.55} env={0.5} />
      <directionalLight position={sp.toArray()} intensity={1.4} color={new THREE.Color(1.0, 0.25, 0.06)} castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-30} shadow-camera-right={30} shadow-camera-top={30} shadow-camera-bottom={-30} shadow-camera-near={1} shadow-camera-far={600} shadow-bias={-0.0004} />
      <hemisphereLight args={["#5a2418", "#120c0a", 0.35]} />
      {gas.map((l) => (
        <pointLight key={l.name} position={l.pos} intensity={l.energy * 0.09} color={new THREE.Color(l.color[0], l.color[1], l.color[2])} decay={2} distance={40} />
      ))}
      <Model file="k3d/redsky.glb" t={t} mats={RED_MATS} hide={["CamTarget"]} />
    </Stage>
  );
};

/* ======================================================================= S12 Pasauran observation post today (1 u = 1 m) */
const POST_FILES = ["k3d/post.glb", "k3d/cam_post.json", ...KRK_FILES(["today"]), ...SMOKE_FILES];
const POST_MATS: Record<string, MatSpec> = {
  Plaster: { color: "#ffffff", roughness: 0.9, envMapIntensity: 0.25, patch: noisy("#9a9c95", "#a5a79f", 6, 0.3, 0.7) },
  Desk: { color: "#5e3e22", roughness: 0.82, envMapIntensity: 0.3, patch: woodGrain("#3e2614", "#6a4628", 1.2, 18) },
  Floor: { color: "#5a5650", roughness: 0.8, envMapIntensity: 0.2 },
  Housing: { color: "#4a4e54", roughness: 0.45 },
  Steel: { color: "#b8b8bc", roughness: 0.3, metalness: 1 },
  WinFrame: { color: "#b8b8b0", roughness: 0.4 },
  Paper: { color: "#ffffff", roughness: 0.75 },
};
export const Post: React.FC = () => {
  const ok = usePreload(POST_FILES);
  const t = useT();
  if (!ok) return null;
  const cd = camData("post");
  const sunL = cd.lights.find((l) => l.type === "SUN")!;
  const sun = new THREE.Vector3(...sunL.dir).multiplyScalar(-1).normalize();
  const a = krk().places.anak;
  // Anak Krakatau ~40 km out of the window (Blender island scaled x10 there; here the real 10 m DEM units, x10)
  const AX = 3000, AZ = -40000;
  const top = krkHeight("today", a[0], a[1]) * 10;
  const steam: Puff[] = Array.from({ length: 14 }, (_, i) => {
    const u = i / 13;
    return {
      p: [AX + 30 + u * 900 + (rnd(i) - 0.5) * 120, top + 60 + u * 700, AZ - u * 200 + (rnd(i + 9) - 0.5) * 120],
      r: (110 + u * 260) * (1 + t * 0.01),
      rot: rnd(i + 20) * 6.28 + t * 0.02,
      cell: Math.floor(rnd(i + 30) * 8),
      a: 0.55 * (1 - 0.5 * u),
      dark: 0.05,
    };
  });
  const cam = blenderCam("post", t);
  return (
    <Stage exposure={0.85} ao={process.env.REMOTION_AO ? 1 : 0}>
      <CameraRig cam={cam} near={0.05} far={200000} />
      <SkySea t={t + 70} sun={sun} water={false} turbidity={1.4} rayleigh={2.2} ambient={0.25} envIntensity={0.25} sunIntensity={2.6} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -3, -60000]}>
        <planeGeometry args={[200000, 120000]} />
        <meshStandardMaterial color="#0e3a4c" roughness={0.45} metalness={0} envMapIntensity={0.55} />
      </mesh>
      <AreaRig name="post" target={[-0.1, 0.9, -1.2]} k={0.12} shadowName="Window" />
      <group position={[AX - a[0] * 10, -2, AZ - a[1] * 10]} scale={[10, 10, 10]}>
        <Terrain a="today" step={2} />
      </group>
      {process.env.REMOTION_NOSMOKE ? null : <Smoke puffs={steam} camPos={cam.pos} look={{ sun, albedo: "#b9b6b0", ambient: "#7a8088", lightK: 4, hazeColor: "#9fb3c4", hazeDist: 60000, hazeMax: 0.25 }} />}
      <Model
        file="k3d/post.glb"
        t={t}
        mats={POST_MATS}
        hide={["CamTarget", ...(process.env.REMOTION_HIDE ?? "").split(",").filter(Boolean)]}
        onReady={(s) => {
          // helicorder drum spins about its own axis (world x); the Blender keys tilted it instead
          const drum = s.getObjectByName("HeliDrum");
          if (drum) {
            const q0 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -Math.PI / 2);
            const spin = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), (-40 * Math.PI) / 180 * Math.min(1, (t * 24) / 179));
            drum.quaternion.copy(spin.multiply(q0));
            drum.updateMatrixWorld(true);
          }
          const scr = s.getObjectByName("ScreenFace") as THREE.Mesh | undefined;
          const m = scr?.material as THREE.MeshStandardMaterial | undefined;
          if (m?.emissiveMap) {
            m.emissiveMap.wrapS = THREE.RepeatWrapping;
            m.emissiveMap.offset.x = 0.25 * Math.min(1, (t * 24) / 179);
            m.emissiveIntensity = 1.0;
            m.emissiveMap.needsUpdate = m.emissiveMap.wrapS !== THREE.RepeatWrapping;
          }
        }}
      />
    </Stage>
  );
};

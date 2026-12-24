import React, { useMemo } from "react";
import * as THREE from "three";
import { Cam, CameraRig, Stage, V3, clamp01, lerp, rnd, smooth, useT } from "../core";
import { GROUND_Y, NOSE_X, MAIN_X, Plane, PlaneMats, usePlaneMats } from "../plane";
import { SkyDome, SkySpec, Sun, canvasTex, useSkyEnv } from "../util";
import { TreeLine } from "./airport";

/*
 * Former RCAF Station Gimli, Manitoba, 23 July 1983 ~20:38 CDT.
 * Runway frame (metres): landing direction (runway 32L, heading ~320) = -z, +x = right of the landing jet, y up.
 * Compass: -z = 320 deg, +x = 50 deg, +z = 140 deg, -x = 230 deg. North = (0.643, 0, -0.766), east = (0.766, 0, 0.643).
 * Lake Winnipeg lies ~3.5 km east. Sun low in the west-north-west (az ~295, el ~12): ahead-left of the landing jet.
 */
const deg = Math.PI / 180;
const SUN_AZ_REL = -25; // relative to the landing direction (negative = left)
export const SUN_GIMLI = new THREE.Vector3(Math.sin(SUN_AZ_REL * deg) * Math.cos(12 * deg), Math.sin(12 * deg), -Math.cos(SUN_AZ_REL * deg) * Math.cos(12 * deg));
export const SKY_EVE: SkySpec = { zen: "#22508f", hor: "#6890c2", warm: "#a8927a", hpow: 0.55 };
const EAST = new THREE.Vector3(0.766, 0, 0.643);
const NORTH = new THREE.Vector3(0.643, 0, -0.766);

export const RWY = { x: 0, z0: 1100, z1: -1000, w: 61 };
export const RAIL = { z0: 120, z1: -900 };
export const STOP_Z = -8; // where the nose came to rest
export const PLANE_X = 2.6; // lateral offset of the jet at rest (just right of the rail)

/* ------------------------------------------------------------------ ground: fields, grass, lake (canvas covers 10 km x 10 km centred on the runway) */
const GSIZE = 10000;
const fieldsTex = () =>
  canvasTex(
    4096,
    4096,
    (g) => {
      const S = 4096 / GSIZE; // px per metre
      const P = (x: number, z: number): [number, number] => [(x + GSIZE / 2) * S, (z + GSIZE / 2) * S];
      g.fillStyle = "#7f8f4f";
      g.fillRect(0, 0, 4096, 4096);
      // farmland grid aligned with the survey (north/east), quarter sections of 805 m
      g.save();
      g.translate(2048, 2048);
      g.rotate(Math.atan2(EAST.z, EAST.x)); // canvas +x -> east
      const crops = ["#a7a35f", "#9aa05a", "#7f9450", "#b9a865", "#8a8a52", "#c8b543", "#6f8848", "#a08d5c"];
      const q = 805 * S;
      for (let i = -8; i < 8; i++)
        for (let j = -8; j < 8; j++) {
          const h = rnd(i * 31.7 + j * 7.3 + 3);
          g.fillStyle = crops[Math.floor(h * crops.length)];
          g.fillRect(i * q, j * q, q, q);
          // drill rows
          g.strokeStyle = "rgba(60,64,40,0.10)";
          g.lineWidth = 1;
          const vert = rnd(i * 3.1 + j * 5.9) > 0.5;
          for (let r = 0; r < q; r += 5) {
            g.beginPath();
            if (vert) {
              g.moveTo(i * q + r, j * q);
              g.lineTo(i * q + r, j * q + q);
            } else {
              g.moveTo(i * q, j * q + r);
              g.lineTo(i * q + q, j * q + r);
            }
            g.stroke();
          }
        }
      // gravel section roads every mile, shelterbelts along some edges
      for (let i = -8; i <= 8; i += 2) {
        g.fillStyle = "#a69c86";
        g.fillRect(i * q - 4, -8 * q, 8, 16 * q);
        g.fillRect(-8 * q, i * q - 4, 16 * q, 8);
      }
      for (let i = -8; i < 8; i++)
        for (let j = -8; j < 8; j++) {
          if (rnd(i * 9.1 + j * 2.2) > 0.55) {
            g.fillStyle = "#33452b";
            g.fillRect(i * q, j * q + 6, q, 9);
          }
        }
      g.restore();
      // the airfield: mowed grass around the runways
      g.fillStyle = "#7a8d4c";
      const [ax, az] = P(-700, -1500);
      g.fillRect(ax, az, 1900 * S, 3200 * S);
      for (let k = 0; k < 90000; k++) {
        g.fillStyle = rnd(k) > 0.5 ? "rgba(60,72,36,0.25)" : "rgba(150,160,96,0.2)";
        g.fillRect(ax + rnd(k * 1.7) * 1900 * S, az + rnd(k * 2.3) * 3200 * S, 2, 2);
      }
      // town of Gimli and the lake to the east
      g.save();
      g.translate(2048, 2048);
      g.rotate(Math.atan2(EAST.z, EAST.x));
      g.fillStyle = "#6f7357";
      g.fillRect(2700 * S, -2400 * S, 700 * S, 3600 * S);
      for (let k = 0; k < 900; k++) {
        g.fillStyle = ["#8e8170", "#7b6d61", "#9a9488", "#5d6157"][k % 4];
        g.fillRect((2720 + rnd(k) * 660) * S, (-2380 + rnd(k * 3.3) * 3560) * S, 4, 4);
      }
      g.fillStyle = "#24476c";
      g.fillRect(3450 * S, -6000 * S, 4000 * S, 12000 * S);
      g.fillStyle = "#b1a67f";
      g.fillRect(3420 * S, -6000 * S, 30 * S, 12000 * S);
      g.restore();
    },
    [1, 1],
  );

/** fields + detail noise that fades with distance; receives shadows */
const useGroundMat = () =>
  useMemo(() => {
    const t = fieldsTex();
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    const m = new THREE.MeshStandardMaterial({ map: t, roughness: 1 });
    m.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWp;").replace("#include <worldpos_vertex>", "#include <worldpos_vertex>\nvWp = (modelMatrix * vec4(transformed, 1.0)).xyz;");
      s.fragmentShader = s.fragmentShader
        .replace(
          "#include <common>",
          `#include <common>
varying vec3 vWp;
float gh(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float gn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(gh(i), gh(i+vec2(1,0)), f.x), mix(gh(i+vec2(0,1)), gh(i+vec2(1,1)), f.x), f.y); }`,
        )
        .replace(
          "#include <map_fragment>",
          `#include <map_fragment>
float dcam = length(vWp - cameraPosition);
float fd = clamp(1.0 - dcam / 900.0, 0.0, 1.0);
float nn = gn(vWp.xz * 0.05) * 0.6 + gn(vWp.xz * 0.013) * 0.4;
diffuseColor.rgb *= mix(1.0, 0.9 + 0.2 * nn, fd);`,
        );
    };
    return m;
  }, []);

/* ------------------------------------------------------------------ runways */
const runwayTex = (lenRep: number) =>
  canvasTex(
    512,
    1024,
    (g) => {
      // weathered RCAF concrete: slabs 7.6 m wide x 7.6 m long, tar-filled joints, patches
      g.fillStyle = "#9c998f";
      g.fillRect(0, 0, 512, 1024);
      for (let j = 0; j < 8; j++)
        for (let i = 0; i < 4; i++) {
          const v = 0.9 + 0.14 * rnd(i * 13.1 + j * 5.7);
          g.fillStyle = `rgb(${Math.round(156 * v)},${Math.round(153 * v)},${Math.round(143 * v)})`;
          g.fillRect(i * 128, j * 128, 128, 128);
        }
      for (let k = 0; k < 24000; k++) {
        g.fillStyle = rnd(k) > 0.5 ? "rgba(70,68,62,0.18)" : "rgba(200,198,188,0.12)";
        g.fillRect(rnd(k * 1.7) * 512, rnd(k * 2.9) * 1024, 1 + rnd(k) * 2, 1 + rnd(k * 3) * 2);
      }
      g.fillStyle = "rgba(48,46,42,0.45)";
      for (let i = 0; i <= 4; i++) g.fillRect(i * 128 - 1, 0, 2, 1024);
      for (let j = 0; j <= 8; j++) g.fillRect(0, j * 128 - 1, 512, 2);
      g.strokeStyle = "rgba(40,38,34,0.45)";
      for (let k = 0; k < 30; k++) {
        g.beginPath();
        let x = rnd(k * 7.7) * 512, y = rnd(k * 5.3) * 1024;
        g.moveTo(x, y);
        for (let s = 0; s < 6; s++) {
          x += (rnd(k * 11 + s) - 0.5) * 50;
          y += (rnd(k * 17 + s) - 0.5) * 50;
          g.lineTo(x, y);
        }
        g.stroke();
      }
    },
    [1, lenRep],
  );

const Runways: React.FC = () => {
  const m = useMemo(() => {
    const len = RWY.z0 - RWY.z1;
    const t = runwayTex(len / 60);
    t.repeat.set(RWY.w / 30, len / 60);
    const main = new THREE.MeshStandardMaterial({ map: t, roughness: 0.95 });
    const t2 = runwayTex(1);
    t2.repeat.set(1.5, 40);
    const twy = new THREE.MeshStandardMaterial({ map: t2, roughness: 0.95 });
    const paint = new THREE.MeshStandardMaterial({ color: "#d8d3c2", roughness: 0.9 });
    const yellow = new THREE.MeshStandardMaterial({ color: "#d1a52b", roughness: 0.9 });
    return { main, twy, paint, yellow };
  }, []);
  const len = RWY.z0 - RWY.z1;
  return (
    <group>
      {/* 32L */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[RWY.x, 0.05, (RWY.z0 + RWY.z1) / 2]} material={m.main} receiveShadow>
        <planeGeometry args={[RWY.w, len, 4, 64]} />
      </mesh>
      {/* 32R, parallel, 300 m to the right */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[300, 0.05, (RWY.z0 + RWY.z1) / 2 - 150]} material={m.main} receiveShadow>
        <planeGeometry args={[RWY.w, len, 4, 64]} />
      </mesh>
      {/* connecting taxiways */}
      {[600, -150, -800].map((z) => (
        <mesh key={z} rotation={[-Math.PI / 2, 0, Math.PI / 2]} position={[150, 0.04, z]} material={m.twy} receiveShadow>
          <planeGeometry args={[23, 300]} />
        </mesh>
      ))}
      {/* faded threshold bars and a drag-strip start line */}
      {Array.from({ length: 8 }, (_, i) => (
        <mesh key={i} rotation={[-Math.PI / 2, 0, 0]} position={[-24 + i * 6.8 + (i > 3 ? 1.2 : 0), 0.08, RWY.z0 - 25]} material={m.paint}>
          <planeGeometry args={[1.8, 30]} />
        </mesh>
      ))}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.08, -330]} material={m.paint}>
        <planeGeometry args={[RWY.w - 6, 0.5]} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} rotation={[-Math.PI / 2, 0, 0]} position={[s * 6, 0.08, -330 - 200]} material={m.yellow}>
          <planeGeometry args={[0.2, 400]} />
        </mesh>
      ))}
    </group>
  );
};

/** steel W-beam guardrail down the centre of the drag strip */
const Guardrail: React.FC = () => {
  const { posts, rail } = useMemo(() => {
    const n = Math.floor((RAIL.z0 - RAIL.z1) / 2);
    const geo = new THREE.BoxGeometry(0.15, 0.75, 0.15);
    const mat = new THREE.MeshStandardMaterial({ color: "#8d9296", metalness: 0.6, roughness: 0.45 });
    const posts = new THREE.InstancedMesh(geo, mat, n);
    const o = new THREE.Object3D();
    for (let i = 0; i < n; i++) {
      o.position.set(0, 0.375, RAIL.z0 - i * 2);
      o.updateMatrix();
      posts.setMatrixAt(i, o.matrix);
    }
    posts.castShadow = true;
    const railMat = new THREE.MeshStandardMaterial({ color: "#b3b8bc", metalness: 0.75, roughness: 0.32 });
    const rail = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.32, RAIL.z0 - RAIL.z1), railMat);
    rail.position.set(0, 0.6, (RAIL.z0 + RAIL.z1) / 2);
    rail.castShadow = true;
    return { posts, rail };
  }, []);
  return (
    <>
      <primitive object={posts} />
      <primitive object={rail} />
    </>
  );
};

/* ------------------------------------------------------------------ people, cars, campers (1983 drag-race family day) */
const PALETTE = ["#b8432f", "#2f5d8a", "#d9b03a", "#3f6b3a", "#7a3e6c", "#c46a2a", "#5c6670", "#e0d6c0", "#8e2f2f", "#2a3d58"];
const personGeo = () => {
  const parts: THREE.BufferGeometry[] = [];
  const add = (g: THREE.BufferGeometry, x: number, y: number, z: number, rx = 0, rz = 0) => {
    g.rotateX(rx);
    g.rotateZ(rz);
    g.translate(x, y, z);
    parts.push(g);
  };
  return { parts, add };
};
type Shirt = "top" | "legs" | "skin" | "hair";
/** one person = 4 instanced meshes (shirt, trousers, skin, hair) */
const buildPerson = () => {
  const geos: Record<Shirt, THREE.BufferGeometry[]> = { top: [], legs: [], skin: [], hair: [] };
  const P = (kind: Shirt, g: THREE.BufferGeometry, x: number, y: number, z: number, rx = 0, rz = 0) => {
    g.rotateX(rx);
    g.rotateZ(rz);
    g.translate(x, y, z);
    geos[kind].push(g);
  };
  // legs
  P("legs", new THREE.CylinderGeometry(0.075, 0.06, 0.86, 10), 0.1, 0.45, 0);
  P("legs", new THREE.CylinderGeometry(0.075, 0.06, 0.86, 10), -0.1, 0.45, 0);
  P("legs", new THREE.BoxGeometry(0.36, 0.16, 0.22), 0, 0.92, 0);
  // torso
  P("top", new THREE.CylinderGeometry(0.19, 0.16, 0.58, 12), 0, 1.25, 0);
  P("top", new THREE.SphereGeometry(0.2, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), 0, 1.5, 0);
  // arms
  P("top", new THREE.CylinderGeometry(0.06, 0.055, 0.32, 8), 0.25, 1.36, 0, 0, 0.12);
  P("top", new THREE.CylinderGeometry(0.06, 0.055, 0.32, 8), -0.25, 1.36, 0, 0, -0.12);
  P("skin", new THREE.CylinderGeometry(0.045, 0.04, 0.3, 8), 0.28, 1.06, 0, 0, 0.06);
  P("skin", new THREE.CylinderGeometry(0.045, 0.04, 0.3, 8), -0.28, 1.06, 0, 0, -0.06);
  // neck + head
  P("skin", new THREE.CylinderGeometry(0.05, 0.055, 0.1, 8), 0, 1.6, 0);
  P("skin", new THREE.SphereGeometry(0.11, 14, 10), 0, 1.72, 0.01);
  P("hair", new THREE.SphereGeometry(0.115, 14, 8, 0, Math.PI * 2, 0, Math.PI * 0.55), 0, 1.74, -0.01);
  const out = {} as Record<Shirt, THREE.BufferGeometry>;
  (Object.keys(geos) as Shirt[]).forEach((k) => {
    out[k] = mergeAll(geos[k]);
  });
  return out;
};
const mergeAll = (gs: THREE.BufferGeometry[]) => {
  const pos: number[] = [], nor: number[] = [], idx: number[] = [];
  let off = 0;
  for (const g0 of gs) {
    const g = g0.index ? g0 : g0;
    const p = g.getAttribute("position"), n = g.getAttribute("normal");
    for (let i = 0; i < p.count; i++) {
      pos.push(p.getX(i), p.getY(i), p.getZ(i));
      nor.push(n.getX(i), n.getY(i), n.getZ(i));
    }
    const ix = g.getIndex()!.array;
    for (let i = 0; i < ix.length; i++) idx.push(ix[i] + off);
    off += p.count;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  g.setIndex(idx);
  return g;
};
void personGeo;

type Spot = { x: number; z: number; rot: number; seed: number };
const Crowd: React.FC<{ spots: Spot[]; t: number; flee?: number; move?: (s: Spot, i: number, t: number) => [number, number, number] | null }> = ({ spots, t, flee = 0, move }) => {
  const meshes = useMemo(() => {
    const g = buildPerson();
    const mk = (geo: THREE.BufferGeometry, color?: string) => {
      const m = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ color: color ?? "#ffffff", roughness: 0.85 }), spots.length);
      m.castShadow = true;
      return m;
    };
    const top = mk(g.top), legs = mk(g.legs), skin = mk(g.skin), hair = mk(g.hair);
    const c = new THREE.Color();
    spots.forEach((s, i) => {
      top.setColorAt(i, c.set(PALETTE[Math.floor(rnd(s.seed) * PALETTE.length)]));
      legs.setColorAt(i, c.set(["#2d3b55", "#3b4a63", "#6b5a3e", "#24262a", "#4a5560"][Math.floor(rnd(s.seed * 2.3) * 5)]));
      skin.setColorAt(i, c.set(["#c99a78", "#b58663", "#e0b394", "#8d5f43"][Math.floor(rnd(s.seed * 3.1) * 4)]));
      hair.setColorAt(i, c.set(["#2b2016", "#5a3b22", "#8b6a3c", "#1d1b1a", "#a08a6a"][Math.floor(rnd(s.seed * 4.7) * 5)]));
    });
    return { top, legs, skin, hair };
  }, [spots]);
  const o = useMemo(() => new THREE.Object3D(), []);
  spots.forEach((s, i) => {
    const sway = Math.sin(t * 1.3 + s.seed * 6) * 0.04;
    const run = flee * (0.5 + rnd(s.seed * 5.5));
    const mv = move ? move(s, i, t) : null;
    if (mv) {
      o.position.set(mv[0], Math.abs(Math.sin(t * 7 + s.seed)) * 0.04, mv[1]);
      o.rotation.set(0, mv[2], 0);
    } else if (move) {
      o.position.set(0, -50, 0);
    } else {
      o.position.set(s.x - run * Math.sin(s.rot) * 6, 0, s.z - run * Math.cos(s.rot) * 6);
      o.rotation.set(0, s.rot + sway, 0);
    }
    const sc = 0.9 + 0.2 * rnd(s.seed * 7.7) - (rnd(s.seed * 8.8) > 0.85 ? 0.35 : 0); // some children
    o.scale.setScalar(sc);
    o.updateMatrix();
    for (const m of Object.values(meshes)) m.setMatrixAt(i, o.matrix);
  });
  for (const m of Object.values(meshes)) m.instanceMatrix.needsUpdate = true;
  return (
    <>
      {Object.values(meshes).map((m, i) => (
        <primitive key={i} object={m} />
      ))}
    </>
  );
};

/** 1980s cars, pickups and camper trailers: side profiles extruded with a soft bevel */
const ext = (pts: [number, number][], w: number, bevel = 0.04) => {
  const sh = new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y)));
  const g = new THREE.ExtrudeGeometry(sh, { depth: w - 2 * bevel, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 2, curveSegments: 4 });
  g.translate(0, 0, -(w - 2 * bevel) / 2);
  return g;
};
const VGEO = (() => {
  let cache: Record<string, THREE.BufferGeometry> | null = null;
  return () => {
    if (cache) return cache;
    cache = {
      sedanBody: ext([[-2.45, 0.3], [2.45, 0.3], [2.5, 0.58], [2.42, 0.8], [1.2, 0.9], [-1.6, 0.93], [-2.42, 0.88], [-2.5, 0.58]], 1.8),
      sedanGlass: ext([[1.18, 0.88], [0.42, 1.33], [-0.95, 1.35], [-1.62, 0.9]], 1.66, 0.02),
      sedanRoof: ext([[0.46, 1.31], [-0.97, 1.33], [-0.99, 1.4], [0.42, 1.38]], 1.62, 0.02),
      pickBody: ext([[-2.65, 0.4], [2.65, 0.4], [2.7, 0.7], [2.6, 0.98], [1.45, 1.05], [-2.65, 1.12]], 1.95),
      pickGlass: ext([[1.42, 1.02], [0.95, 1.62], [0.05, 1.64], [0.0, 1.05]], 1.8, 0.02),
      pickRoof: ext([[0.95, 1.6], [0.02, 1.62], [0.02, 1.7], [0.92, 1.68]], 1.78, 0.02),
      camper: ext([[-3.1, 0.55], [3.1, 0.55], [3.2, 0.9], [3.2, 2.35], [2.9, 2.6], [-3.0, 2.6], [-3.2, 2.4], [-3.2, 0.8]], 2.3, 0.08),
      wheel: new THREE.CylinderGeometry(0.33, 0.33, 0.22, 18).rotateX(Math.PI / 2),
    };
    return cache;
  };
})();
const Vehicle: React.FC<{ kind: number; color: string; pos: V3; rot: number; m: Record<string, THREE.Material> }> = ({ kind, color, pos, rot, m }) => {
  const body = useMemo(() => new THREE.MeshStandardMaterial({ color, roughness: 0.35, metalness: 0.35, envMap: (m.glass as THREE.MeshStandardMaterial).envMap, envMapIntensity: 0.7 }), [color, m]);
  const G = VGEO();
  const wheels = (xs: number[], w: number) =>
    xs.map((x) => [-w, w].map((z) => <mesh key={`${x}${z}`} position={[x, 0.33, z]} geometry={G.wheel} material={m.tyre} castShadow />));
  return (
    <group position={pos} rotation={[0, rot, 0]}>
      {kind === 0 && (
        <>
          <mesh geometry={G.sedanBody} material={body} castShadow receiveShadow />
          <mesh geometry={G.sedanGlass} material={m.glass} castShadow />
          <mesh geometry={G.sedanRoof} material={body} />
          {[2.52, -2.52].map((x) => (
            <mesh key={x} position={[x, 0.42, 0]} material={m.chrome}>
              <boxGeometry args={[0.1, 0.14, 1.84]} />
            </mesh>
          ))}
          {[-0.6, 0.6].map((z) => (
            <mesh key={z} position={[-2.5, 0.66, z]} material={m.tail}>
              <boxGeometry args={[0.04, 0.14, 0.4]} />
            </mesh>
          ))}
          {wheels([1.5, -1.45], 0.82)}
        </>
      )}
      {kind === 1 && (
        <>
          <mesh geometry={G.pickBody} material={body} castShadow receiveShadow />
          <mesh geometry={G.pickGlass} material={m.glass} castShadow />
          <mesh geometry={G.pickRoof} material={body} />
          <mesh position={[-1.35, 1.1, 0]} material={m.bed}>
            <boxGeometry args={[2.5, 0.06, 1.7]} />
          </mesh>
          {wheels([1.75, -1.65], 0.88)}
        </>
      )}
      {kind === 2 && (
        <>
          <mesh geometry={G.camper} material={m.camper} castShadow receiveShadow />
          {[1.16, -1.16].map((z) => (
            <mesh key={z} position={[0, 1.15, z]} material={body}>
              <boxGeometry args={[6.3, 0.22, 0.03]} />
            </mesh>
          ))}
          {[1.17, -1.17].map((z) => (
            <mesh key={z} position={[1.3, 1.85, z]} material={m.glass}>
              <boxGeometry args={[1.1, 0.55, 0.03]} />
            </mesh>
          ))}
          {wheels([-0.3], 1.05)}
        </>
      )}
    </group>
  );
};

const LAND_CAM: V3 = [-44, 3.4, -305];
const STRIP_CAM: V3 = [-9999, 0, 0];
/** event layout around the drag-strip start line */
const useEvent = () =>
  useMemo(() => {
    const people: Spot[] = [];
    const cars: { kind: number; color: string; pos: V3; rot: number }[] = [];
    let s = 1;
    // spectators along both edges of the strip near the start line, facing the strip
    for (let i = 0; i < 420; i++) {
      const side = i % 2 ? 1 : -1;
      const z = -150 - rnd(s++) * 330;
      const x = side * (33 + Math.pow(rnd(s++), 1.6) * 26);
      people.push({ x, z, rot: side > 0 ? -Math.PI / 2 + (rnd(s++) - 0.5) : Math.PI / 2 + (rnd(s++) - 0.5), seed: s++ });
    }
    // small groups on the runway near the rail (racers, kids on bikes)
    for (let i = 0; i < 18; i++) people.push({ x: (rnd(s++) - 0.5) * 30, z: -260 - rnd(s++) * 120, rot: rnd(s++) * 6.28, seed: s++ });
    const colors = ["#8b2d25", "#2e4f7a", "#c2a64a", "#4d6b3f", "#6c6f73", "#a54d26", "#d8cfb8", "#3b3f46", "#7a5a3a"];
    for (let i = 0; i < 46; i++) {
      const side = i % 2 ? 1 : -1;
      const z = -140 - i * 8.5 - rnd(s++) * 4;
      cars.push({ kind: rnd(s++) > 0.78 ? 2 : rnd(s++) > 0.6 ? 1 : 0, color: colors[Math.floor(rnd(s++) * colors.length)], pos: [side * (62 + rnd(s++) * 10), 0, z], rot: side > 0 ? 0.15 : -0.15 });
    }
    // two cars at the start line

    const keep = (x: number, z: number) => [LAND_CAM, STRIP_CAM].every((c) => Math.hypot(x - c[0], z - c[2]) > 14);
    return { people: people.filter((p) => keep(p.x, p.z)), cars: cars.filter((c) => keep(c.pos[0], c.pos[2])) };
  }, []);

const Hangars: React.FC = () => (
  <group>
    {[0, 1, 2].map((i) => (
      <group key={i} position={[520, 0, -200 - i * 140]}>
        <mesh position={[0, 9, 0]} castShadow receiveShadow>
          <boxGeometry args={[70, 18, 60]} />
          <meshStandardMaterial color="#7b8174" roughness={0.8} />
        </mesh>
        <mesh position={[0, 18, 0]} rotation={[0, 0, Math.PI / 4]} scale={[1, 1, 1]} castShadow>
          <boxGeometry args={[25, 25, 60]} />
          <meshStandardMaterial color="#5f665c" roughness={0.75} />
        </mesh>
      </group>
    ))}
    <mesh position={[460, 12, 160]} castShadow>
      <boxGeometry args={[8, 24, 8]} />
      <meshStandardMaterial color="#8a8273" roughness={0.8} />
    </mesh>
  </group>
);

/** sparks from the nose scraping the concrete: deterministic particles */
const Sparks: React.FC<{ t: number; nose: (t: number) => V3; on: [number, number]; speed: (t: number) => number }> = ({ t, nose, on, speed }) => {
  const N = 900;
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(N * 3), 3));
    g.setAttribute("alpha", new THREE.Float32BufferAttribute(new Float32Array(N), 1));
    return g;
  }, []);
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: { col: { value: new THREE.Color("#ff9a2e") } },
        vertexShader: `#include <common>
#include <logdepthbuf_pars_vertex>
attribute float alpha; varying float vA; void main(){ vA = alpha; vec4 mv = modelViewMatrix * vec4(position,1.0); gl_Position = projectionMatrix * mv; gl_PointSize = clamp(220.0 / -mv.z, 1.5, 7.0);
#include <logdepthbuf_vertex>
}`,
        fragmentShader: `#include <logdepthbuf_pars_fragment>
uniform vec3 col; varying float vA; void main(){
#include <logdepthbuf_fragment>
vec2 d = gl_PointCoord - 0.5; float r = length(d); if (r > 0.5) discard; gl_FragColor = vec4(col * (1.0 - r * 1.6) * vA, 1.0); }`,
      }),
    [],
  );
  const pos = geo.getAttribute("position") as THREE.BufferAttribute, al = geo.getAttribute("alpha") as THREE.BufferAttribute;
  const life = 0.45;
  for (let i = 0; i < N; i++) {
    const tb = on[0] + ((on[1] - on[0]) * i) / N;
    const age = t - tb;
    if (age < 0 || age > life || speed(tb) < 2) {
      al.setX(i, 0);
      pos.setXYZ(i, 0, -100, 0);
      continue;
    }
    const p = nose(tb);
    const v = speed(tb);
    const vx = (rnd(i * 1.7) - 0.5) * 9, vy = 1.5 + rnd(i * 2.9) * 4.5, vz = v * (0.15 + 0.35 * rnd(i * 3.3));
    pos.setXYZ(i, p[0] + vx * age, Math.max(0.02, p[1] + vy * age - 4.9 * age * age), p[2] + vz * age);
    al.setX(i, (1 - age / life) * Math.min(1, v / 25) * 0.55);
  }
  pos.needsUpdate = true;
  al.needsUpdate = true;
  return <points geometry={geo} material={mat} frustumCulled={false} />;
};

/** evacuation slides (grey-yellow fabric) at the forward doors */
const Slides: React.FC<{ k: number }> = ({ k }) => {
  const mat = useMemo(() => new THREE.MeshStandardMaterial({ color: "#d4ad3c", roughness: 0.6 }), []);
  if (k <= 0) return null;
  return (
    <>
      {[1, -1].map((s) => (
        <group key={s} position={[15.4, -0.9, s * 2.45]} rotation={[-s * 0.95 * k, 0, 0]}>
          <mesh position={[0, -2.2 * k, s * 0.05]} rotation={[0, 0, 0]} material={mat}>
            <boxGeometry args={[1.5, 4.6 * k, 0.35]} />
          </mesh>
        </group>
      ))}
    </>
  );
};

/** close-range mowed grass over the airfield (fine detail the 10 km field map cannot hold) */
const NearGrass: React.FC = () => {
  const mat = useMemo(() => {
    // late-July prairie airfield grass: green with straw-yellow patches, 4 m per tile
    const t = canvasTex(1024, 1024, (g) => {
      g.fillStyle = "rgb(122,140,66)";
      g.fillRect(0, 0, 1024, 1024);
      for (let k = 0; k < 260; k++) {
        const v = rnd(k * 9.7);
        g.fillStyle = v > 0.6 ? "rgba(168,160,86,0.35)" : v > 0.3 ? "rgba(92,120,52,0.35)" : "rgba(140,152,74,0.3)";
        g.beginPath();
        g.ellipse(rnd(k * 1.3) * 1024, rnd(k * 2.7) * 1024, 30 + rnd(k * 3.1) * 90, 20 + rnd(k * 4.3) * 70, rnd(k) * 3, 0, Math.PI * 2);
        g.fill();
      }
      for (let k = 0; k < 70000; k++) {
        const v = 0.7 + 0.6 * rnd(k * 1.3);
        g.fillStyle = rnd(k * 6.1) > 0.85 ? `rgba(${Math.round(190 * v)},${Math.round(176 * v)},96,0.55)` : `rgba(${Math.round(100 * v)},${Math.round(130 * v)},${Math.round(52 * v)},0.5)`;
        g.fillRect(rnd(k * 1.7) * 1024, rnd(k * 2.9) * 1024, 1 + rnd(k) * 2, 2 + rnd(k * 4) * 5);
      }
    }, [1900 / 4, 3200 / 4]);
    const m = new THREE.MeshStandardMaterial({ map: t, roughness: 1 });
    return m;
  }, []);
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[250, 0, 100]} material={mat} receiveShadow>
      <planeGeometry args={[1900, 3200, 32, 32]} />
    </mesh>
  );
};

/** passengers walking away from the slides */
const PAX: Spot[] = Array.from({ length: 61 }, (_, i) => ({ x: 0, z: 0, rot: 0, seed: 500 + i }));
/** passenger i leaves the left slide at t0 = 0.45 i s, walks away across the runway toward the grass */
const paxMove = (s: Spot, i: number, t: number): [number, number, number] | null => {
  const t0 = i * 0.3;
  const a = t - t0;
  if (a < 0) return null;
  const dir = -1.95 + (rnd(s.seed * 1.9) - 0.5) * 0.5; // heading away from the jet, toward -x/-z
  const v = 1.6 + rnd(s.seed * 2.7) * 0.6;
  const d = Math.min(a * v, 75 + rnd(s.seed) * 10);
  const x0 = PLANE_X - 7 + (rnd(s.seed * 3.3) - 0.5) * 2; // foot of the left forward slide
  const z0 = STOP_Z - 15.4 + (rnd(s.seed * 4.1) - 0.5) * 2;
  return [x0 + Math.sin(dir) * d, z0 + Math.cos(dir) * d, dir];
};

/* ------------------------------------------------------------------ stage */
type JetPose = { pos: V3; yaw: number; pitch: number; roll: number; gear: "down" | "noseCollapsed" };
const World: React.FC<{ cam: Cam; t: number; jet?: JetPose; sparks?: { nose: (t: number) => V3; on: [number, number]; speed: (t: number) => number }; scrape?: [number, number]; slides?: number; flee?: number; pax?: number; race?: number }> = ({
  cam,
  t,
  jet,
  sparks,
  scrape,
  slides = 0,
  flee = 0,
  pax = 0,
  race,
}) => {
  const env = useSkyEnv(SKY_EVE, SUN_GIMLI, "#6f7550");
  const ground = useGroundMat();
  const ev = useEvent();
  const vm = useMemo(
    () => ({
      tyre: new THREE.MeshStandardMaterial({ color: "#1f2022", roughness: 0.9 }),
      glass: new THREE.MeshStandardMaterial({ color: "#26313b", roughness: 0.15, metalness: 0.5, envMap: env, envMapIntensity: 0.8 }),
      camper: new THREE.MeshStandardMaterial({ color: "#d6cdb4", roughness: 0.6 }),
      chrome: new THREE.MeshStandardMaterial({ color: "#b9bcc0", metalness: 0.9, roughness: 0.25, envMap: env }),
      tail: new THREE.MeshStandardMaterial({ color: "#8e1d18", roughness: 0.4 }),
      bed: new THREE.MeshStandardMaterial({ color: "#2c2b29", roughness: 0.9 }),
    }),
    [env],
  );
  const target: V3 = jet ? [jet.pos[0], 0, jet.pos[2]] : [0, 0, -200];
  return (
    <>
      <CameraRig cam={cam} near={0.3} far={30000} />
      <SkyDome sky={SKY_EVE} sun={SUN_GIMLI} radius={25000} />
      <hemisphereLight args={["#a9c0e0", "#6f7450", 0.95]} />
      <Sun dir={SUN_GIMLI} intensity={3.4} color="#ffd6a3" size={jet ? 60 : 260} target={target} dist={jet ? 300 : 900} far={jet ? 700 : 2000} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.3, 0]} material={ground} receiveShadow>
        <planeGeometry args={[GSIZE, GSIZE, 64, 64]} />
      </mesh>
      <NearGrass />
      <Runways />
      <Guardrail />
      <Hangars />
      <TreeLine radius={2400} height={16} seed={7} gap={[0.06, 0.2]} />
      <TreeLine radius={3300} height={18} seed={3} tone={[50, 66, 40]} gap={[0.0, 0.32]} />
      <Crowd spots={ev.people} t={t} flee={flee} />
      {pax > 0 && <Crowd spots={PAX} t={pax} move={paxMove} />}
      {ev.cars.map((c, i) => (
        <Vehicle key={i} {...c} m={vm} />
      ))}
      {race !== undefined &&
        [
          ["#c2a64a", -6, 7.6, 0.9],
          ["#8b2d25", 6, 7.1, 0.75],
        ].map(([col, x, acc, go], i) => {
          const a = Math.max(0, race - (go as number));
          return <Vehicle key={`r${i}`} kind={0} color={col as string} pos={[x as number, 0, -334 - 0.5 * (acc as number) * a * a]} rot={Math.PI / 2} m={vm} />;
        })}
      {scrape && (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[PLANE_X, 0.1, (scrape[0] + scrape[1]) / 2]}>
          <planeGeometry args={[0.7, Math.max(0.1, scrape[0] - scrape[1])]} />
          <meshStandardMaterial color="#3d3a35" roughness={1} transparent opacity={0.7} />
        </mesh>
      )}
      {sparks && <Sparks t={t} {...sparks} />}
      {jet && (
        <group position={jet.pos} rotation={[0, jet.yaw, 0]}>
          <group rotation={[jet.roll, 0, jet.pitch]} rotation-order="XZY">
            <Plane env={env} gear={jet.gear} />
            <Slides k={slides} />
          </group>
        </group>
      )}
    </>
  );
};

const GimliStage: React.FC<React.ComponentProps<typeof World>> = (p) => (
  <Stage exposure={1.12} logDepth>
    <World {...p} />
  </Stage>
);

/* ------------------------------------------------------------------ the jet's path (runway frame) */
const BASE_YAW = Math.PI / 2; // plane +x (nose) -> -z
const LIFT = -GROUND_Y; // plane origin height when sitting on its gear
/** approach + slip (shot "Slip", 7.3 s) */
export const slipPose = (t: number): JetPose => {
  const z = lerp(2150, 1520, t / 7.3);
  const y = lerp(118, 26, smooth(t / 7.3) * 0.4 + (t / 7.3) * 0.6);
  const slip = 1 - smooth((t - 5.2) / 1.8); // straighten out at the end
  const into = smooth(t / 1.4);
  return { pos: [0, y + LIFT, z], yaw: BASE_YAW - 0.26 * into * slip, pitch: 0.02, roll: -0.36 * into * slip, gear: "down" };
};
/** touchdown, nose gear collapse, slide to a stop (shot "Land", 7 s) */
const TD = 0.45, NOSE = 0.95, STOP_T = 6.1;
const V0 = 72;
const landZ = (t: number) => {
  // constant speed until the nose drops, then constant deceleration to rest at STOP
  const zN = STOP_Z + (V0 * (STOP_T - NOSE)) / 2; // nose-drop position
  if (t < NOSE) return zN + V0 * (NOSE - t);
  const s = Math.min(t, STOP_T) - NOSE;
  const a = V0 / (STOP_T - NOSE);
  return zN - (V0 * s - 0.5 * a * s * s);
};
export const landSpeed = (t: number) => (t < NOSE ? V0 : Math.max(0, V0 * (1 - (t - NOSE) / (STOP_T - NOSE))));
const REST_PITCH = -0.118; // nose on the concrete
export const landPose = (t: number): JetPose => {
  const z = landZ(t);
  const air = clamp01(1 - t / TD); // last metres above the runway
  const pitch = t < TD ? 0.045 : t < NOSE ? lerp(0.045, 0.0, smooth((t - TD) / (NOSE - TD))) : lerp(0.0, REST_PITCH, smooth((t - NOSE) / 0.35));
  // pitch about the main-gear contact point: shift the origin so the main wheels stay on the ground
  const pivot = new THREE.Vector3(MAIN_X, GROUND_Y, 0);
  const off = pivot.clone().sub(pivot.clone().applyAxisAngle(new THREE.Vector3(0, 0, 1), pitch));
  return { pos: [PLANE_X * smooth(t / 3), LIFT + air * 3.2 + off.y, z - off.x], yaw: BASE_YAW, pitch, roll: 0, gear: t < NOSE ? "down" : "noseCollapsed" };
};
/** world position of the nose contact point while scraping */
export const noseAt = (t: number): V3 => {
  const p = landPose(t);
  const k = new THREE.Vector3(NOSE_X + 2.2, GROUND_Y + 2.4, 0).applyAxisAngle(new THREE.Vector3(0, 0, 1), p.pitch).applyAxisAngle(new THREE.Vector3(0, 1, 0), p.yaw);
  return [p.pos[0] + k.x, 0.05, p.pos[2] + k.z];
};
const restPose = (): JetPose => landPose(20);

/** 767 extreme points (plane frame) */
const EXT: V3[] = [[24.2, -0.5, 0], [-24.3, 1.3, 0], [-9.6, 0.7, 23.8], [-9.6, 0.7, -23.8], [-21.0, 10.6, 0], [-19.2, 10.6, 0], [-23.5, 2, 9.3], [-23.5, 2, -9.3], [5.6, -4.4, 7.75], [5.6, -4.4, -7.75], [-1.6, -5.05, 4.6], [-1.6, -5.05, -4.6], [8, 1.4, 7.75], [8, 1.4, -7.75]];
export const jetPoints = (p: JetPose) => {
  const e = new THREE.Euler(p.roll, 0, p.pitch, "XZY");
  return EXT.map((q) => new THREE.Vector3(...q).applyEuler(e).applyAxisAngle(new THREE.Vector3(0, 1, 0), p.yaw).add(new THREE.Vector3(...p.pos)));
};
/** smallest fov that keeps the whole jet inside the portrait frame with a side margin of m px (rule 39), never below minF */
export const fitFov = (pos: V3, look: V3, p: JetPose, m = 90, minF = 6, maxF = 60) => {
  const c = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.1, 1e6);
  c.position.set(...pos);
  c.lookAt(...look);
  c.updateMatrixWorld();
  const inv = c.matrixWorldInverse;
  let tx = 0, ty = 0;
  for (const w of jetPoints(p)) {
    const v = w.clone().applyMatrix4(inv);
    const d = Math.max(0.1, -v.z);
    tx = Math.max(tx, Math.abs(v.x) / d);
    ty = Math.max(ty, Math.abs(v.y) / d);
  }
  const need = Math.max(tx / (0.5625 * (1 - (2 * m) / 1080)), ty / 0.8);
  return Math.min(maxF, Math.max(minF, (2 * Math.atan(need) * 180) / Math.PI));
};
const centre = (p: JetPose): V3 => {
  const pts = jetPoints(p);
  const b = new THREE.Box3().setFromPoints(pts);
  const c = b.getCenter(new THREE.Vector3());
  return [c.x, c.y, c.z];
};

/* ------------------------------------------------------------------ shots */
/** behind the start line: two dragsters, guardrail, crowd and campers on both sides */
export const stripCam = (t: number): Cam => {
  const k = smooth(t / 5.55);
  // aerial establishing shot sinking toward the start line: strip, guardrail, crowds, campers, the lake town beyond
  return { pos: [lerp(-150, -110, k), lerp(95, 55, k), lerp(-640, -590, k)], look: [lerp(10, 0, k), 0, lerp(-330, -350, k)], fov: 40 };
};
export const Strip: React.FC = () => {
  const t = useT();
  return <GimliStage cam={stripCam(t)} t={t} race={t} />;
};

/** from the grass beside the approach, telephoto tracking: the jet slips in sideways */
const SLIP_CAM: V3 = [-95, 1.8, 1180];
export const slipCam = (t: number): Cam => {
  const p = slipPose(t);
  const look = centre(p);
  return { pos: SLIP_CAM, look, fov: fitFov(SLIP_CAM, look, p, 150) };
};
export const Slip: React.FC = () => {
  const t = useT();
  return <GimliStage cam={slipCam(t)} t={t} jet={slipPose(t)} />;
};

/** from the edge of the crowd: touchdown far away, nose collapses, sparks, the jet slides toward us and stops */

export const landCam = (t: number): Cam => {
  const p = landPose(t);
  const c = centre(p);
  const look: V3 = [c[0], c[1] - 3, c[2]];
  return { pos: LAND_CAM, look, fov: fitFov(LAND_CAM, look, p, 110, 6, 50) * 1.25 };
};
export const Land: React.FC = () => {
  const t = useT();
  const nose0 = NOSE + 0.15;
  return (
    <GimliStage
      cam={landCam(t)}
      t={t}
      jet={landPose(t)}
      sparks={{ nose: noseAt, on: [nose0, STOP_T - 0.2], speed: landSpeed }}
      scrape={t > nose0 ? [noseAt(nose0)[2], noseAt(Math.min(t, STOP_T))[2]] : undefined}
      flee={smooth((t - 2.5) / 3) * 0.6}
    />
  );
};

/** after: nose on the concrete, slides out, passengers walk away across the grass */
export const safeCam = (t: number): Cam => {
  const k = smooth(t / 3.15);
  const pos: V3 = [lerp(-58, -54, k), lerp(1.8, 2.1, k), lerp(-58, -55, k)];
  const p = restPose();
  const c = centre(p);
  const look: V3 = [c[0] - 6, c[1] - 8, c[2] - 6];
  return { pos, look, fov: fitFov(pos, look, p, 85, 6, 75) };
};
export const Safe: React.FC = () => {
  const t = useT();
  const nose0 = NOSE + 0.15;
  return <GimliStage cam={safeCam(t)} t={t + 7} jet={restPose()} slides={1} scrape={[noseAt(nose0)[2], noseAt(STOP_T)[2]]} flee={0.6} pax={t + 26} />;
};
export type { PlaneMats };
export const _u = usePlaneMats;

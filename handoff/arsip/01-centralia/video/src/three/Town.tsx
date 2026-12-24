import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { fbm } from "./DamWorld";
import { asphaltTex, barkTex, brickTex, clapTex, grassTex, leafTex, shingleTex, stoneTex, worldUV } from "./Tex";
import { rand } from "../theme";

/* =========================================================
   Centralia, PA — reconstructed coal-town grid.  1 unit = 1 m.
   +z = south, Locust Avenue (PA-61) runs along z at x = 0.
   ========================================================= */

export type Season = "summer" | "winter";
export type Era = "1960" | "1981" | "now";

export const AVES = [-210, -140, -70, 0, 70, 140, 210];
export const STREETS = [-200, -130, -60, 10, 80, 150, 220];
export const ROAD_W = 9;
export const CHURCH_HILL: [number, number, number] = [70, 0, -430];

/* ---------------- terrain ---------------- */
const sst = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
/** town is flat; rolling Appalachian ridges rise beyond ~500 m; church hill to the north */
export const groundH = (x: number, z: number) => {
  const r = Math.max(Math.abs(x) / 1.15, Math.abs(z));
  const far = sst(420, 1300, r);
  const ridge = (fbm(x / 900 + 3, z / 900 - 2, 4) - 0.35) * 260 + Math.sin(x / 700) * 40;
  const hill = 16 * Math.exp(-((x - CHURCH_HILL[0]) ** 2 + (z - CHURCH_HILL[2]) ** 2) / (2 * 110 ** 2));
  return Math.max(0, ridge) * far + hill + (fbm(x / 60, z / 60, 3) - 0.5) * 0.8 * sst(260, 330, r);
};

export const useMats = (clip?: THREE.Plane[] | null, season: Season = "summer", era: Era = "1960") =>
  useMemo(() => {
    const c = clip ?? null;
    const std = (o: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial({ ...o, clippingPlanes: c, clipShadows: true });
    return {
      ground: std({ map: grassTex(season === "winter"), vertexColors: true, roughness: 0.97 }),
      road: std({ map: asphaltTex(era === "now"), roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }),
      walk: std({ color: era === "now" ? "#a29f95" : "#bdb9ae", roughness: 0.92, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 }),
      wall: std({ map: clapTex(), roughness: 0.82 }),
      roof: std({ map: shingleTex(), roughness: 0.88 }),
      misc: std({ vertexColors: true, roughness: 0.55, metalness: 0.05 }),
      brick: std({ map: brickTex(), roughness: 0.9 }),
      stone: std({ map: stoneTex(), roughness: 0.9 }),
      bark: std({ map: barkTex(), color: "#8a7a68", roughness: 0.95 }),
      leaf: std({ map: leafTex(), roughness: 0.9 }),
      pole: std({ color: "#5a4a3a", roughness: 0.9 }),
      wire: std({ color: "#1c1c1c", roughness: 0.6 }),
      white: std({ color: "#ecebe6", roughness: 0.6 }),
      dome: std({ color: "#7f97b5", metalness: 0.55, roughness: 0.35 }),
      gold: std({ color: "#c9a24a", metalness: 0.8, roughness: 0.3 }),
      grave: std({ color: "#a9a69f", roughness: 0.8 }),
    };
  }, [clip, season, era]);
export type Mats = ReturnType<typeof useMats>;

/* ---------------- geometry helpers ---------------- */
type G = THREE.BufferGeometry;
const ni = (g: G) => (g.index ? g.toNonIndexed() : g);
const colorize = (g: G, col: string) => {
  const c = new THREE.Color(col);
  const n = g.attributes.position.count;
  const a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    a[i * 3] = c.r;
    a[i * 3 + 1] = c.g;
    a[i * 3 + 2] = c.b;
  }
  g.setAttribute("color", new THREE.BufferAttribute(a, 3));
  return g;
};
const box = (w: number, h: number, d: number, x: number, y: number, z: number, rz = 0, ry = 0, rx = 0) => {
  const g = new THREE.BoxGeometry(w, h, d);
  g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz, "YXZ")));
  g.translate(x, y, z);
  return ni(g);
};
const cbox = (col: string, w: number, h: number, d: number, x: number, y: number, z: number, rz = 0, ry = 0) => colorize(box(w, h, d, x, y, z, rz, ry), col);
const merge = (gs: G[], keepUV = false) =>
  mergeGeometries(
    gs.map((g) => {
      const k = ni(g);
      if (!keepUV) k.deleteAttribute("uv");
      return k;
    }),
  );

/** a window on a wall plane: frame bars + dark glass + optional shutters. axis 'z' = wall faces ±z */
const windowParts = (out: G[], x: number, y: number, z: number, face: "z" | "-z" | "x" | "-x", w = 0.95, h = 1.45, shutter = false) => {
  const T = "#f3f1ea";
  const gl = "#26303a";
  const n = face === "z" || face === "x" ? 1 : -1;
  const place = (W: number, H: number, D: number, du: number, dv: number, dn: number, col: string) => {
    if (face === "z" || face === "-z") out.push(cbox(col, W, H, D, x + du, y + dv, z + n * dn));
    else out.push(cbox(col, D, H, W, x + n * dn, y + dv, z + du));
  };
  place(w, h, 0.06, 0, 0, 0.02, gl);
  place(w + 0.24, 0.12, 0.1, 0, h / 2 + 0.06, 0.05, T);
  place(w + 0.3, 0.1, 0.16, 0, -h / 2 - 0.05, 0.08, T);
  place(0.12, h, 0.1, -w / 2 - 0.06, 0, 0.05, T);
  place(0.12, h, 0.1, w / 2 + 0.06, 0, 0.05, T);
  place(w, 0.06, 0.07, 0, 0.05, 0.04, T);
  if (shutter) {
    place(0.42, h + 0.1, 0.06, -w / 2 - 0.36, 0, 0.04, "#2f4a3a");
    place(0.42, h + 0.1, 0.06, w / 2 + 0.36, 0, 0.04, "#2f4a3a");
  }
};

/** Pennsylvania coal-town house: front-gabled, clapboard, porch, 2 storeys (single 7 m or double 11 m wide) */
export const buildHouse = (dbl: boolean) => {
  const w = dbl ? 11 : 7;
  const d = 10;
  const F = 0.7;
  const H = 5.9;
  const rise = dbl ? 3.6 : 3.0;
  const base = F + H;
  // walls + gable attic (clapboard)
  const walls: G[] = [box(w, H, d, 0, F + H / 2, 0)];
  const tri = new THREE.Shape();
  tri.moveTo(-w / 2, 0);
  tri.lineTo(w / 2, 0);
  tri.lineTo(0, rise);
  tri.closePath();
  const gable = new THREE.ExtrudeGeometry(tri, { depth: d, bevelEnabled: false });
  gable.translate(0, base, -d / 2);
  walls.push(ni(gable));
  const wallG = worldUV(mergeGeometries(walls.map((g) => (g.deleteAttribute("uv"), g))), 2);
  // roof slabs
  const ov = 0.45;
  const a = Math.atan2(rise, w / 2);
  const roofs: G[] = [];
  for (const s of [1, -1]) {
    const x0 = s * (w / 2 + ov * Math.cos(a));
    const y0 = base - ov * Math.sin(a);
    const len = Math.hypot(x0, base + rise - y0);
    const mx = x0 / 2;
    const my = (y0 + base + rise) / 2;
    const nx = s * Math.sin(a);
    const ny = Math.cos(a);
    roofs.push(box(len + 0.1, 0.2, d + 0.7, mx + nx * 0.1, my + ny * 0.1, 0, -s * a));
  }
  // porch roof (shed)
  roofs.push(box(w + 0.3, 0.16, 2.9, 0, F + 3.25, d / 2 + 1.35, 0, 0, 0.18));
  const roofG = worldUV(mergeGeometries(roofs.map((g) => (g.deleteAttribute("uv"), g))), 2);
  // misc: foundation, trim, windows, doors, porch, chimney
  const m: G[] = [];
  m.push(cbox("#8d877c", w + 0.12, F, d + 0.12, 0, F / 2, 0));
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) m.push(cbox("#f3f1ea", 0.16, H, 0.16, sx * (w / 2 + 0.03), F + H / 2, sz * (d / 2 + 0.03)));
  // fascia along the gable rakes (front + back)
  for (const sz of [1, -1])
    for (const s of [1, -1]) {
      const len = Math.hypot(w / 2 + 0.3, rise + 0.2);
      m.push(cbox("#f3f1ea", len, 0.22, 0.14, (s * (w / 2)) / 2, base + rise / 2 - 0.05, sz * (d / 2 + 0.36), -s * a));
    }
  const y1 = F + 1.55;
  const y2 = F + 4.45;
  const fz = d / 2 + 0.0;
  if (!dbl) {
    windowParts(m, w / 4, y2, fz, "z", 0.95, 1.45, true);
    windowParts(m, -w / 4, y2, fz, "z", 0.95, 1.45, true);
    windowParts(m, w / 4, y1 + 0.05, fz, "z", 1.1, 1.6, true);
    m.push(cbox("#5b3b2a", 1.0, 2.15, 0.08, -w / 4, F + 1.08, fz + 0.03));
    m.push(cbox("#f3f1ea", 1.25, 0.14, 0.12, -w / 4, F + 2.22, fz + 0.05));
  } else {
    for (const x of [-4.1, -1.6, 1.6, 4.1]) windowParts(m, x, y2, fz, "z", 0.9, 1.45, true);
    for (const x of [-3.3, 3.3]) windowParts(m, x, y1 + 0.05, fz, "z", 1.1, 1.6, true);
    for (const x of [-1.0, 1.0]) {
      m.push(cbox("#5b3b2a", 0.95, 2.15, 0.08, x, F + 1.08, fz + 0.03));
      m.push(cbox("#f3f1ea", 1.2, 0.14, 0.12, x, F + 2.22, fz + 0.05));
    }
  }
  windowParts(m, 0, base + rise * 0.38, fz, "z", 0.7, 0.9);
  for (const sx of [1, -1])
    for (const z of [-d / 3, 0, d / 3]) {
      windowParts(m, sx * (w / 2), y1, z, sx > 0 ? "x" : "-x");
      windowParts(m, sx * (w / 2), y2, z, sx > 0 ? "x" : "-x");
    }
  for (const x of dbl ? [-3, 3] : [-w / 4, w / 4]) {
    windowParts(m, x, y1, -d / 2, "-z");
    windowParts(m, x, y2, -d / 2, "-z");
  }
  // porch
  const pz = d / 2 + 1.3;
  m.push(cbox("#9a968c", w + 0.2, 0.3, 2.6, 0, F - 0.1, pz));
  m.push(cbox("#8a867c", 1.6, 0.2, 0.9, dbl ? 0 : -w / 4, 0.3, pz + 1.7));
  m.push(cbox("#8a867c", 1.6, 0.2, 0.6, dbl ? 0 : -w / 4, 0.1, pz + 2.1));
  const posts = dbl ? [-w / 2 + 0.2, -w / 6, w / 6, w / 2 - 0.2] : [-w / 2 + 0.2, 0, w / 2 - 0.2];
  for (const x of posts) m.push(cbox("#f3f1ea", 0.16, 2.6, 0.16, x, F + 1.3, pz + 1.1));
  m.push(cbox("#f3f1ea", w, 0.08, 0.08, 0, F + 0.95, pz + 1.1));
  m.push(cbox("#f3f1ea", w + 0.2, 0.18, 0.12, 0, F + 2.62, pz + 1.15));
  // chimney
  m.push(cbox("#7a3c2e", 0.7, 3.2, 0.7, dbl ? 0 : w / 5, base + rise - 0.6, -d / 4));
  m.push(cbox("#5e5a55", 0.85, 0.12, 0.85, dbl ? 0 : w / 5, base + rise + 1.0, -d / 4));
  const miscG = merge(m);
  return { wallG, roofG, miscG, w, d, h: base + rise };
};

/* ---------------- town layout ---------------- */
export type House = { x: number; z: number; yaw: number; dbl: boolean; color: string; roof: string; order: number; id: number };
const WALLS = ["#f4f2ec", "#f1ede2", "#ecebe5", "#e9e4d2", "#dfe3e0", "#e6dcc6", "#d8dccd", "#f0e8d6", "#c9cdd0", "#ead9c0"];
const ROOFS = ["#7a7a7a", "#6a5f58", "#5f6a66", "#77706a", "#8a7d72", "#5d6066"];

/** indices of houses still standing today (Centralia keeps a handful) */
export const KEEP = new Set<number>([7, 52, 118, 160, 203]);
export const YARD_HOUSE = 63;

export const townLayout = (() => {
  const houses: House[] = [];
  let id = 0;
  // reserved lots: church, school, downtown commercial
  const reserved = (x: number, z: number) =>
    (Math.abs(x) < 24 && z > -60 && z < 150) || (x > -128 && x < -82 && z > -60 && z < 10) || (x > 152 && x < 200 && z > 80 && z < 150);
  for (let si = 0; si < STREETS.length; si++) {
    const s = STREETS[si];
    for (const side of [-1, 1]) {
      // north side of a street faces south (+z) => yaw 0; south side faces north => yaw PI
      const z = s + side * 15;
      if (z < -240 || z > 262) continue;
      for (let ai = 0; ai < AVES.length - 1; ai++) {
        const a0 = AVES[ai] + 12;
        const a1 = AVES[ai + 1] - 12;
        let x = a0;
        let k = 0;
        while (x < a1) {
          const dbl = rand(id * 3.1 + si * 7 + ai) < 0.38;
          const w = dbl ? 11 : 7;
          if (x + w > a1 + 0.5) break;
          const cx = x + w / 2;
          const vacant = rand(id * 5.7 + 2) < 0.06;
          if (!vacant && !reserved(cx, z)) {
            houses.push({
              x: cx,
              z,
              yaw: side < 0 ? 0 : Math.PI,
              dbl,
              color: WALLS[Math.floor(rand(id * 1.3 + 11) * WALLS.length)],
              roof: ROOFS[Math.floor(rand(id * 2.9 + 5) * ROOFS.length)],
              order: rand(id * 9.13 + 1),
              id,
            });
          }
          id++;
          k++;
          x += w + 2.4 + rand(id) * 1.6;
        }
      }
    }
  }
  houses.forEach((h, i) => (h.id = i));
  // standing houses are removed last
  houses.forEach((h) => {
    if (KEEP.has(h.id)) h.order = 2;
  });
  return houses;
})();

/** yaw-aware instanced houses. `gone(h)` returns 0 (standing) .. 1 (fully demolished: sunk) */
export const Houses: React.FC<{ mats: Mats; filter?: (h: House) => boolean; gone?: (h: House) => number; skip?: number[] }> = ({ mats, filter, gone, skip = [] }) => {
  const types = useMemo(() => [buildHouse(false), buildHouse(true)], []);
  const list = useMemo(() => townLayout.filter((h) => (!filter || filter(h)) && !skip.includes(h.id)), [filter, skip]);
  return (
    <>
      {types.map((ty, ti) => (
        <HouseSet key={ti} ty={ty} mats={mats} list={list.filter((h) => h.dbl === (ti === 1))} gone={gone} />
      ))}
    </>
  );
};
const HouseSet: React.FC<{ ty: ReturnType<typeof buildHouse>; mats: Mats; list: House[]; gone?: (h: House) => number }> = ({ ty, mats, list, gone }) => {
  const refs = [useRef<THREE.InstancedMesh>(null), useRef<THREE.InstancedMesh>(null), useRef<THREE.InstancedMesh>(null)];
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const c = new THREE.Color();
    refs.forEach((r, k) => {
      const im = r.current;
      if (!im) return;
      list.forEach((h, i) => {
        const g = gone ? gone(h) : 0;
        q.setFromEuler(new THREE.Euler(0, h.yaw, 0));
        const sink = g >= 1 ? -50 : -g * (ty.h + 1);
        m.compose(new THREE.Vector3(h.x, sink, h.z), q, new THREE.Vector3(1, g >= 1 ? 0.001 : 1, 1));
        im.setMatrixAt(i, m);
        if (k < 2) im.setColorAt(i, c.set(k === 0 ? h.color : h.roof));
      });
      im.instanceMatrix.needsUpdate = true;
      if (im.instanceColor) im.instanceColor.needsUpdate = true;
      im.computeBoundingSphere();
    });
  });
  if (!list.length) return null;
  return (
    <>
      <instancedMesh ref={refs[0]} args={[ty.wallG, mats.wall, list.length]} castShadow receiveShadow frustumCulled={false} />
      <instancedMesh ref={refs[1]} args={[ty.roofG, mats.roof, list.length]} castShadow receiveShadow frustumCulled={false} />
      <instancedMesh ref={refs[2]} args={[ty.miscG, mats.misc, list.length]} castShadow receiveShadow frustumCulled={false} />
    </>
  );
};

/** a single detailed house (close-ups) */
export const OneHouse: React.FC<{ mats: Mats; position: [number, number, number]; yaw?: number; dbl?: boolean; color?: string; roof?: string; sink?: number }> = ({
  mats,
  position,
  yaw = 0,
  dbl = false,
  color = "#f2f0ea",
  roof = "#6f6a66",
  sink = 0,
}) => {
  const ty = useMemo(() => buildHouse(dbl), [dbl]);
  const wm = useMemo(() => {
    const k = mats.wall.clone();
    k.color.set(color);
    return k;
  }, [mats, color]);
  const rm = useMemo(() => {
    const k = mats.roof.clone();
    k.color.set(roof);
    return k;
  }, [mats, roof]);
  return (
    <group position={[position[0], position[1] - sink, position[2]]} rotation={[0, yaw, 0]}>
      <mesh geometry={ty.wallG} material={wm} castShadow receiveShadow />
      <mesh geometry={ty.roofG} material={rm} castShadow receiveShadow />
      <mesh geometry={ty.miscG} material={mats.misc} castShadow receiveShadow />
    </group>
  );
};

/* ---------------- ground + roads ---------------- */
export const Ground: React.FC<{ mats: Mats; size?: number; seg?: number; season?: Season; center?: [number, number] }> = ({ mats, size = 5200, seg = 220, season = "summer", center = [0, 0] }) => {
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(size, size, seg, seg);
    g.rotateX(-Math.PI / 2);
    g.translate(center[0], 0, center[1]);
    const p = g.attributes.position;
    const col = new Float32Array(p.count * 3);
    const uv = new Float32Array(p.count * 2);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i);
      const z = p.getZ(i);
      const h = groundH(x, z);
      p.setY(i, h);
      const r = Math.max(Math.abs(x) / 1.15, Math.abs(z));
      const forest = sst(330, 520, r);
      const n = fbm(x / 35, z / 35, 3);
      const fc = season === "winter" ? [0.62 + n * 0.12, 0.56 + n * 0.1, 0.5 + n * 0.08] : [0.42 + n * 0.16, 0.56 + n * 0.16, 0.36 + n * 0.1];
      col[i * 3] = 1 + (fc[0] - 1) * forest;
      col[i * 3 + 1] = 1 + (fc[1] - 1) * forest;
      col[i * 3 + 2] = 1 + (fc[2] - 1) * forest;
      uv[i * 2] = x / 24;
      uv[i * 2 + 1] = z / 24;
    }
    g.setAttribute("color", new THREE.BufferAttribute(col, 3));
    g.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
    g.computeVertexNormals();
    return g;
  }, [size, seg, season, center]);
  return <mesh geometry={geo} material={mats.ground} receiveShadow />;
};

const roadGeo = (len: number, w: number, tile = 16) => {
  const g = new THREE.PlaneGeometry(w, len);
  g.rotateX(-Math.PI / 2);
  const uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * w) / tile, (uv.getY(i) * len) / tile);
  return g;
};

/** street grid with concrete sidewalks; Locust Ave extends out of town */
export const Roads: React.FC<{ mats: Mats; walks?: boolean; locustLen?: number }> = ({ mats, walks = true, locustLen = 2400 }) => {
  const parts = useMemo(() => {
    const out: { g: THREE.BufferGeometry; p: [number, number, number]; r: number; m: "road" | "walk" }[] = [];
    const zs = [STREETS[0] - 25, STREETS[STREETS.length - 1] + 30];
    const xs = [AVES[0] - 25, AVES[AVES.length - 1] + 25];
    for (const a of AVES) {
      const len = a === 0 ? locustLen : zs[1] - zs[0];
      const cz = a === 0 ? 0 : (zs[0] + zs[1]) / 2;
      out.push({ g: roadGeo(len, ROAD_W), p: [a, 0.03, cz], r: 0, m: "road" });
      if (walks) for (const s of [-1, 1]) out.push({ g: roadGeo(zs[1] - zs[0], 1.6), p: [a + s * (ROAD_W / 2 + 1.4), 0.05, (zs[0] + zs[1]) / 2], r: 0, m: "walk" });
    }
    for (const s of STREETS) {
      out.push({ g: roadGeo(xs[1] - xs[0], ROAD_W), p: [(xs[0] + xs[1]) / 2, 0.035, s], r: Math.PI / 2, m: "road" });
      if (walks) for (const k of [-1, 1]) out.push({ g: roadGeo(xs[1] - xs[0], 1.6), p: [(xs[0] + xs[1]) / 2, 0.055, s + k * (ROAD_W / 2 + 1.4)], r: Math.PI / 2, m: "walk" });
    }
    return out;
  }, [walks, locustLen]);
  return (
    <>
      {parts.map((p, i) => (
        <mesh key={i} geometry={p.g} position={p.p} rotation={[0, p.r, 0]} material={mats[p.m]} receiveShadow />
      ))}
    </>
  );
};

/* ---------------- trees ---------------- */
type Tw = { g: G; leaf: G | null };
/** recursive deciduous tree: real branching skeleton (+ leafy crown blobs in summer) */
export const buildTree = (seed: number, leafy: boolean, h = 12): Tw => {
  const br: G[] = [];
  const lv: G[] = [];
  const up = new THREE.Vector3(0, 1, 0);
  const grow = (p: THREE.Vector3, dir: THREE.Vector3, len: number, r: number, lvl: number, sd: number) => {
    const end = p.clone().add(dir.clone().multiplyScalar(len));
    const c = new THREE.CylinderGeometry(r * 0.72, r, len, lvl === 0 ? 9 : 6, 1, false);
    c.translate(0, len / 2, 0);
    c.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(up, dir.clone().normalize()));
    c.translate(p.x, p.y, p.z);
    br.push(ni(c));
    if (lvl >= (leafy ? 2 : 3)) {
      if (leafy) {
        const b = new THREE.IcosahedronGeometry(len * 0.85 + 1.0, 3);
        const pp = b.attributes.position;
        for (let i = 0; i < pp.count; i++) {
          const v = new THREE.Vector3(pp.getX(i), pp.getY(i), pp.getZ(i));
          const k = 0.78 + fbm(v.x * 0.9 + sd, v.y * 0.9 + v.z * 0.7, 3) * 0.5;
          v.multiplyScalar(k);
          v.y *= 0.82;
          pp.setXYZ(i, v.x, v.y, v.z);
        }
        b.computeVertexNormals();
        b.translate(end.x, end.y + 0.4, end.z);
        lv.push(ni(b));
      }
      return;
    }
    const n = lvl === 0 ? 4 : 3;
    for (let i = 0; i < n; i++) {
      const s = sd * 7.3 + i * 3.7 + lvl * 11;
      const az = (i / n) * Math.PI * 2 + rand(s) * 1.2;
      const tilt = (lvl === 0 ? 0.55 : 0.75) + rand(s + 1) * 0.35;
      const d2 = new THREE.Vector3(Math.sin(tilt) * Math.cos(az), Math.cos(tilt), Math.sin(tilt) * Math.sin(az)).add(dir.clone().multiplyScalar(0.35)).normalize();
      const at = p.clone().add(dir.clone().multiplyScalar(len * (0.75 + rand(s + 2) * 0.25)));
      grow(at, d2, len * (0.62 + rand(s + 3) * 0.15), r * 0.58, lvl + 1, s);
    }
  };
  grow(new THREE.Vector3(0, 0, 0), new THREE.Vector3(rand(seed) * 0.1 - 0.05, 1, rand(seed + 1) * 0.1 - 0.05).normalize(), h * 0.42, h * 0.026, 0, seed);
  const g = merge(br.map((b) => colorize(b, "#ffffff")), true);
  return { g, leaf: lv.length ? merge(lv.map((b) => colorize(b, "#ffffff")), true) : null };
};

/** conifer (white pine / spruce): layered cones */
export const buildPine = (seed: number, h = 14): Tw => {
  const tr = new THREE.CylinderGeometry(0.16, 0.3, h * 0.9, 7);
  tr.translate(0, h * 0.45, 0);
  const cones: G[] = [];
  for (let i = 0; i < 6; i++) {
    const y = h * (0.25 + i * 0.13);
    const r = h * 0.24 * (1 - i * 0.14) * (0.9 + rand(seed + i) * 0.2);
    const c = new THREE.ConeGeometry(r, h * 0.26, 10, 2);
    const pp = c.attributes.position;
    for (let k = 0; k < pp.count; k++) {
      const x = pp.getX(k);
      const z = pp.getZ(k);
      const f = 0.85 + fbm(x * 1.3 + i * 5 + seed, z * 1.3, 2) * 0.35;
      pp.setX(k, x * f);
      pp.setZ(k, z * f);
    }
    c.computeVertexNormals();
    c.translate(0, y, 0);
    cones.push(ni(c));
  }
  return { g: merge([colorize(ni(tr), "#ffffff")], true), leaf: merge(cones.map((c) => colorize(c, "#ffffff")), true) };
};

export type TreeI = { x: number; z: number; s: number; yaw: number; kind: number; tone: number };

/** street trees + back-yard trees + forest edge; deterministic */
export const treeLayout = (era: Era) => {
  const out: TreeI[] = [];
  let i = 0;
  const add = (x: number, z: number, s: number) => {
    out.push({ x, z, s, yaw: rand(i * 3.3) * 6.28, kind: Math.floor(rand(i * 1.7 + 4) * 4), tone: rand(i * 2.1) });
    i++;
  };
  // backyard trees in every block interior
  for (let si = 0; si < STREETS.length - 1; si++)
    for (let ai = 0; ai < AVES.length - 1; ai++) {
      const n = era === "now" ? 9 : 3;
      for (let k = 0; k < n; k++) {
        const s = si * 31 + ai * 7 + k;
        add(AVES[ai] + 14 + rand(s) * 42, STREETS[si] + 26 + rand(s + 0.5) * 18, 0.75 + rand(s + 1) * 0.5);
      }
    }
  // town edge woods
  for (let k = 0; k < 420; k++) {
    const a = rand(k * 1.31) * Math.PI * 2;
    const r = 300 + rand(k * 2.7) * 170;
    const x = Math.cos(a) * r * 1.1;
    const z = Math.sin(a) * r;
    if (Math.abs(x) < 10 || Math.hypot(x - CHURCH_HILL[0], z - CHURCH_HILL[2]) < 70) continue;
    add(x, z, 0.9 + rand(k + 3) * 0.6);
  }
  if (era === "now")
    // lots reclaimed by trees where houses stood
    townLayout.forEach((h) => {
      if (!KEEP.has(h.id) && rand(h.id * 4.4) < 0.45) add(h.x + (rand(h.id) - 0.5) * 6, h.z + (rand(h.id + 1) - 0.5) * 6, 0.6 + rand(h.id + 2) * 0.5);
    });
  return out;
};

export const Trees: React.FC<{ mats: Mats; list: TreeI[]; season?: Season }> = ({ mats, list, season = "summer" }) => {
  const leafy = season === "summer";
  const kinds = useMemo(() => [buildTree(1, leafy, 13), buildTree(2, leafy, 11), buildTree(3, leafy, 15), buildPine(4, 15)], [leafy]);
  return (
    <>
      {kinds.map((k, ki) => (
        <TreeSet key={ki} tw={k} mats={mats} list={list.filter((t) => t.kind === ki)} pine={ki === 3} />
      ))}
    </>
  );
};
const LEAF = ["#4e6b34", "#5a7a3a", "#466230", "#62803f", "#3f5a2c"];
const TreeSet: React.FC<{ tw: Tw; mats: Mats; list: TreeI[]; pine: boolean }> = ({ tw, mats, list, pine }) => {
  const a = useRef<THREE.InstancedMesh>(null);
  const b = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const c = new THREE.Color();
    for (const r of [a, b]) {
      const im = r.current;
      if (!im) continue;
      list.forEach((t, i) => {
        m.compose(new THREE.Vector3(t.x, groundH(t.x, t.z) - 0.1, t.z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, t.yaw, 0)), new THREE.Vector3(t.s, t.s, t.s));
        im.setMatrixAt(i, m);
        if (r === b) im.setColorAt(i, c.set(pine ? "#2f4630" : LEAF[Math.floor(t.tone * LEAF.length)]));
      });
      im.instanceMatrix.needsUpdate = true;
      if (im.instanceColor) im.instanceColor.needsUpdate = true;
      im.computeBoundingSphere();
    }
  });
  if (!list.length) return null;
  return (
    <>
      <instancedMesh ref={a} args={[tw.g, mats.bark, list.length]} castShadow receiveShadow frustumCulled={false} />
      {tw.leaf && <instancedMesh ref={b} args={[tw.leaf, mats.leaf, list.length]} castShadow receiveShadow frustumCulled={false} />}
    </>
  );
};

/* ---------------- utility poles ---------------- */
export const polesLayout = () => {
  const out: [number, number][] = [];
  for (const s of STREETS) for (let x = AVES[0] - 20; x <= AVES[AVES.length - 1] + 20; x += 36) out.push([x, s + ROAD_W / 2 + 2.6]);
  for (let z = -1100; z <= 1100; z += 40) out.push([ROAD_W / 2 + 2.6, z]);
  return out;
};
export const Poles: React.FC<{ mats: Mats; wires?: boolean; near?: [number, number]; radius?: number }> = ({ mats, wires = false, near, radius = 1e9 }) => {
  const list = useMemo(() => polesLayout().filter((p) => !near || Math.hypot(p[0] - near[0], p[1] - near[1]) < radius), [near, radius]);
  const geo = useMemo(() => {
    const p = new THREE.CylinderGeometry(0.12, 0.17, 11, 8);
    p.translate(0, 5.5, 0);
    const arm = new THREE.BoxGeometry(2.4, 0.12, 0.12);
    arm.translate(0, 10.2, 0);
    const arm2 = new THREE.BoxGeometry(1.6, 0.1, 0.1);
    arm2.translate(0, 9.4, 0);
    return merge([p, arm, arm2].map((g) => colorize(ni(g), "#ffffff")));
  }, []);
  const ref = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    const im = ref.current;
    if (!im) return;
    const m = new THREE.Matrix4();
    list.forEach((p, i) => {
      const alongX = Math.abs(p[0] - ROAD_W / 2 - 2.6) > 0.1;
      m.compose(new THREE.Vector3(p[0], 0, p[1]), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, alongX ? Math.PI / 2 : 0, 0)), new THREE.Vector3(1, 1, 1));
      im.setMatrixAt(i, m);
    });
    im.instanceMatrix.needsUpdate = true;
    im.computeBoundingSphere();
  });
  const wireG = useMemo(() => {
    if (!wires) return null;
    const gs: G[] = [];
    const byLine = new Map<string, [number, number][]>();
    for (const p of list) {
      const key = Math.abs(p[0] - ROAD_W / 2 - 2.6) < 0.1 ? "L" : `S${p[1]}`;
      if (!byLine.has(key)) byLine.set(key, []);
      byLine.get(key)!.push(p);
    }
    for (const [key, pts] of byLine) {
      pts.sort((a, b) => (key === "L" ? a[1] - b[1] : a[0] - b[0]));
      for (let i = 0; i + 1 < pts.length; i++) {
        for (const off of [-1.0, 0, 1.0]) {
          const A = pts[i];
          const B = pts[i + 1];
          const o = key === "L" ? [off, 0] : [0, off];
          const a3 = new THREE.Vector3(A[0] + o[0], 10.3, A[1] + o[1]);
          const b3 = new THREE.Vector3(B[0] + o[0], 10.3, B[1] + o[1]);
          const mid = a3.clone().lerp(b3, 0.5);
          mid.y -= 0.7;
          const curve = new THREE.QuadraticBezierCurve3(a3, mid, b3);
          gs.push(ni(new THREE.TubeGeometry(curve, 12, 0.03, 4, false)));
        }
      }
    }
    return gs.length ? merge(gs) : null;
  }, [wires, list]);
  return (
    <>
      <instancedMesh ref={ref} args={[geo, mats.pole, list.length]} castShadow frustumCulled={false} />
      {wireG && <mesh geometry={wireG} material={mats.wire} />}
    </>
  );
};

/* ---------------- landmark buildings ---------------- */
const lathe = (pts: [number, number][], seg = 24) => new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg);
const onion = (s: number) =>
  lathe(
    [
      [0.001, 0],
      [0.9 * s, 0.05 * s],
      [1.15 * s, 0.5 * s],
      [1.05 * s, 1.0 * s],
      [0.7 * s, 1.45 * s],
      [0.3 * s, 1.85 * s],
      [0.08 * s, 2.2 * s],
      [0.001, 2.35 * s],
    ],
    28,
  );

/** Orthodox cross (3 bars) */
const OCross: React.FC<{ mats: Mats; s?: number }> = ({ mats, s = 1 }) => (
  <group scale={s}>
    <mesh material={mats.gold} position={[0, 1.1, 0]}>
      <boxGeometry args={[0.12, 2.2, 0.12]} />
    </mesh>
    <mesh material={mats.gold} position={[0, 1.75, 0]}>
      <boxGeometry args={[0.5, 0.1, 0.1]} />
    </mesh>
    <mesh material={mats.gold} position={[0, 1.35, 0]}>
      <boxGeometry args={[0.9, 0.12, 0.12]} />
    </mesh>
    <mesh material={mats.gold} position={[0, 0.75, 0]} rotation={[0, 0, -0.35]}>
      <boxGeometry args={[0.6, 0.1, 0.1]} />
    </mesh>
  </group>
);

/** Assumption of the Blessed Virgin Mary Ukrainian Catholic Church on the hill — white wooden, three onion domes */
export const HillChurch: React.FC<{ mats: Mats; position?: [number, number, number]; yaw?: number }> = ({ mats, position, yaw = 0.25 }) => {
  const p = position ?? [CHURCH_HILL[0], groundH(CHURCH_HILL[0], CHURCH_HILL[2]), CHURCH_HILL[2]];
  const wallG = useMemo(() => worldUV(box(10, 8, 20, 0, 4.3, 0), 2), []);
  const towerG = useMemo(() => worldUV(box(5, 13, 5, 0, 6.5, 11.5), 2), []);
  const apseG = useMemo(() => worldUV(box(7, 7, 4, 0, 3.8, -11.5), 2), []);
  return (
    <group position={p} rotation={[0, yaw, 0]}>
      <mesh material={mats.stone} position={[0, -1.5, 0]} receiveShadow castShadow>
        <boxGeometry args={[11, 4.5, 27]} />
      </mesh>
      <mesh geometry={wallG} material={mats.wall} castShadow receiveShadow />
      <mesh geometry={towerG} material={mats.wall} castShadow receiveShadow />
      <mesh geometry={apseG} material={mats.wall} castShadow receiveShadow />
      {/* gable roof */}
      {[1, -1].map((s) => (
        <mesh key={s} material={mats.roof} position={[s * 2.7, 9.9, 0]} rotation={[0, 0, -s * 0.62]} castShadow>
          <boxGeometry args={[6.9, 0.25, 20.6]} />
        </mesh>
      ))}
      {/* windows (tall, arched-ish) */}
      {[-6, -1, 4].map((z) =>
        [1, -1].map((s) => (
          <mesh key={`${z}${s}`} position={[s * 5.03, 4.8, z]} material={mats.wire}>
            <boxGeometry args={[0.08, 3.2, 1.3]} />
          </mesh>
        )),
      )}
      <mesh position={[0, 2.0, 14.03]} material={mats.misc}>
        <boxGeometry args={[1.8, 3.2, 0.1]} />
      </mesh>
      {/* domes: tower (large) + nave + apse */}
      {[
        [0, 13, 11.5, 2.1, 1.3],
        [0, 12.1, 0, 1.5, 0.9],
        [0, 7.3, -11.5, 1.3, 0.8],
      ].map(([x, y, z, s, cs], i) => (
        <group key={i} position={[x, y, z]}>
          <mesh material={mats.white} castShadow>
            <cylinderGeometry args={[s * 0.95, s * 1.05, s * 1.1, 24]} />
          </mesh>
          <mesh geometry={onion(s)} material={mats.dome} position={[0, s * 0.55, 0]} castShadow />
          <group position={[0, s * 0.55 + s * 2.3, 0]}>
            <OCross mats={mats} s={cs} />
          </group>
        </group>
      ))}
    </group>
  );
};

/** cemetery gravestones on the hill */
export const Graves: React.FC<{ mats: Mats; center?: [number, number]; n?: number }> = ({ mats, center = [CHURCH_HILL[0] - 40, CHURCH_HILL[2] + 10], n = 90 }) => {
  const ref = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    const im = ref.current;
    if (!im) return;
    const m = new THREE.Matrix4();
    for (let i = 0; i < n; i++) {
      const x = center[0] + (i % 10) * 3.2 + rand(i) * 0.6;
      const z = center[1] + Math.floor(i / 10) * 3.6;
      const s = 0.8 + rand(i + 9) * 0.6;
      m.compose(new THREE.Vector3(x, groundH(x, z) - 0.25 + 0.45 * s, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0.25 + (rand(i + 3) - 0.5) * 0.1, 0)), new THREE.Vector3(s, s, s));
      im.setMatrixAt(i, m);
    }
    im.instanceMatrix.needsUpdate = true;
    im.computeBoundingSphere();
  });
  return (
    <instancedMesh ref={ref} args={[undefined, mats.grave, n]} castShadow frustumCulled={false}>
      <boxGeometry args={[0.7, 1.4, 0.2]} />
    </instancedMesh>
  );
};

/** St. Ignatius — large brick church with a spire (demolished 1997) */
export const BrickChurch: React.FC<{ mats: Mats; position?: [number, number, number]; sink?: number }> = ({ mats, position = [-105, 0, -30], sink = 0 }) => (
  <group position={[position[0], position[1] - sink, position[2]]} rotation={[0, Math.PI / 2, 0]}>
    <mesh material={mats.brick} position={[0, 7, 0]} castShadow receiveShadow>
      <boxGeometry args={[16, 14, 32]} />
    </mesh>
    {[1, -1].map((s) => (
      <mesh key={s} material={mats.roof} position={[s * 4.3, 17.6, 0]} rotation={[0, 0, -s * 0.78]} castShadow>
        <boxGeometry args={[11.8, 0.3, 32.6]} />
      </mesh>
    ))}
    <mesh material={mats.brick} position={[0, 13, 17.5]} castShadow>
      <boxGeometry args={[6, 26, 6]} />
    </mesh>
    <mesh material={mats.roof} position={[0, 32, 17.5]} castShadow>
      <coneGeometry args={[4.1, 12, 4]} />
    </mesh>
    {[-10, -3, 4, 11].map((z) =>
      [1, -1].map((s) => (
        <mesh key={`${z}${s}`} position={[s * 8.03, 7, z]} material={mats.wire}>
          <boxGeometry args={[0.08, 6, 2]} />
        </mesh>
      )),
    )}
  </group>
);

/** 3-storey brick storefront block for downtown Locust Ave */
export const Storefront: React.FC<{ mats: Mats; position: [number, number, number]; yaw: number; h?: number; w?: number; sink?: number; awning?: string }> = ({
  mats,
  position,
  yaw,
  h = 10,
  w = 12,
  sink = 0,
  awning = "#8a2f2a",
}) => (
  <group position={[position[0], position[1] - sink, position[2]]} rotation={[0, yaw, 0]}>
    <mesh material={mats.brick} position={[0, h / 2, 0]} castShadow receiveShadow>
      <boxGeometry args={[w, h, 16]} />
    </mesh>
    <mesh material={mats.white} position={[0, h + 0.3, 8.1]}>
      <boxGeometry args={[w + 0.3, 0.6, 0.4]} />
    </mesh>
    <mesh material={mats.wire} position={[0, 1.6, 8.02]}>
      <boxGeometry args={[w - 2, 2.6, 0.1]} />
    </mesh>
    <mesh position={[0, 3.3, 8.8]} rotation={[0.4, 0, 0]} castShadow>
      <boxGeometry args={[w - 1.4, 0.08, 1.8]} />
      <meshStandardMaterial color={awning} roughness={0.8} />
    </mesh>
    {[-w / 3, 0, w / 3].map((x) =>
      [5.2, 8.0].map((y) => (
        <mesh key={`${x}${y}`} position={[x, y, 8.03]} material={mats.wire}>
          <boxGeometry args={[1.1, 1.7, 0.08]} />
        </mesh>
      )),
    )}
  </group>
);

export const DOWNTOWN: { p: [number, number, number]; yaw: number; h: number; awn: string }[] = (() => {
  const out: { p: [number, number, number]; yaw: number; h: number; awn: string }[] = [];
  const aw = ["#8a2f2a", "#2f4a6a", "#3f6a3a", "#7a5a2a"];
  let i = 0;
  for (let si = 2; si < 5; si++) {
    const s = STREETS[si];
    for (const z of [s + 22, s + 36, s + 50]) {
      if (z > STREETS[si + 1] - 18) continue;
      for (const side of [-1, 1]) {
        out.push({ p: [side * 15, 0, z], yaw: side < 0 ? Math.PI / 2 : -Math.PI / 2, h: 8 + rand(i) * 4, awn: aw[i % 4] });
        i++;
      }
    }
  }
  return out;
})();

/** brick school (2 storeys) */
export const School: React.FC<{ mats: Mats; sink?: number }> = ({ mats, sink = 0 }) => (
  <group position={[176, -sink, 115]}>
    <mesh material={mats.brick} position={[0, 4.5, 0]} castShadow receiveShadow>
      <boxGeometry args={[40, 9, 22]} />
    </mesh>
    <mesh material={mats.stone} position={[0, 9.3, 0]}>
      <boxGeometry args={[40.6, 0.6, 22.6]} />
    </mesh>
    {[-15, -9, -3, 3, 9, 15].map((x) =>
      [2.6, 6.4].map((y) => (
        <mesh key={`${x}${y}`} position={[x, y, 11.03]} material={mats.wire}>
          <boxGeometry args={[2.6, 2.0, 0.08]} />
        </mesh>
      )),
    )}
  </group>
);

/* ---------------- vehicles + people ---------------- */
const CAR = ["#7a1f22", "#2c4f73", "#d8cfb5", "#3d5a40", "#1d1f22", "#9aa3a8", "#b5651d"];
/** late-1950s sedan (length along local z) */
export const Car: React.FC<{ position: [number, number, number]; yaw?: number; color?: string }> = ({ position, yaw = 0, color = "#7a1f22" }) => (
  <group position={position} rotation={[0, yaw, 0]}>
    <mesh position={[0, 0.62, 0]} castShadow>
      <boxGeometry args={[1.95, 0.6, 5.3]} />
      <meshStandardMaterial color={color} metalness={0.4} roughness={0.35} />
    </mesh>
    <mesh position={[0, 1.15, -0.25]} castShadow>
      <boxGeometry args={[1.7, 0.5, 2.5]} />
      <meshStandardMaterial color={color} metalness={0.4} roughness={0.35} />
    </mesh>
    <mesh position={[0, 1.15, -0.25]}>
      <boxGeometry args={[1.72, 0.36, 2.3]} />
      <meshStandardMaterial color="#2b3238" metalness={0.6} roughness={0.15} />
    </mesh>
    <mesh position={[0, 0.5, 2.67]}>
      <boxGeometry args={[1.9, 0.18, 0.08]} />
      <meshStandardMaterial color="#d8d8d8" metalness={0.9} roughness={0.2} />
    </mesh>
    {[
      [0.9, 1.7],
      [-0.9, 1.7],
      [0.9, -1.7],
      [-0.9, -1.7],
    ].map(([x, z], i) => (
      <mesh key={i} position={[x, 0.36, z]} rotation={[0, 0, Math.PI / 2]}>
        <cylinderGeometry args={[0.36, 0.36, 0.25, 16]} />
        <meshStandardMaterial color="#151515" roughness={0.8} />
      </mesh>
    ))}
  </group>
);
export const carColor = (i: number) => CAR[i % CAR.length];

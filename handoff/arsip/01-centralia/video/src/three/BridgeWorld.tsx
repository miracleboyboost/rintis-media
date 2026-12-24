import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { rand } from "../theme";
import { Water } from "./SgWorld";

/* =========================================================
   Paddy field terrain (1 unit = 1 m)
   ========================================================= */
const TEX = 2048;
const TILE = 640; // metres covered by one texture tile

type Plot = { x: number; y: number; w: number; h: number; kind: number };
const makePlots = () => {
  const plots: Plot[] = [];
  // irregular grid: strips of varying width, each split into plots
  let x = 0;
  let k = 0;
  while (x < TEX) {
    const w = 60 + rand(k * 7) * 120;
    let y = 0;
    while (y < TEX) {
      const h = 40 + rand(k * 13 + y) * 140;
      plots.push({ x, y, w: Math.min(w, TEX - x), h: Math.min(h, TEX - y), kind: Math.floor(rand(k * 17 + y * 3) * 10) });
      y += h;
      k++;
    }
    x += w;
  }
  return plots;
};

const paddyTextures = (() => {
  let cached: { map: THREE.CanvasTexture; rough: THREE.CanvasTexture } | null = null;
  return () => {
    if (cached) return cached;
    const plots = makePlots();
    const mk = () => {
      const c = document.createElement("canvas");
      c.width = TEX;
      c.height = TEX;
      return c;
    };
    const cMap = mk();
    const cR = mk();
    const m = cMap.getContext("2d")!;
    const r = cR.getContext("2d")!;
    // dike / soil base
    m.fillStyle = "#857552";
    m.fillRect(0, 0, TEX, TEX);
    r.fillStyle = "#f0f0f0";
    r.fillRect(0, 0, TEX, TEX);
    const greens = ["#5b7a35", "#66823a", "#718c40", "#55713a", "#7d9247", "#8a9a50", "#96a05a", "#62803d"];
    plots.forEach((p, i) => {
      const inset = 3; // dike width (px ~ 1 m)
      const water = p.kind === 0 || p.kind === 5;
      const harvested = p.kind === 7;
      if (water) {
        m.fillStyle = "#5d7480";
        r.fillStyle = "#6a6a6a";
      } else if (harvested) {
        m.fillStyle = "#a89263";
        r.fillStyle = "#e6e6e6";
      } else {
        m.fillStyle = greens[i % greens.length];
        r.fillStyle = "#dcdcdc";
      }
      m.fillRect(p.x + inset, p.y + inset, p.w - inset * 2, p.h - inset * 2);
      r.fillRect(p.x + inset, p.y + inset, p.w - inset * 2, p.h - inset * 2);
      // soft low-frequency mottling only (no 1px rows -> no moire / shimmer)
      if (!water) {
        for (let q = 0; q < (p.w * p.h) / 900; q++) {
          const v = rand(i * 999 + q) * 24 - 12;
          const rr = 6 + rand(q * 5 + i) * 14;
          const cx = p.x + rand(q + i) * p.w;
          const cy = p.y + rand(q * 3 + i) * p.h;
          const g = m.createRadialGradient(cx, cy, 0, cx, cy, rr);
          g.addColorStop(0, `rgba(${80 + v},${110 + v},${50 + v},0.22)`);
          g.addColorStop(1, "rgba(80,110,50,0)");
          m.fillStyle = g;
          m.fillRect(cx - rr, cy - rr, rr * 2, rr * 2);
        }
      } else {
        // sky reflection streaks
        m.globalAlpha = 0.12;
        m.fillStyle = "#9fb4c0";
        m.fillRect(p.x + inset, p.y + inset, p.w - inset * 2, (p.h - inset * 2) * 0.4);
        m.globalAlpha = 1;
      }
    });
    // farm tracks
    m.fillStyle = "#b8a77f";
    for (let i = 0; i < 6; i++) {
      const y = rand(i * 5) * TEX;
      m.fillRect(0, y, TEX, 5);
    }
    const map = new THREE.CanvasTexture(cMap);
    map.colorSpace = THREE.SRGBColorSpace;
    const rough = new THREE.CanvasTexture(cR);
    [map, rough].forEach((t) => {
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.anisotropy = 16;
    });
    cached = { map, rough };
    return cached;
  };
})();

export const Paddies: React.FC<{ size?: number; center?: [number, number] }> = ({ size = 12000, center = [0, 0] }) => {
  const mat = useMemo(() => {
    const { map, rough } = paddyTextures();
    const m2 = map.clone();
    const r2 = rough.clone();
    [m2, r2].forEach((t) => {
      t.needsUpdate = true;
      t.repeat.set(size / TILE, size / TILE);
    });
    return new THREE.MeshStandardMaterial({ map: m2, roughnessMap: r2, roughness: 1, metalness: 0, envMapIntensity: 0.8 });
  }, [size]);
  return (
    <mesh position={[center[0], 0, center[1]]} rotation={[-Math.PI / 2, 0, 0]} material={mat} receiveShadow>
      <planeGeometry args={[size, size]} />
    </mesh>
  );
};

/* =========================================================
   Trees (varied colour), village houses, roads, cars
   ========================================================= */
export const TreeLine: React.FC<{ points: [number, number][]; seed?: number; scale?: number }> = ({ points, seed = 1, scale = 1 }) => {
  const ref = useRef<THREE.InstancedMesh>(null);
  const trunk = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  const col = useMemo(() => new THREE.Color(), []);
  const palette = ["#3f6b2f", "#4d7a34", "#36602a", "#5a8538", "#2f5426"];
  useLayoutEffect(() => {
    const m = ref.current;
    const tr = trunk.current;
    if (!m || !tr) return;
    points.forEach(([x, z], i) => {
      const s = (0.55 + rand(i + seed) * 0.5) * scale;
      tmp.position.set(x, 5.2 * s, z);
      tmp.scale.set(s * (0.9 + rand(i * 3) * 0.3), s * (0.8 + rand(i * 5) * 0.5), s);
      tmp.rotation.set(0, rand(i) * 6, 0);
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
      col.set(palette[Math.floor(rand(i * 7 + seed) * palette.length)]);
      m.setColorAt(i, col);
      tmp.position.set(x, 2 * s, z);
      tmp.scale.set(s, s, s);
      tmp.updateMatrix();
      tr.setMatrixAt(i, tmp.matrix);
    });
    m.instanceMatrix.needsUpdate = true;
    tr.instanceMatrix.needsUpdate = true;
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
  });
  return (
    <>
      <instancedMesh ref={ref} args={[undefined, undefined, points.length]} castShadow receiveShadow>
        <icosahedronGeometry args={[3.2, 3]} />
        <meshStandardMaterial roughness={0.95} />
      </instancedMesh>
      <instancedMesh ref={trunk} args={[undefined, undefined, points.length]} castShadow>
        <cylinderGeometry args={[0.25, 0.35, 4, 6]} />
        <meshStandardMaterial color="#5b4630" roughness={1} />
      </instancedMesh>
    </>
  );
};

export const treesAlong = (x0: number, z0: number, x1: number, z1: number, spacing: number, jitter = 3, seed = 1): [number, number][] => {
  const len = Math.hypot(x1 - x0, z1 - z0);
  const n = Math.floor(len / spacing);
  const out: [number, number][] = [];
  for (let i = 0; i < n; i++) {
    if (rand(i * 11 + seed) < 0.15) continue;
    const u = i / n;
    out.push([x0 + (x1 - x0) * u + (rand(i + seed) - 0.5) * jitter, z0 + (z1 - z0) * u + (rand(i * 3 + seed) - 0.5) * jitter]);
  }
  return out;
};

export const Village: React.FC<{ cx: number; cz: number; n?: number; seed?: number; spread?: number }> = ({ cx, cz, n = 40, seed = 1, spread = 120 }) => {
  const walls = useRef<THREE.InstancedMesh>(null);
  const roofs = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  const pts = useMemo(
    () =>
      new Array(n).fill(0).map((_, i) => ({
        x: cx + (rand(i * 3 + seed) - 0.5) * spread,
        z: cz + (rand(i * 5 + seed) - 0.5) * spread * 0.6,
        w: 10 + rand(i * 7 + seed) * 6,
        d: 7 + rand(i * 9 + seed) * 3,
        h: 6 + Math.floor(rand(i * 13 + seed) * 2) * 3.2,
        r: rand(i + seed) > 0.5 ? 0 : Math.PI / 2,
      })),
    [cx, cz, n, seed, spread],
  );
  useLayoutEffect(() => {
    if (!walls.current || !roofs.current) return;
    pts.forEach((p, i) => {
      tmp.position.set(p.x, p.h / 2, p.z);
      tmp.rotation.set(0, p.r, 0);
      tmp.scale.set(p.w, p.h, p.d);
      tmp.updateMatrix();
      walls.current!.setMatrixAt(i, tmp.matrix);
      tmp.position.set(p.x, p.h + 1.4, p.z);
      tmp.rotation.set(0, p.r, 0);
      tmp.scale.set(p.w * 1.08, 2.8, p.d * 1.15);
      tmp.updateMatrix();
      roofs.current!.setMatrixAt(i, tmp.matrix);
    });
    walls.current.instanceMatrix.needsUpdate = true;
    roofs.current.instanceMatrix.needsUpdate = true;
  });
  const roofGeo = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(-0.5, -0.5);
    s.lineTo(0.5, -0.5);
    s.lineTo(0, 0.5);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, { depth: 1, bevelEnabled: false });
    g.translate(0, 0, -0.5);
    g.rotateY(Math.PI / 2);
    return g;
  }, []);
  return (
    <>
      <instancedMesh ref={walls} args={[undefined, undefined, n]} castShadow receiveShadow>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial color="#ece7dc" roughness={0.85} />
      </instancedMesh>
      <instancedMesh ref={roofs} args={[roofGeo, undefined, n]} castShadow>
        <meshStandardMaterial color="#3d434c" roughness={0.7} />
      </instancedMesh>
    </>
  );
};

export const Road: React.FC<{ x: number; z: number; len: number; rotY?: number; width?: number; t?: number; cars?: number }> = ({
  x,
  z,
  len,
  rotY = 0,
  width = 9,
  t = 0,
  cars = 6,
}) => (
  <group position={[x, 0.08, z]} rotation={[0, rotY, 0]}>
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[len, width]} />
      <meshStandardMaterial color="#4a4d52" roughness={0.9} />
    </mesh>
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
      <planeGeometry args={[len, 0.25]} />
      <meshBasicMaterial color="#e8e2c8" />
    </mesh>
    {new Array(cars).fill(0).map((_, i) => {
      const dir = i % 2 ? 1 : -1;
      const u = ((((t * 14 * dir) / len + rand(i)) % 1) + 1) % 1;
      return (
        <mesh key={i} position={[-len / 2 + u * len, 0.8, dir * 2.2]} castShadow>
          <boxGeometry args={[4.4, 1.5, 1.9]} />
          <meshStandardMaterial color={["#e5e7eb", "#1f2937", "#b91c1c", "#94a3b8", "#0f3b6e"][i % 5]} metalness={0.5} roughness={0.35} />
        </mesh>
      );
    })}
  </group>
);

export const Canal: React.FC<{ x: number; z: number; len: number; rotY?: number; width?: number; t: number }> = ({ x, z, len, rotY = 0, width = 14, t }) => (
  <group position={[x, 0, z]} rotation={[0, rotY, 0]}>
    <Water t={t} y={0.05} w={len} d={width} color="#4d6a66" rough={0.12} />
    {[-1, 1].map((s) => (
      <mesh key={s} position={[0, 0.06, (s * width) / 2]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[len, 1.5]} />
        <meshStandardMaterial color="#7d6f52" roughness={1} />
      </mesh>
    ))}
  </group>
);

/* =========================================================
   High-speed rail viaduct along +X at z = 0
   ========================================================= */
export const SPAN = 32;
export const DECK_Y = 22; // top of deck

const concrete = new THREE.MeshStandardMaterial({ color: "#c9c5bb", roughness: 0.82 });
const concreteDark = new THREE.MeshStandardMaterial({ color: "#aaa59b", roughness: 0.85 });
const steel = new THREE.MeshStandardMaterial({ color: "#8a929c", metalness: 0.85, roughness: 0.3 });

const trackTexCache: Record<number, THREE.Texture> = {};
/** ballast + sleepers + two rails, drawn into a mip-mapped texture (no sub-pixel geometry -> no shimmer) */
const trackTex = (len: number) => {
  const key = Math.round(len);
  if (trackTexCache[key]) return trackTexCache[key];
  const c = document.createElement("canvas");
  c.width = 64;
  c.height = 64;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = "#7d7a74";
  ctx.fillRect(0, 0, 64, 64);
  ctx.fillStyle = "#a7a39a";
  for (let x = 0; x < 64; x += 16) ctx.fillRect(x + 2, 6, 7, 52);
  ctx.fillStyle = "#5a5f66";
  ctx.fillRect(0, 18, 64, 4);
  ctx.fillRect(0, 42, 64, 4);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = THREE.RepeatWrapping;
  t.repeat.set(len / 2.4, 1);
  t.anisotropy = 16;
  trackTexCache[key] = t;
  return t;
};

const girderGeo = () => {
  const s = new THREE.Shape();
  // trapezoid box girder cross-section (z,y) with deck cantilevers
  s.moveTo(-6.5, 0);
  s.lineTo(6.5, 0);
  s.lineTo(6.5, -0.35);
  s.lineTo(3.4, -0.6);
  s.lineTo(2.6, -3.0);
  s.lineTo(-2.6, -3.0);
  s.lineTo(-3.4, -0.6);
  s.lineTo(-6.5, -0.35);
  s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: SPAN - 0.15, bevelEnabled: false });
  g.rotateY(Math.PI / 2); // extrude along +X
  g.translate(-(SPAN - 0.15) / 2, 0, 0);
  g.computeVertexNormals();
  return g;
};

export const Viaduct: React.FC<{
  from?: number;
  to?: number;
  pierH?: (x: number) => number;
  builtTo?: number; // x up to which girders exist (for construction scene)
  masts?: boolean;
}> = ({ from = -3000, to = 6000, pierH = () => DECK_Y - 4.6, builtTo, masts = true }) => {
  const n = Math.floor((to - from) / SPAN);
  const piers = useRef<THREE.InstancedMesh>(null);
  const caps = useRef<THREE.InstancedMesh>(null);
  const girders = useRef<THREE.InstancedMesh>(null);
  const mastRef = useRef<THREE.InstancedMesh>(null);
  const armRef = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  const gGeo = useMemo(() => girderGeo(), []);
  const pierGeo = useMemo(() => new RoundedBoxGeometry(2.6, 1, 6.5, 3, 0.9), []);
  const capGeo = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(-3.3, 0);
    s.lineTo(3.3, 0);
    s.lineTo(4.6, 1.6);
    s.lineTo(-4.6, 1.6);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, { depth: 3.4, bevelEnabled: false });
    g.translate(0, 0, -1.7);
    g.rotateY(Math.PI / 2);
    return g;
  }, []);
  const bt = builtTo ?? to;
  useLayoutEffect(() => {
    if (!piers.current || !caps.current || !girders.current) return;
    for (let i = 0; i <= n; i++) {
      const x = from + i * SPAN;
      const h = pierH(x);
      tmp.rotation.set(0, 0, 0);
      tmp.position.set(x, h / 2, 0);
      tmp.scale.set(1, h, 1);
      tmp.updateMatrix();
      piers.current.setMatrixAt(i, tmp.matrix);
      tmp.position.set(x, h, 0);
      tmp.scale.set(1, 1, 1);
      tmp.updateMatrix();
      caps.current.setMatrixAt(i, tmp.matrix);
      const gx = x + SPAN / 2;
      tmp.position.set(gx, DECK_Y, 0);
      tmp.scale.setScalar(gx + SPAN / 2 <= bt + 0.1 ? 1 : 0.00001);
      tmp.updateMatrix();
      girders.current.setMatrixAt(i, tmp.matrix);
    }
    piers.current.instanceMatrix.needsUpdate = true;
    caps.current.instanceMatrix.needsUpdate = true;
    girders.current.instanceMatrix.needsUpdate = true;
    if (mastRef.current && armRef.current) {
      let k = 0;
      for (let i = 0; i <= n; i += 2) {
        const x = from + i * SPAN + SPAN / 2;
        for (const s of [-1, 1]) {
          const ok = x <= bt;
          tmp.position.set(x, DECK_Y + 4.5, s * 5.8);
          tmp.rotation.set(0, 0, 0);
          tmp.scale.setScalar(ok ? 1 : 0.00001);
          tmp.updateMatrix();
          mastRef.current.setMatrixAt(k, tmp.matrix);
          tmp.position.set(x, DECK_Y + 8.3, s * 4.2);
          tmp.updateMatrix();
          armRef.current.setMatrixAt(k, tmp.matrix);
          k++;
        }
      }
      mastRef.current.instanceMatrix.needsUpdate = true;
      armRef.current.instanceMatrix.needsUpdate = true;
    }
  });
  const wireLen = Math.max(1, Math.min(bt, to) - from);
  return (
    <group>
      <instancedMesh ref={piers} args={[pierGeo, concrete, n + 1]} castShadow receiveShadow />
      <instancedMesh ref={caps} args={[capGeo, concreteDark, n + 1]} castShadow receiveShadow />
      <instancedMesh ref={girders} args={[gGeo, concrete, n + 1]} castShadow receiveShadow />
      {masts && (
        <>
          <instancedMesh ref={mastRef} args={[undefined, steel, Math.ceil((n + 1) / 2) * 2 + 2]} castShadow>
            <boxGeometry args={[0.35, 9, 0.35]} />
          </instancedMesh>
          <instancedMesh ref={armRef} args={[undefined, steel, Math.ceil((n + 1) / 2) * 2 + 2]}>
            <boxGeometry args={[0.2, 0.2, 3.4]} />
          </instancedMesh>
        </>
      )}
      {/* parapets + rails along the built length */}
      {[-6.3, 6.3].map((z) => (
        <mesh key={`p${z}`} position={[from + wireLen / 2, DECK_Y + 0.6, z]} material={concreteDark} castShadow>
          <boxGeometry args={[wireLen, 1.2, 0.3]} />
        </mesh>
      ))}
      {[-2.5, 2.5].map((z) => (
        <mesh key={`b${z}`} position={[from + wireLen / 2, DECK_Y + 0.17, z]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
          <planeGeometry args={[wireLen, 3.0]} />
          <meshStandardMaterial map={trackTex(wireLen)} roughness={0.9} metalness={0.2} />
        </mesh>
      ))}
    </group>
  );
};

/** girder launching gantry (bridge erecting machine) */
export const Gantry: React.FC<{ x: number; girderX: number; girderY: number }> = ({ x, girderX, girderY }) => (
  <group>
    <group position={[x, DECK_Y, 0]}>
      {[-4.5, 4.5].map((z) => (
        <mesh key={z} position={[0, 7, z]} castShadow>
          <boxGeometry args={[80, 3, 1.4]} />
          <meshStandardMaterial color="#f2b705" metalness={0.4} roughness={0.5} />
        </mesh>
      ))}
      {[-34, 0, 34].map((lx) =>
        [-4.5, 4.5].map((z) => (
          <mesh key={`${lx}${z}`} position={[lx, 2.7, z]} castShadow>
            <boxGeometry args={[1.2, 5.4, 1.2]} />
            <meshStandardMaterial color="#e0a800" metalness={0.4} roughness={0.5} />
          </mesh>
        )),
      )}
      {/* cross beams */}
      {[-30, -10, 10, 30].map((lx) => (
        <mesh key={`c${lx}`} position={[lx, 8.8, 0]} castShadow>
          <boxGeometry args={[1, 0.8, 10]} />
          <meshStandardMaterial color="#e0a800" metalness={0.4} roughness={0.5} />
        </mesh>
      ))}
    </group>
    {/* hanging girder + cables */}
    <group position={[girderX, girderY, 0]}>
      <mesh geometry={useMemo(() => girderGeo(), [])} material={concrete} castShadow />
      {[-12, 12].map((dx) =>
        [-2, 2].map((z) => (
          <mesh key={`${dx}${z}`} position={[dx, (DECK_Y + 7 - girderY) / 2, z]}>
            <cylinderGeometry args={[0.06, 0.06, DECK_Y + 7 - girderY, 6]} />
            <meshStandardMaterial color="#222" />
          </mesh>
        )),
      )}
    </group>
  </group>
);

/** cut-away earth block showing soft soil layers + piles (for the "why" diorama) */
export const SoilBlock: React.FC<{ w?: number; d?: number; depth?: number }> = ({ w = 160, d = 60, depth = 36 }) => {
  const tex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 256;
    const ctx = c.getContext("2d")!;
    const layers = [
      [0, 0.12, "#5b4a33"],
      [0.12, 0.55, "#7a7466"],
      [0.55, 0.8, "#8c8169"],
      [0.8, 1, "#9b8b6a"],
    ] as const;
    layers.forEach(([a, b, col]) => {
      ctx.fillStyle = col;
      ctx.fillRect(0, a * 256, 512, (b - a) * 256);
    });
    for (let i = 0; i < 9000; i++) {
      const v = rand(i) * 40 - 20;
      ctx.fillStyle = `rgba(${120 + v},${110 + v},${95 + v},0.35)`;
      ctx.fillRect(rand(i * 3) * 512, rand(i * 7) * 256, 3, 2);
    }
    // water table
    ctx.fillStyle = "rgba(90,140,170,0.35)";
    ctx.fillRect(0, 0.14 * 256, 512, 0.4 * 256);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }, []);
  return (
    <group>
      <mesh position={[0, -depth / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[w, depth, d]} />
        <meshStandardMaterial map={tex} roughness={1} />
      </mesh>
      {/* piles visible on the cut face */}
      {[-48, -16, 16, 48].map((x) =>
        [-1.6, 1.6].map((dz) => (
          <mesh key={`${x}${dz}`} position={[x + dz, -depth * 0.45, d / 2 + 0.6]}>
            <cylinderGeometry args={[0.9, 0.9, depth * 0.88, 16]} />
            <meshStandardMaterial color="#cfcac0" roughness={0.8} />
          </mesh>
        )),
      )}
      {[-48, -16, 16, 48].map((x) => (
        <mesh key={`f${x}`} position={[x, -1.2, d / 2 + 0.7]}>
          <boxGeometry args={[7, 2.4, 1.4]} />
          <meshStandardMaterial color="#bdb8ad" roughness={0.8} />
        </mesh>
      ))}
    </group>
  );
};

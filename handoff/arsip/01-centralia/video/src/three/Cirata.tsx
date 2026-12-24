import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { canvasTex, fbm, useImgTex } from "./DamWorld";
import { rand } from "../theme";

/* =========================================================
   Clean, stylised 3D (reference-grade tidiness): smooth shapes,
   soft flat colours, no noisy textures, nothing sub-pixel.
   1 unit = 1 m. Reservoir surface y = 0.
   ========================================================= */
const sstep = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** shoreline radius by angle (irregular lake) */
const shoreR = (a: number) => 1500 + 420 * Math.sin(a * 3 + 0.6) + 260 * Math.sin(a * 5 - 1.2) + 180 * Math.cos(a * 2);
export const H = (x: number, z: number) => {
  const r = Math.hypot(x, z);
  const a = Math.atan2(z, x);
  const s = shoreR(a);
  const land = sstep(s - 60, s + 380, r);
  const hills = 30 + 110 * fbm(x / 1600 + 3, z / 1600 - 2, 3) + 0.04 * Math.max(0, r - s - 400);
  return -18 + (hills + 18) * land;
};

/* ---------------- terrain: smooth vertex colours only ---------------- */
const terrainGeo = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => {
    if (g) return g;
    const ext = 9000;
    const seg = 360;
    const map = (u: number) => Math.sign(u) * Math.pow(Math.abs(u), 1.8) * ext;
    const pos: number[] = [];
    const col: number[] = [];
    const grass = new THREE.Color("#6fb24a");
    const grass2 = new THREE.Color("#4f9a3c");
    const sand = new THREE.Color("#d8c08a");
    const tmp = new THREE.Color();
    for (let j = 0; j <= seg; j++)
      for (let i = 0; i <= seg; i++) {
        const x = map((i / seg) * 2 - 1);
        const z = map((j / seg) * 2 - 1);
        const y = H(x, z);
        pos.push(x, y, z);
        tmp.copy(grass).lerp(grass2, sstep(0.4, 0.65, fbm(x / 900, z / 900, 2)));
        tmp.lerp(sand, 1 - sstep(1.5, 7, y)); // tidy shoreline band
        col.push(tmp.r, tmp.g, tmp.b);
      }
    const idx: number[] = [];
    for (let j = 0; j < seg; j++)
      for (let i = 0; i < seg; i++) {
        const a = j * (seg + 1) + i;
        idx.push(a, a + seg + 1, a + 1, a + 1, a + seg + 1, a + seg + 2);
      }
    g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
    g.setIndex(idx);
    g.computeVertexNormals();
    return g;
  };
})();

export const Terrain: React.FC = () => (
  <mesh geometry={terrainGeo()} receiveShadow>
    <meshStandardMaterial vertexColors roughness={0.95} />
  </mesh>
);

/** big, simple stylised trees on the hills (large => stable) */
export const Trees: React.FC<{ n?: number }> = ({ n = 260 }) => {
  const items = useMemo(() => {
    const out: [number, number, number, number][] = [];
    for (let i = 0; out.length < n && i < n * 20; i++) {
      const a = rand(i * 3) * Math.PI * 2;
      const r = shoreR(a) + 120 + rand(i * 7) * 1400;
      const x = Math.cos(a) * r;
      const z = Math.sin(a) * r;
      const y = H(x, z);
      if (y < 8) continue;
      out.push([x, y, z, 14 + rand(i * 11) * 12]);
    }
    return out;
  }, [n]);
  const crown = useRef<THREE.InstancedMesh>(null);
  const trunk = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const c = new THREE.Color();
    items.forEach(([x, y, z, s], i) => {
      m.compose(new THREE.Vector3(x, y + s * 0.95, z), new THREE.Quaternion(), new THREE.Vector3(s, s * 0.85, s));
      crown.current!.setMatrixAt(i, m);
      c.set(rand(i) > 0.5 ? "#3f8f3a" : "#2f7a35");
      crown.current!.setColorAt(i, c);
      m.compose(new THREE.Vector3(x, y + s * 0.3, z), new THREE.Quaternion(), new THREE.Vector3(s * 0.12, s * 0.6, s * 0.12));
      trunk.current!.setMatrixAt(i, m);
    });
    crown.current!.instanceMatrix.needsUpdate = true;
    trunk.current!.instanceMatrix.needsUpdate = true;
  });
  return (
    <>
      <instancedMesh ref={crown} args={[undefined, undefined, items.length]} castShadow>
        <icosahedronGeometry args={[0.6, 2]} />
        <meshStandardMaterial roughness={0.9} flatShading />
      </instancedMesh>
      <instancedMesh ref={trunk} args={[undefined, undefined, items.length]}>
        <cylinderGeometry args={[0.5, 0.7, 1, 8]} />
        <meshStandardMaterial color="#7a5a3c" roughness={1} />
      </instancedMesh>
    </>
  );
};

/* ---------------- clean water ---------------- */
export const Water: React.FC<{ t: number; size?: number; color?: string }> = ({ t, size = 14000, color = "#1b78a3" }) => {
  const nm = useImgTex("tex/waternormals.jpg", (x) => {
    x.wrapS = x.wrapT = THREE.RepeatWrapping;
    x.anisotropy = 16;
  });
  if (nm) {
    nm.repeat.set(size / 60, size / 60);
    nm.offset.set(t * 0.004, t * 0.007);
  }
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
      <planeGeometry args={[size, size]} />
      <meshStandardMaterial color={color} roughness={0.22} metalness={0.05} normalMap={nm ?? undefined} normalScale={new THREE.Vector2(0.12, 0.12)} envMapIntensity={0.35} />
    </mesh>
  );
};

/* ---------------- solar islands ---------------- */
const panelTex = () =>
  canvasTex("pvClean", 256, (ctx, n) => {
    // 6 x 2 cells per panel, 2 panels side by side in a tile (soft, low-contrast grid => no moire)
    ctx.fillStyle = "#9fb0c2";
    ctx.fillRect(0, 0, n, n);
    const cols = 12;
    const rows = 4;
    const cw = n / cols;
    const ch = n / rows;
    for (let i = 0; i < cols; i++)
      for (let j = 0; j < rows; j++) {
        ctx.fillStyle = "#1f3b66";
        ctx.fillRect(i * cw + 2, j * ch + 2, cw - 3, ch - 3);
      }
    const g = ctx.createLinearGradient(0, 0, n, n);
    g.addColorStop(0, "rgba(255,255,255,0.10)");
    g.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, n, n);
  });

export type Island = { x: number; z: number; w: number; d: number };
export const ISLANDS: Island[] = [
  { x: -620, z: -360, w: 520, d: 300 },
  { x: -40, z: -380, w: 520, d: 300 },
  { x: 540, z: -340, w: 480, d: 300 },
  { x: -600, z: 60, w: 520, d: 320 },
  { x: -20, z: 40, w: 520, d: 320 },
  { x: 560, z: 80, w: 480, d: 320 },
  { x: -300, z: 480, w: 520, d: 300 },
  { x: 300, z: 500, w: 480, d: 300 },
];
const ROW = 7.2; // row pitch (panel row + walkway float)
export const TILT = 0.21; // ~12 degrees, facing +z

const plateTex = () =>
  canvasTex("pvPlate", 256, (ctx, n) => {
    ctx.fillStyle = "#24477a";
    ctx.fillRect(0, 0, n, n);
    ctx.fillStyle = "rgba(225,232,238,0.45)";
    for (let y = 0; y < n; y += 16) ctx.fillRect(0, y, n, 2);
  });
/** whole island as one textured plate: rows drawn into a mip-mapped texture => no shimmer from far away */
export const IslandPlates: React.FC<{ islands?: Island[]; highlight?: number }> = ({ islands = ISLANDS, highlight = 0 }) => (
  <group>
    {islands.map((is, i) => {
      const t = plateTex().clone();
      t.needsUpdate = true;
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.repeat.set(1, is.d / (ROW * 16));
      return (
        <group key={i}>
          <mesh position={[is.x, 1.2, is.z]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
            <planeGeometry args={[is.w, is.d]} />
            <meshStandardMaterial map={t} roughness={0.45} metalness={0.1} envMapIntensity={0.4} emissive="#ffc21a" emissiveIntensity={highlight * 0.25} />
          </mesh>
        </group>
      );
    })}
  </group>
);

export const SolarIslands: React.FC<{ islands?: Island[]; highlight?: number }> = ({ islands = ISLANDS, highlight = 0 }) => {
  const rows = useMemo(() => {
    const out: { x: number; z: number; w: number }[] = [];
    islands.forEach((is) => {
      const n = Math.floor(is.d / ROW);
      for (let k = 0; k < n; k++) out.push({ x: is.x, z: is.z - is.d / 2 + (k + 0.5) * ROW, w: is.w });
    });
    return out;
  }, [islands]);
  const pv = useRef<THREE.InstancedMesh>(null);
  const fl = useRef<THREE.InstancedMesh>(null);
  const tex = useMemo(() => {
    const t = panelTex().clone();
    t.needsUpdate = true;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(1, 1);
    return t;
  }, []);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(TILT, 0, 0));
    rows.forEach((r, i) => {
      m.compose(new THREE.Vector3(r.x, 0.85, r.z), q, new THREE.Vector3(r.w, 1, 1));
      pv.current!.setMatrixAt(i, m);
      m.compose(new THREE.Vector3(r.x, 0.18, r.z), new THREE.Quaternion(), new THREE.Vector3(r.w, 1, 1));
      fl.current!.setMatrixAt(i, m);
    });
    pv.current!.instanceMatrix.needsUpdate = true;
    fl.current!.instanceMatrix.needsUpdate = true;
  });
  // world-scaled UVs: one texture tile = 2 panels (2.3 m wide)
  const pvGeo = useMemo(() => {
    const g = new THREE.BoxGeometry(1, 0.06, 6.5);
    const uv = g.attributes.uv;
    const p = g.attributes.position;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, (p.getX(i) + 0.5) * 220, (p.getZ(i) / 6.5 + 0.5) * 2);
    return g;
  }, []);
  // scale the u repeat per instance isn't possible; use a large fixed width count matching ~500 m rows
  return (
    <group>
      <instancedMesh ref={fl} args={[undefined, undefined, rows.length]} receiveShadow>
        <boxGeometry args={[1, 0.36, 7.0]} />
        <meshStandardMaterial color="#dfe4e8" roughness={0.7} />
      </instancedMesh>
      <instancedMesh ref={pv} args={[pvGeo, undefined, rows.length]} castShadow receiveShadow>
        <meshStandardMaterial map={tex} color="#c9d6ea" roughness={0.5} metalness={0.05} envMapIntensity={0.25} emissive="#ffc21a" emissiveIntensity={highlight * 0.25} />
      </instancedMesh>
    </group>
  );
};

/* ---------------- close-up float module (HDPE float + panel) ---------------- */
const rounded = (w: number, h: number, d: number, r: number) => {
  const s = new THREE.Shape();
  s.moveTo(-w / 2 + r, -d / 2);
  s.lineTo(w / 2 - r, -d / 2);
  s.quadraticCurveTo(w / 2, -d / 2, w / 2, -d / 2 + r);
  s.lineTo(w / 2, d / 2 - r);
  s.quadraticCurveTo(w / 2, d / 2, w / 2 - r, d / 2);
  s.lineTo(-w / 2 + r, d / 2);
  s.quadraticCurveTo(-w / 2, d / 2, -w / 2, d / 2 - r);
  s.lineTo(-w / 2, -d / 2 + r);
  s.quadraticCurveTo(-w / 2, -d / 2, -w / 2 + r, -d / 2);
  const g = new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: true, bevelSize: 0.04, bevelThickness: 0.04, bevelSegments: 3, curveSegments: 8 });
  g.rotateX(-Math.PI / 2);
  return g;
};
const FLOAT = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => (g ??= rounded(1.3, 0.32, 1.25, 0.18));
})();
const singlePanel = () =>
  canvasTex("pvSingle", 256, (ctx, n) => {
    ctx.fillStyle = "#cfd6dc";
    ctx.fillRect(0, 0, n, n);
    const cols = 6;
    const rows = 10;
    for (let i = 0; i < cols; i++)
      for (let j = 0; j < rows; j++) {
        ctx.fillStyle = "#1d3a66";
        ctx.fillRect(8 + i * ((n - 16) / cols) + 1, 8 + j * ((n - 16) / rows) + 1, (n - 16) / cols - 2, (n - 16) / rows - 2);
      }
  });

/** grid of float modules; `assemble` (0..1) brings modules in and locks them */
export const FloatArray: React.FC<{ nx?: number; nz?: number; assemble?: number; glow?: number; position?: [number, number, number]; t?: number }> = ({
  nx = 8,
  nz = 5,
  assemble = 1,
  glow = 0,
  position = [0, 0, 0],
  t = 0,
}) => {
  const tex = useMemo(() => singlePanel(), []);
  const mods = [];
  for (let i = 0; i < nx; i++)
    for (let j = 0; j < nz; j++) {
      const k = (i * nz + j) / (nx * nz);
      const a = Math.min(1, Math.max(0, assemble * 1.6 - k * 0.6));
      const off = (1 - a) * 6;
      const x = (i - (nx - 1) / 2) * 1.42 + off * (i % 2 ? 1 : -1);
      const z = (j - (nz - 1) / 2) * 2.05;
      const bob = Math.sin(t * 1.3 + i * 0.6 + j) * 0.03;
      mods.push(
        <group key={`${i}-${j}`} position={[x, bob, z]}>
          <mesh geometry={FLOAT()} position={[0, -0.1, 0]} castShadow receiveShadow>
            <meshStandardMaterial color="#eef1f3" roughness={0.55} emissive="#ffc21a" emissiveIntensity={glow * 0.35} />
          </mesh>
          {/* walkway float between rows */}
          <mesh position={[0, -0.05, 1.03]} receiveShadow>
            <boxGeometry args={[1.3, 0.22, 0.7]} />
            <meshStandardMaterial color="#e2e6e9" roughness={0.6} />
          </mesh>
          {/* tilted panel */}
          <group position={[0, 0.45, -0.05]} rotation={[TILT, 0, 0]}>
            <mesh castShadow receiveShadow>
              <boxGeometry args={[1.12, 0.04, 1.95]} />
              <meshStandardMaterial color="#b9c1c7" metalness={0.6} roughness={0.35} />
            </mesh>
            <mesh position={[0, 0.022, 0]} rotation={[-Math.PI / 2, 0, 0]}>
              <planeGeometry args={[1.08, 1.9]} />
              <meshStandardMaterial map={tex} roughness={0.18} metalness={0.4} />
            </mesh>
          </group>
          {/* rear support leg */}
          <mesh position={[0, 0.3, -0.75]}>
            <boxGeometry args={[0.9, 0.32, 0.06]} />
            <meshStandardMaterial color="#d7dcdf" roughness={0.6} />
          </mesh>
        </group>,
      );
    }
  return <group position={position}>{mods}</group>;
};

/* ---------------- cut-away diagram: island, mooring lines, anchors ---------------- */
export const MooringCutaway: React.FC<{ k: number; t: number }> = ({ k, t }) => {
  const depth = 22;
  const W = 120;
  return (
    <group>
      {/* water as an aquarium-style back wall + floor tint (always reads clearly) */}
      <mesh position={[0, -depth / 2, -32]}>
        <planeGeometry args={[W * 1.6, depth]} />
        <meshBasicMaterial color="#1a78ad" toneMapped={false} />
      </mesh>
      <mesh position={[0, -0.05, -1]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[W * 1.6, 62]} />
        <meshBasicMaterial color="#5cb8dc" transparent opacity={0.35} toneMapped={false} depthWrite={false} />
      </mesh>
      {/* reservoir bed */}
      <mesh position={[0, -depth - 4, 0]} receiveShadow>
        <boxGeometry args={[W, 8, 60]} />
        <meshStandardMaterial color="#b9895a" roughness={1} />
      </mesh>
      <mesh position={[0, -depth - 9, 0]}>
        <boxGeometry args={[W, 2, 60]} />
        <meshStandardMaterial color="#8d6a48" roughness={1} />
      </mesh>
      {/* island (row slab) */}
      {Array.from({ length: 8 }).map((_, i) => (
        <group key={i} position={[(i - 3.5) * 7.2, Math.sin(t + i) * 0.05, 0]}>
          <mesh position={[0, 0.18, 0]}>
            <boxGeometry args={[6.6, 0.36, 40]} />
            <meshStandardMaterial color="#e8ebee" roughness={0.6} />
          </mesh>
          <mesh position={[0.4, 0.9, 0]} rotation={[0, 0, -TILT]}>
            <boxGeometry args={[4.6, 0.08, 40]} />
            <meshStandardMaterial color="#1f3b66" roughness={0.3} metalness={0.4} />
          </mesh>
        </group>
      ))}
      {/* mooring lines + concrete anchors (drawn progressively) */}
      {[-1, 1].map((s) =>
        [-1, 1].map((sz) => {
          const top = new THREE.Vector3(s * 29, 0, sz * 18);
          const bot = new THREE.Vector3(s * 52, -depth, sz * 24);
          const end = top.clone().lerp(bot, k);
          const mid = top.clone().add(end).multiplyScalar(0.5);
          const len = top.distanceTo(end);
          const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), end.clone().sub(top).normalize());
          return (
            <group key={`${s}${sz}`}>
              {k > 0.01 && (
                <mesh position={mid} quaternion={q}>
                  <cylinderGeometry args={[0.6, 0.6, len, 10]} />
                  <meshBasicMaterial color="#ff8a1f" toneMapped={false} />
                </mesh>
              )}
              <mesh position={[bot.x, -depth + 1.2, bot.z]} castShadow>
                <boxGeometry args={[4, 2.4, 4]} />
                <meshStandardMaterial color="#9aa0a4" roughness={0.9} />
              </mesh>
            </group>
          );
        }),
      )}
    </group>
  );
};

/* ---------------- shore: inverter platform, substation, tower, cable ---------------- */
const onLand = (a: number, extra: number): [number, number] => {
  const r = shoreR(a) + extra;
  return [Math.cos(a) * r, Math.sin(a) * r];
};
export const SHORE: [number, number] = onLand(0.42, 170);
export const VILLAGE: [number, number] = onLand(0.62, 520);
export const Substation: React.FC<{ position?: [number, number, number] }> = ({ position = [SHORE[0], 0, SHORE[1]] }) => {
  const y = H(position[0], position[2]);
  return (
    <group position={[position[0], y, position[2]]}>
      <mesh position={[0, 0.3, 0]} receiveShadow>
        <boxGeometry args={[70, 0.6, 46]} />
        <meshStandardMaterial color="#c9ccc8" roughness={0.9} />
      </mesh>
      {[-20, 0, 20].map((x) => (
        <group key={x} position={[x, 0.6, -6]}>
          <mesh position={[0, 3, 0]} castShadow>
            <boxGeometry args={[9, 6, 6]} />
            <meshStandardMaterial color="#7f8a8f" roughness={0.6} metalness={0.3} />
          </mesh>
          {[-2.5, 0, 2.5].map((dx) => (
            <mesh key={dx} position={[dx, 7.2, 0]} castShadow>
              <cylinderGeometry args={[0.45, 0.6, 2.6, 12]} />
              <meshStandardMaterial color="#a9542f" roughness={0.6} />
            </mesh>
          ))}
        </group>
      ))}
      <mesh position={[0, 4, 14]} castShadow>
        <boxGeometry args={[30, 8, 12]} />
        <meshStandardMaterial color="#eef0ee" roughness={0.7} />
      </mesh>
      <mesh position={[0, 8.4, 14]}>
        <boxGeometry args={[31, 0.8, 13]} />
        <meshStandardMaterial color="#0b4f6c" roughness={0.6} />
      </mesh>
      <Tower position={[48, 0, -6]} />
      <Tower position={[140, H(position[0] + 140, position[2] - 30) - y, -30]} />
    </group>
  );
};

/** chunky transmission tower (thick members => stable) */
export const Tower: React.FC<{ position: [number, number, number] }> = ({ position }) => (
  <group position={position}>
    {[-1, 1].map((sx) =>
      [-1, 1].map((sz) => (
        <mesh key={`${sx}${sz}`} position={[sx * 2.2, 14, sz * 2.2]} rotation={[sz * -0.08, 0, sx * 0.08]} castShadow>
          <boxGeometry args={[0.7, 30, 0.7]} />
          <meshStandardMaterial color="#9aa4aa" roughness={0.5} metalness={0.5} />
        </mesh>
      )),
    )}
    {[10, 20, 28].map((y, i) => (
      <mesh key={y} position={[0, y, 0]} castShadow>
        <boxGeometry args={[i === 2 ? 14 : 10 - i * 2, 0.7, 0.7]} />
        <meshStandardMaterial color="#9aa4aa" roughness={0.5} metalness={0.5} />
      </mesh>
    ))}
  </group>
);

/** glowing route of the underwater cable from the islands to shore */
export const CableRoute: React.FC<{ k: number; t: number }> = ({ k, t }) => {
  const pts = useMemo(
    () =>
      new THREE.CatmullRomCurve3([
        new THREE.Vector3(800, 0.6, 80),
        new THREE.Vector3((800 + SHORE[0]) / 2 + 60, 0.6, (80 + SHORE[1]) / 2 - 40),
        new THREE.Vector3(SHORE[0] - 60, 0.6, SHORE[1] - 20),
        new THREE.Vector3(SHORE[0], H(SHORE[0], SHORE[1]) + 1, SHORE[1]),
      ]),
    [],
  );
  if (k <= 0) return null;
  const geo = new THREE.TubeGeometry(pts, 120, 3.2, 10, false);
  geo.setDrawRange(0, Math.floor(geo.index!.count * k / 6) * 6);
  return (
    <group>
      <mesh geometry={geo}>
        <meshBasicMaterial color="#ffc21a" toneMapped={false} />
      </mesh>
      {/* energy pulses */}
      {[0, 1, 2, 3].map((i) => {
        const u = ((t * 0.22 + i / 4) % 1) * k;
        const p = pts.getPointAt(u);
        return (
          <mesh key={i} position={p}>
            <sphereGeometry args={[7, 16, 12]} />
            <meshBasicMaterial color="#fff2b0" toneMapped={false} transparent opacity={0.9} />
          </mesh>
        );
      })}
    </group>
  );
};

/* ---------------- PLTA Cirata dam ---------------- */
const DA = -2.39;
export const DAM = { x: Math.cos(DA) * (shoreR(DA) - 20), z: Math.sin(DA) * (shoreR(DA) - 20), rot: -DA - Math.PI / 2 };
export const HydroDam: React.FC = () => {
  const y = 0;
  return (
    <group position={[DAM.x, y, DAM.z]} rotation={[0, DAM.rot, 0]}>
      {/* curved-ish rockfill/concrete face simplified to a clean wedge */}
      <mesh position={[0, -2, 0]} castShadow receiveShadow>
        <boxGeometry args={[460, 34, 26]} />
        <meshStandardMaterial color="#cfd2cf" roughness={0.85} />
      </mesh>
      <mesh position={[0, 15.5, 0]}>
        <boxGeometry args={[462, 1.2, 14]} />
        <meshStandardMaterial color="#8d9296" roughness={0.8} />
      </mesh>
      {/* spillway gates */}
      {Array.from({ length: 6 }).map((_, i) => (
        <mesh key={i} position={[-60 + i * 24, 20, 2]} castShadow>
          <boxGeometry args={[4, 10, 16]} />
          <meshStandardMaterial color="#e9ebe8" roughness={0.7} />
        </mesh>
      ))}
      {/* powerhouse below */}
      <mesh position={[120, -10, -60]} castShadow receiveShadow>
        <boxGeometry args={[90, 22, 40]} />
        <meshStandardMaterial color="#eef0ee" roughness={0.7} />
      </mesh>
      <mesh position={[120, 1.6, -60]}>
        <boxGeometry args={[92, 1.2, 42]} />
        <meshStandardMaterial color="#0b4f6c" roughness={0.6} />
      </mesh>
      {/* penstocks */}
      {[-25, -8, 8, 25].map((x) => (
        <mesh key={x} position={[120 + x, -2, -28]} rotation={[0.9, 0, 0]} castShadow>
          <cylinderGeometry args={[3, 3, 40, 18]} />
          <meshStandardMaterial color="#5e6b73" roughness={0.5} metalness={0.4} />
        </mesh>
      ))}
    </group>
  );
};

/* ---------------- clean stylised houses (village) ---------------- */
const WALL = ["#f4efe6", "#e8f1e8", "#f6e3d6", "#e3edf4", "#f5ecc8"];
export const Village: React.FC<{ cx: number; cz: number; n?: number; lit?: number }> = ({ cx, cz, n = 70, lit = 0 }) => {
  const items = useMemo(() => {
    const out: { x: number; z: number; r: number; c: string; s: number }[] = [];
    for (let i = 0; out.length < n && i < n * 10; i++) {
      const x = cx + (Math.floor(i % 10) - 5) * 24 + (rand(i) - 0.5) * 6;
      const z = cz + (Math.floor(i / 10) - 4) * 26 + (rand(i * 3) - 0.5) * 6;
      out.push({ x, z, r: Math.round(rand(i * 5) * 3) * (Math.PI / 2), c: WALL[Math.floor(rand(i * 7) * WALL.length)], s: 0.9 + rand(i * 9) * 0.3 });
    }
    return out;
  }, [cx, cz, n]);
  const roof = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(-6.2, 0);
    s.lineTo(0, 4);
    s.lineTo(6.2, 0);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, { depth: 13, bevelEnabled: false });
    g.translate(0, 0, -6.5);
    return g;
  }, []);
  return (
    <group>
      {items.map((h, i) => {
        const y = H(h.x, h.z);
        return (
          <group key={i} position={[h.x, y, h.z]} rotation={[0, h.r, 0]} scale={h.s}>
            <mesh position={[0, 3, 0]} castShadow receiveShadow>
              <boxGeometry args={[11, 6, 12]} />
              <meshStandardMaterial color={h.c} roughness={0.85} />
            </mesh>
            <mesh geometry={roof} position={[0, 6, 0]} castShadow>
              <meshStandardMaterial color={i % 3 ? "#c4552f" : "#a8452a"} roughness={0.8} />
            </mesh>
            {/* windows: dark by day, warm when lit */}
            {[-3, 3].map((x) => (
              <mesh key={x} position={[x, 3.2, 6.02]}>
                <planeGeometry args={[2.2, 1.8]} />
                <meshStandardMaterial color={lit > 0 ? "#ffd27a" : "#2d3d4a"} emissive="#ffc35a" emissiveIntensity={lit * 1.4} />
              </mesh>
            ))}
            <mesh position={[0, 1.6, 6.02]}>
              <planeGeometry args={[1.8, 3.2]} />
              <meshStandardMaterial color="#7a4e32" roughness={0.7} />
            </mesh>
          </group>
        );
      })}
    </group>
  );
};

/* ---------------- football pitch (scale reference) ---------------- */
export const Pitch: React.FC<{ position: [number, number, number]; k?: number }> = ({ position, k = 1 }) => {
  const tex = useMemo(
    () =>
      canvasTex("pitch", 512, (ctx, n) => {
        for (let i = 0; i < 10; i++) {
          ctx.fillStyle = i % 2 ? "#4f9f3e" : "#5aab46";
          ctx.fillRect((i * n) / 10, 0, n / 10, n);
        }
        ctx.strokeStyle = "#f4f6f2";
        ctx.lineWidth = 8;
        ctx.strokeRect(14, 14, n - 28, n - 28);
        ctx.beginPath();
        ctx.moveTo(n / 2, 14);
        ctx.lineTo(n / 2, n - 14);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(n / 2, n / 2, 60, 0, Math.PI * 2);
        ctx.stroke();
        ctx.strokeRect(14, n / 2 - 110, 80, 220);
        ctx.strokeRect(n - 94, n / 2 - 110, 80, 220);
      }),
    [],
  );
  return (
    <mesh position={position} rotation={[-Math.PI / 2, 0, 0]} scale={[k, k, 1]}>
      <planeGeometry args={[105, 68]} />
      <meshStandardMaterial map={tex} roughness={0.9} />
    </mesh>
  );
};

/* ---------------- simple 3D arrows (evaporation / heat) ---------------- */
export const WavyArrow: React.FC<{ position: [number, number, number]; color: string; h?: number; t: number; k?: number; down?: boolean }> = ({ position, color, h = 6, t, k = 1, down = false }) => {
  const pts = useMemo(() => {
    const out: THREE.Vector3[] = [];
    for (let i = 0; i <= 20; i++) {
      const u = i / 20;
      out.push(new THREE.Vector3(Math.sin(u * Math.PI * 3) * h * 0.08, u * h, 0));
    }
    return new THREE.CatmullRomCurve3(out);
  }, [h]);
  const geo = useMemo(() => new THREE.TubeGeometry(pts, 40, h * 0.025, 8, false), [pts, h]);
  const rise = ((t * 0.6) % 1) * 0.6;
  if (k <= 0.01) return null;
  return (
    <group position={[position[0], position[1] + (down ? -rise : rise), position[2]]} rotation={[0, 0, down ? Math.PI : 0]} scale={k}>
      <mesh geometry={geo}>
        <meshBasicMaterial color={color} toneMapped={false} transparent opacity={0.9} />
      </mesh>
      <mesh position={[0, h + h * 0.06, 0]}>
        <coneGeometry args={[h * 0.07, h * 0.14, 16]} />
        <meshBasicMaterial color={color} toneMapped={false} />
      </mesh>
    </group>
  );
};

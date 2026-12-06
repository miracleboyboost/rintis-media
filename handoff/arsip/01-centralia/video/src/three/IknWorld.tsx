import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { canvasTex, fbm, forestColorTex, forestNormalTex } from "./DamWorld";
import { rand } from "../theme";

/* =========================================================
   1 unit = 1 m. KIPP (core government area) centred at origin, plateau y = 0.
   Istana Garuda at origin facing +z (ceremony plaza toward +z).
   ========================================================= */
const sstep = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** city footprint mask (1 = flattened urban core) */
const cityMask = (x: number, z: number) => {
  const dx = Math.max(0, Math.abs(x) - 520);
  const dz = Math.max(0, z < 0 ? -z - 380 : z - 1300);
  return 1 - sstep(0, 260, Math.hypot(dx, dz));
};
/** solar farm terrace (cleared hillside) */
export const SOLAR = { x: 1500, z: 300, w: 520, d: 380 };
const solarMask = (x: number, z: number) => {
  const dx = Math.max(0, Math.abs(x - SOLAR.x) - SOLAR.w / 2);
  const dz = Math.max(0, Math.abs(z - SOLAR.z) - SOLAR.d / 2);
  return 1 - sstep(0, 80, Math.hypot(dx, dz));
};

export const H = (x: number, z: number) => {
  const r = 1 - Math.abs(2 * fbm(x / 1400 + 2, z / 1400 - 3, 4) - 1);
  let h = -20 + 110 * fbm(x / 1800 + 7, z / 1800 + 1, 5) + 70 * r * r + 22 * (fbm(x / 260, z / 260, 3) - 0.5);
  h = h * (1 - cityMask(x, z));
  const sm = solarMask(x, z);
  h = h + (55 - h) * sm;
  return h;
};

/* ---------------- terrain ---------------- */
const terrainGeo = (() => {
  const cache: Record<string, THREE.BufferGeometry> = {};
  return (cx: number, cz: number, ext: number, seg: number, power: number) => {
    const key = [cx, cz, ext, seg, power].join("|");
    if (cache[key]) return cache[key];
    const pos: number[] = [];
    const col: number[] = [];
    const uv: number[] = [];
    const map = (u: number) => Math.sign(u) * Math.pow(Math.abs(u), power) * ext;
    const forest = new THREE.Color("#2b4424");
    const forest2 = new THREE.Color("#3f5a2a");
    const lawn = new THREE.Color("#4a6631");
    const soil = new THREE.Color("#9a5d3a");
    const tmp = new THREE.Color();
    for (let j = 0; j <= seg; j++)
      for (let i = 0; i <= seg; i++) {
        const x = cx + map((i / seg) * 2 - 1);
        const z = cz + map((j / seg) * 2 - 1);
        const y = H(x, z);
        pos.push(x, y, z);
        uv.push(x / 220, z / 220);
        tmp.copy(forest).lerp(forest2, sstep(0.35, 0.7, fbm(x / 700, z / 700, 4)));
        const cm = cityMask(x, z);
        // red laterite soil ring around the urban core (construction edge) and on the solar terrace
        tmp.lerp(soil, solarMask(x, z) * 0.55);
        tmp.lerp(lawn, sstep(0.85, 1, cm) * 0.6);
        col.push(tmp.r, tmp.g, tmp.b);
      }
    const idx: number[] = [];
    for (let j = 0; j < seg; j++)
      for (let i = 0; i < seg; i++) {
        const a = j * (seg + 1) + i;
        idx.push(a, a + seg + 1, a + 1, a + 1, a + seg + 1, a + seg + 2);
      }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(idx);
    g.computeVertexNormals();
    cache[key] = g;
    return g;
  };
})();

export const Terrain: React.FC = () => {
  const geo = useMemo(() => terrainGeo(0, 300, 14000, 420, 2.0), []);
  const map = useMemo(() => forestColorTex(), []);
  const nmap = useMemo(() => forestNormalTex(), []);
  return (
    <mesh geometry={geo}>
      <meshStandardMaterial vertexColors map={map} normalMap={nmap} normalScale={new THREE.Vector2(1, 1)} roughness={0.95} />
    </mesh>
  );
};

/* ---------------- materials / textures ---------------- */
const stoneTex = () =>
  canvasTex("stoneIkn", 512, (ctx, n) => {
    ctx.fillStyle = "#a69d8e";
    ctx.fillRect(0, 0, n, n);
    const img = ctx.getImageData(0, 0, n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const k = (fbm(x / 40, y / 40, 4) - 0.5) * 22 + (fbm(x / 4, y / 4, 2) - 0.5) * 8;
        img.data[i] += k;
        img.data[i + 1] += k;
        img.data[i + 2] += k * 0.9;
      }
    ctx.putImageData(img, 0, 0);
    ctx.fillStyle = "rgba(90,80,64,0.18)";
    for (let y = 0; y < n; y += 64) ctx.fillRect(0, y, n, 3);
    for (let y = 0; y < n; y += 64) for (let x = (y / 64) % 2 ? 0 : 64; x < n; x += 128) ctx.fillRect(x, y, 3, 64);
  });
const pavingTex = () =>
  canvasTex("paving", 512, (ctx, n) => {
    ctx.fillStyle = "#8f887c";
    ctx.fillRect(0, 0, n, n);
    for (let y = 0; y < n; y += 32)
      for (let x = 0; x < n; x += 32) {
        const k = rand(x * 3 + y * 7) * 18 - 9;
        ctx.fillStyle = `rgb(${145 + k},${138 + k},${126 + k})`;
        ctx.fillRect(x + 1, y + 1, 30, 30);
      }
    ctx.fillStyle = "rgba(120,110,95,0.35)";
    ctx.fillRect(0, n / 2 - 6, n, 12);
  });
const facadeTex = (key: string, glass: string, fin: string) =>
  canvasTex("facade" + key, 256, (ctx, n) => {
    ctx.fillStyle = glass;
    ctx.fillRect(0, 0, n, n);
    // floor slabs
    ctx.fillStyle = "#cfcac0";
    for (let y = 0; y < n; y += 32) ctx.fillRect(0, y, n, 4);
    // vertical fins (wide enough to stay stable)
    ctx.fillStyle = fin;
    for (let x = 0; x < n; x += 32) ctx.fillRect(x, 0, 9, n);
    // reflections
    const g = ctx.createLinearGradient(0, 0, n, n);
    g.addColorStop(0, "rgba(255,255,255,0.10)");
    g.addColorStop(0.5, "rgba(255,255,255,0)");
    g.addColorStop(1, "rgba(255,255,255,0.08)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, n, n);
  });

/* ---------------- ISTANA GARUDA ---------------- */
const GOLD = new THREE.Color("#6e4a22");
const PATINA = new THREE.Color("#2c4f43");

/** metal plate (bilah): flat, slightly curved, tapering tip. base at origin, length along +y, face normal +z */
const bladeGeo = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => {
    if (g) return g;
    const geo = new THREE.BoxGeometry(1, 1, 1, 1, 8, 1);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const k = p.getY(i) + 0.5;
      p.setX(i, p.getX(i) * (1 - 0.5 * k * k));
      p.setZ(i, p.getZ(i) + 0.22 * Math.sin(Math.PI * k));
    }
    geo.translate(0, 0.5, 0);
    geo.computeVertexNormals();
    g = geo;
    return g;
  };
})();

type Blade = { m: THREE.Matrix4; shade: number };
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

/** wing surface for one side (side = ±1); u: root->tip, v: leading (top) -> trailing (bottom) */
const wingP = (side: number, u: number, v: number) => {
  const top = V(8 + 58 * u, 50 + 22 * u + 9 * Math.sin(Math.PI * u), -2 - 20 * Math.pow(u, 1.4));
  const bot = V(8 + 50 * Math.pow(u, 0.85), 22 + 46 * Math.pow(u, 1.3) - 5 * Math.sin(Math.PI * u), -4 - 18 * Math.pow(u, 1.4));
  const p = top.clone().lerp(bot, v);
  p.z += 5.5 * Math.sin(Math.PI * v) * (1 - 0.6 * u); // cambered wing
  p.x *= side;
  return p;
};
const surfGeo = (fn: (u: number, v: number) => THREE.Vector3, nu: number, nv: number) => {
  const pos: number[] = [];
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
    const q = fn(i / nu, j / nv);
    pos.push(q.x, q.y, q.z);
  }
  const idx: number[] = [];
  for (let j = 0; j < nv; j++)
    for (let i = 0; i < nu; i++) {
      const a = j * (nu + 1) + i;
      idx.push(a, a + nu + 1, a + 1, a + 1, a + nu + 1, a + nu + 2);
    }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
};

const BODY: [number, number][] = [[18, 14], [26, 13.5], [38, 11.5], [50, 8.5], [58, 5.2], [62, 3.8], [63, 0.01]];
const bodyR = (y: number) => {
  for (let i = 0; i < BODY.length - 1; i++) {
    const [y0, r0] = BODY[i];
    const [y1, r1] = BODY[i + 1];
    if (y >= y0 && y <= y1) return r0 + ((r1 - r0) * (y - y0)) / (y1 - y0);
  }
  return 3;
};
const garudaBlades = (() => {
  let cache: Blade[] | null = null;
  return () => {
    if (cache) return cache;
    const out: Blade[] = [];
    const place = (base: THREE.Vector3, dir: THREE.Vector3, normal: THREE.Vector3, len: number, w: number, lift: number, shade: number) => {
      const y = dir.clone().normalize();
      const z = normal.clone().sub(y.clone().multiplyScalar(normal.dot(y))).normalize();
      // tilt the plate up off the surface a little so rows overlap like shingles
      const zt = z.clone().multiplyScalar(Math.cos(lift)).add(y.clone().multiplyScalar(-Math.sin(lift))).normalize();
      const x = new THREE.Vector3().crossVectors(y, zt).normalize();
      const yy = new THREE.Vector3().crossVectors(zt, x).normalize();
      const m = new THREE.Matrix4().makeBasis(x.multiplyScalar(w), yy.multiplyScalar(len), zt.multiplyScalar(0.32));
      m.setPosition(base.clone().add(normal.clone().normalize().multiplyScalar(0.35)));
      out.push({ m, shade });
    };
    const e = 0.01;
    for (const side of [-1, 1]) {
      // covert feathers: shingled rows over the whole wing surface
      const NU = 34;
      const NV = 9;
      for (let j = 0; j < NV; j++)
        for (let i = 0; i < NU; i++) {
          const u = (i + (j % 2) * 0.5) / NU;
          const v = (j + 0.15) / NV;
          if (u > 0.97) continue;
          const p = wingP(side, u, v);
          const du = wingP(side, Math.min(1, u + e), v).sub(wingP(side, Math.max(0, u - e), v));
          const dv = wingP(side, u, Math.min(1, v + e)).sub(wingP(side, u, Math.max(0, v - e)));
          const n = new THREE.Vector3().crossVectors(du, dv).multiplyScalar(side).normalize();
          if (n.z < 0) n.negate();
          // feathers flow outward along the span and slightly down the chord
          const dir = du.clone().normalize().add(dv.clone().normalize().multiplyScalar(0.55 + 0.35 * u));
          place(p, dir, n, 7 + 6 * u + rand(i * 13 + j) * 2, 2.1 - 0.6 * u, 0.22, 0.82 + rand(i * 7 + j * 3 + side) * 0.3);
        }
      // primary + secondary flight feathers: long blades fanning from the trailing edge
      const NF = 30;
      for (let i = 0; i < NF; i++) {
        const u = 0.08 + (i / (NF - 1)) * 0.9;
        const p = wingP(side, u, 0.9);
        const dv = wingP(side, u, 1).sub(wingP(side, u, 0.8));
        const du = wingP(side, Math.min(1, u + e), 0.9).sub(wingP(side, u - e, 0.9));
        const n = new THREE.Vector3().crossVectors(du, dv).multiplyScalar(side).normalize();
        if (n.z < 0) n.negate();
        const dir = dv.clone().normalize().multiplyScalar(1 - u * 0.75).add(du.clone().normalize().multiplyScalar(0.25 + u * 1.1));
        const len = 14 + 16 * Math.sin(Math.PI * Math.min(1, u * 1.05)) + rand(i * 5 + side) * 3;
        for (let layer = 0; layer < 2; layer++)
          place(p.clone().add(V(0, 0, -1.2 * layer)), dir, n, len * (1 - layer * 0.15), 2.4 - layer * 0.4, 0.05, 0.78 + rand(i * 11 + layer) * 0.28);
      }
      // wing-tip fingers sweeping up and out
      for (let i = 0; i < 7; i++) {
        const p = wingP(side, 0.94, 0.15 + i * 0.12);
        const dir = V(side * (0.75 - i * 0.05), 0.45 + i * 0.06, -0.3);
        place(p, dir, V(0, 0, 1), 12 + (3 - Math.abs(i - 3)) * 2.5, 2.0, 0.05, 0.85 + rand(i) * 0.2);
      }
    }
    // chest: downward-pointing overlapping feathers covering the front of the body
    for (let ring = 0; ring < 11; ring++)
      for (let i = 0; i < 18; i++) {
        const th = -1.45 + (i / 17) * 2.9 + (ring % 2) * 0.08;
        const y = 61 - ring * 3.9;
        const r = bodyR(y) + 0.2;
        const p = V(Math.sin(th) * r, y, Math.cos(th) * r * 0.85 + 1);
        const n = V(Math.sin(th), 0.15, Math.cos(th)).normalize();
        place(p, V(Math.sin(th) * 0.1, -1, 0.18), n, 6.2, 2.0, 0.2, 0.85 + rand(i * 3 + ring * 31) * 0.25);
      }
    // neck/head feathers flowing backward
    for (let i = 0; i < 36; i++) {
      const a = (i / 36) * Math.PI * 2;
      const p = V(Math.cos(a) * 3.3, 62 + Math.sin(a) * 2.6, 4 + Math.sin(a) * 0.5);
      const n = V(Math.cos(a), Math.sin(a), 0.3).normalize();
      place(p, V(Math.cos(a) * 0.25, Math.sin(a) * 0.2, -1), n, 9, 1.3, 0.25, 0.92 + rand(i * 9) * 0.2);
    }
    // crest
    for (let i = 0; i < 7; i++) {
      const x = (i - 3) * 0.7;
      place(V(x, 66.2, 5.5), V(x * 0.08, 0.85, -1), V(0, 1, 0.4), 8 + (3 - Math.abs(i - 3)) * 1.8, 1.1, 0.0, 1.0);
    }
    cache = out;
    return out;
  };
})();

const metalColor = (patina: number, shade: number, out: THREE.Color) => out.copy(GOLD).lerp(PATINA, Math.min(1, patina * (0.7 + 0.6 * (shade - 0.8) / 0.3))).multiplyScalar(shade);

const Blades: React.FC<{ patina: number }> = ({ patina }) => {
  const blades = garudaBlades();
  const ref = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    const c = new THREE.Color();
    blades.forEach((b, i) => {
      ref.current!.setMatrixAt(i, b.m);
      ref.current!.setColorAt(i, metalColor(patina, b.shade, c));
    });
    ref.current!.instanceMatrix.needsUpdate = true;
    if (ref.current!.instanceColor) ref.current!.instanceColor.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[bladeGeo(), undefined, blades.length]} castShadow receiveShadow>
      <meshStandardMaterial metalness={0.55} roughness={0.45} envMapIntensity={0.5} />
    </instancedMesh>
  );
};

/** hooked beak profile extruded with a taper */
const beakGeo = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => {
    if (g) return g;
    const s = new THREE.Shape();
    s.moveTo(0, 2.2);
    s.bezierCurveTo(3.2, 2.6, 6.2, 1.2, 6.8, -1.6); // upper mandible curving down
    s.bezierCurveTo(6.4, -2.6, 5.6, -2.2, 5.6, -1.2); // hooked tip
    s.bezierCurveTo(4.2, -0.4, 2.0, -0.9, 0, -1.4);
    s.closePath();
    const geo = new THREE.ExtrudeGeometry(s, { depth: 3.0, bevelEnabled: true, bevelSize: 0.5, bevelThickness: 0.5, bevelSegments: 4, curveSegments: 20 });
    geo.translate(0, 0, -1.5);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const k = Math.max(0, p.getX(i)) / 6.8;
      p.setZ(i, p.getZ(i) * (1 - 0.7 * k));
    }
    geo.computeVertexNormals();
    // orient: profile x -> forward (+z), keep y up
    geo.rotateY(-Math.PI / 2);
    g = geo;
    return g;
  };
})();

const CoreShapes: React.FC<{ patina: number }> = ({ patina }) => {
  const dark = useMemo(() => new THREE.Color(), []);
  metalColor(patina, 0.62, dark);
  const head = useMemo(() => new THREE.Color(), []);
  metalColor(patina, 0.95, head);
  const wings = useMemo(() => [-1, 1].map((side) => surfGeo((u, v) => wingP(side, u, v), 40, 10)), []);
  const body = useMemo(() => {
    const pts = BODY.map(([y, r]) => new THREE.Vector2(r, y));
    return new THREE.LatheGeometry(pts, 40);
  }, []);
  return (
    <group>
      {wings.map((g, i) => (
        <mesh key={i} geometry={g} castShadow receiveShadow>
          <meshStandardMaterial color={dark} metalness={0.75} roughness={0.45} side={THREE.DoubleSide} />
        </mesh>
      ))}
      <mesh geometry={body} position={[0, 0, 1]} scale={[1, 1, 0.85]} castShadow receiveShadow>
        <meshStandardMaterial color={dark} metalness={0.75} roughness={0.45} />
      </mesh>
      {/* head: elongated, leaning forward */}
      <mesh position={[0, 64, 4.5]} scale={[0.95, 1.0, 1.45]} castShadow>
        <sphereGeometry args={[3.8, 40, 28]} />
        <meshStandardMaterial color={head} metalness={0.82} roughness={0.33} />
      </mesh>
      <mesh geometry={beakGeo()} position={[0, 64.2, 8.6]} castShadow>
        <meshStandardMaterial color={head.clone().multiplyScalar(1.25)} metalness={0.85} roughness={0.28} />
      </mesh>
      {[-1, 1].map((s) => (
        <group key={s} position={[s * 2.55, 65.2, 7.2]}>
          <mesh>
            <sphereGeometry args={[0.75, 20, 14]} />
            <meshStandardMaterial color="#14100c" metalness={0.4} roughness={0.15} />
          </mesh>
          {/* brow ridge */}
          <mesh position={[0, 0.85, 0.2]} rotation={[0.3, 0, s * 0.35]}>
            <boxGeometry args={[2.0, 0.5, 1.6]} />
            <meshStandardMaterial color={head} metalness={0.82} roughness={0.33} />
          </mesh>
        </group>
      ))}
    </group>
  );
};

/** palace podium with stone cladding, entrance and tall window slits */
const Podium: React.FC = () => {
  const st = useMemo(() => {
    const t = stoneTex().clone();
    t.needsUpdate = true;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(12, 2);
    return t;
  }, []);
  return (
    <group>
      <mesh position={[0, 9, -4]} castShadow receiveShadow>
        <boxGeometry args={[130, 18, 66]} />
        <meshStandardMaterial map={st} roughness={0.8} color="#9b968e" />
      </mesh>
      {/* entrance portico */}
      <mesh position={[0, 6, 30]} castShadow receiveShadow>
        <boxGeometry args={[34, 12, 6]} />
        <meshStandardMaterial map={st} roughness={0.8} color="#9b968e" />
      </mesh>
      <mesh position={[0, 4.5, 33.1]}>
        <planeGeometry args={[14, 9]} />
        <meshStandardMaterial color="#2a2620" roughness={0.3} metalness={0.4} />
      </mesh>
      {/* window slits */}
      {Array.from({ length: 22 }).map((_, i) => {
        const x = -60 + i * 5.7;
        if (Math.abs(x) < 19) return null;
        return (
          <mesh key={i} position={[x, 9, 29.05]}>
            <planeGeometry args={[1.6, 11]} />
            <meshStandardMaterial color="#232628" roughness={0.15} metalness={0.6} />
          </mesh>
        );
      })}
      {/* stairs */}
      {Array.from({ length: 6 }).map((_, i) => (
        <mesh key={i} position={[0, 0.25 + i * 0.5, 40 - i * 1.2]} receiveShadow>
          <boxGeometry args={[40, 0.5, 2.4 + i * 0]} />
          <meshStandardMaterial map={st} roughness={0.85} color="#9b968e" />
        </mesh>
      ))}
    </group>
  );
};

export const IstanaGaruda: React.FC<{ patina?: number }> = ({ patina = 0.35 }) => (
  <group>
    <Podium />
    <group position={[0, 0, -4]}>
      <CoreShapes patina={patina} />
      <Blades patina={patina} />
    </group>
  </group>
);

/* ---------------- ceremony plaza + flag ---------------- */
export const PLAZA = { z0: 60, z1: 420, w: 220 };
export const Plaza: React.FC<{ t: number }> = ({ t }) => {
  const pv = useMemo(() => {
    const p = pavingTex().clone();
    p.needsUpdate = true;
    p.wrapS = p.wrapT = THREE.RepeatWrapping;
    p.repeat.set(PLAZA.w / 16, (PLAZA.z1 - PLAZA.z0) / 16);
    return p;
  }, []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.15, (PLAZA.z0 + PLAZA.z1) / 2]} receiveShadow>
        <planeGeometry args={[PLAZA.w, PLAZA.z1 - PLAZA.z0]} />
        <meshStandardMaterial map={pv} roughness={0.75} color="#a49f97" />
      </mesh>
      <Flag t={t} position={[0, 0, 250]} />
    </group>
  );
};

export const Flag: React.FC<{ t: number; position: [number, number, number]; h?: number }> = ({ t, position, h = 36 }) => {
  const W = 9;
  const Hh = 6;
  const geo = useMemo(() => new THREE.PlaneGeometry(W, Hh, 30, 12), []);
  const base = useMemo(() => Float32Array.from(geo.attributes.position.array as Float32Array), [geo]);
  const tex = useMemo(
    () =>
      canvasTex("merahputih", 128, (ctx, n) => {
        ctx.fillStyle = "#d21f26";
        ctx.fillRect(0, 0, n, n / 2);
        ctx.fillStyle = "#f6f6f2";
        ctx.fillRect(0, n / 2, n, n / 2);
      }),
    [],
  );
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = base[i * 3] + W / 2; // 0 at pole
    const y = base[i * 3 + 1];
    const k = x / W;
    p.setXYZ(i, base[i * 3], y - k * k * 0.6, Math.sin(x * 0.9 - t * 6) * 0.55 * k + Math.sin(x * 0.4 - t * 3.1 + y * 0.3) * 0.35 * k);
  }
  p.needsUpdate = true;
  geo.computeVertexNormals();
  return (
    <group position={position}>
      <mesh position={[0, h / 2, 0]} castShadow>
        <cylinderGeometry args={[0.28, 0.4, h, 16]} />
        <meshStandardMaterial color="#e8e8e4" metalness={0.6} roughness={0.3} />
      </mesh>
      <mesh position={[0, h + 0.4, 0]}>
        <sphereGeometry args={[0.6, 16, 12]} />
        <meshStandardMaterial color="#d9b04a" metalness={0.9} roughness={0.25} />
      </mesh>
      <mesh geometry={geo} position={[W / 2 + 0.3, h - Hh / 2 - 0.5, 0]} castShadow>
        <meshStandardMaterial map={tex} roughness={0.7} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
};

/* ---------------- government buildings ---------------- */
type Bld = { x: number; z: number; w: number; d: number; h: number; k: number };
export const BUILDINGS: Bld[] = [
  // Istana Negara (long white building) east of the palace
  { x: 190, z: 10, w: 110, d: 46, h: 20, k: 0 },
  // ministry towers along the national axis
  { x: -210, z: 520, w: 46, d: 46, h: 62, k: 1 },
  { x: 210, z: 520, w: 46, d: 46, h: 62, k: 2 },
  { x: -210, z: 680, w: 46, d: 46, h: 54, k: 2 },
  { x: 210, z: 680, w: 46, d: 46, h: 54, k: 1 },
  { x: -210, z: 840, w: 46, d: 46, h: 48, k: 3 },
  { x: 210, z: 840, w: 46, d: 46, h: 48, k: 3 },
  { x: -380, z: 600, w: 60, d: 40, h: 30, k: 1 },
  { x: 380, z: 600, w: 60, d: 40, h: 30, k: 2 },
];
const FACADES = [
  ["0", "#3d5866", "#d9d4c8"],
  ["1", "#2f4a58", "#c9b99a"],
  ["2", "#38525e", "#e2ddd3"],
  ["3", "#41606b", "#b8a88c"],
];
export const Buildings: React.FC = () => (
  <group>
    {BUILDINGS.map((b, i) => {
      const f = FACADES[b.k];
      const t = facadeTex(f[0], f[1], f[2]).clone();
      t.needsUpdate = true;
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.repeat.set(b.w / 30, b.h / 32);
      return (
        <group key={i} position={[b.x, 0, b.z]}>
          <mesh position={[0, b.h / 2, 0]} castShadow receiveShadow>
            <boxGeometry args={[b.w, b.h, b.d]} />
            <meshStandardMaterial map={t} roughness={0.55} metalness={0.05} envMapIntensity={0.35} />
          </mesh>
          {/* green roof garden */}
          <mesh position={[0, b.h + 0.6, 0]} castShadow>
            <boxGeometry args={[b.w - 4, 1.2, b.d - 4]} />
            <meshStandardMaterial color="#56763a" roughness={0.95} />
          </mesh>
          {/* overhanging roof canopy */}
          <mesh position={[0, b.h + 1.6, 0]} castShadow>
            <boxGeometry args={[b.w + 6, 0.8, b.d + 6]} />
            <meshStandardMaterial color="#e4dfd4" roughness={0.6} />
          </mesh>
        </group>
      );
    })}
  </group>
);

/* ---------------- roads, boulevard trees, autonomous tram ---------------- */
export const AXIS = { x: 0, z0: 420, z1: 1500, w: 40 };
export const Roads: React.FC = () => {
  const asphalt = useMemo(
    () =>
      canvasTex("asphalt", 256, (ctx, n) => {
        ctx.fillStyle = "#4a4c4e";
        ctx.fillRect(0, 0, n, n);
        const img = ctx.getImageData(0, 0, n, n);
        for (let i = 0; i < n * n; i++) {
          const k = (rand(i) - 0.5) * 18;
          img.data[i * 4] += k;
          img.data[i * 4 + 1] += k;
          img.data[i * 4 + 2] += k;
        }
        ctx.putImageData(img, 0, 0);
        ctx.fillStyle = "#d9d6cc";
        ctx.fillRect(n / 2 - 3, 0, 6, n * 0.55);
      }),
    [],
  );
  const t = useMemo(() => {
    const x = asphalt.clone();
    x.needsUpdate = true;
    x.wrapS = x.wrapT = THREE.RepeatWrapping;
    x.repeat.set(2, (AXIS.z1 - AXIS.z0) / 12);
    return x;
  }, [asphalt]);
  return (
    <group>
      {[-32, 32].map((x) => (
        <mesh key={x} rotation={[-Math.PI / 2, 0, 0]} position={[x, 0.2, (AXIS.z0 + AXIS.z1) / 2]} receiveShadow>
          <planeGeometry args={[16, AXIS.z1 - AXIS.z0]} />
          <meshStandardMaterial map={t} roughness={0.9} />
        </mesh>
      ))}
      {/* tram guideway in the middle (painted lane) */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.22, (AXIS.z0 + AXIS.z1) / 2]} receiveShadow>
        <planeGeometry args={[9, AXIS.z1 - AXIS.z0]} />
        <meshStandardMaterial color="#7a5a4a" roughness={0.9} />
      </mesh>
      {/* bike lanes */}
      {[-44, 44].map((x) => (
        <mesh key={x} rotation={[-Math.PI / 2, 0, 0]} position={[x, 0.21, (AXIS.z0 + AXIS.z1) / 2]} receiveShadow>
          <planeGeometry args={[3, AXIS.z1 - AXIS.z0]} />
          <meshStandardMaterial color="#3f7a5a" roughness={0.9} />
        </mesh>
      ))}
      <Trees />
    </group>
  );
};

const Trees: React.FC = () => {
  const items = useMemo(() => {
    const out: [number, number, number][] = [];
    for (const x of [-18, 18, -54, 54])
      for (let z = AXIS.z0 + 10; z < AXIS.z1; z += 26) out.push([x + (rand(z + x) - 0.5) * 2, z + (rand(z * 3 + x) - 0.5) * 6, 0.85 + rand(z + x * 7) * 0.4]);
    return out;
  }, []);
  const crown = useMemo(() => {
    // irregular, lumpy canopy instead of a perfect ball
    const g = new THREE.IcosahedronGeometry(3.2, 3);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const v = new THREE.Vector3(p.getX(i), p.getY(i), p.getZ(i));
      const k = 1 + 0.28 * (fbm(v.x * 0.9 + 5, v.y * 0.9 + v.z * 0.7, 3) - 0.5) * 2;
      v.multiplyScalar(k);
      p.setXYZ(i, v.x, v.y * 0.8, v.z);
    }
    g.computeVertexNormals();
    return g;
  }, []);
  const ref = useRef<THREE.InstancedMesh>(null);
  const tr = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const c = new THREE.Color();
    items.forEach(([x, z, s], i) => {
      m.compose(new THREE.Vector3(x, 6.2 * s, z), new THREE.Quaternion(), new THREE.Vector3(s, s * 0.9, s));
      ref.current!.setMatrixAt(i, m);
      c.set("#34552a").offsetHSL((rand(i) - 0.5) * 0.04, 0, (rand(i + 3) - 0.5) * 0.08);
      ref.current!.setColorAt(i, c);
      m.compose(new THREE.Vector3(x, 2.5 * s, z), new THREE.Quaternion(), new THREE.Vector3(s, s, s));
      tr.current!.setMatrixAt(i, m);
    });
    ref.current!.instanceMatrix.needsUpdate = true;
    tr.current!.instanceMatrix.needsUpdate = true;
  });
  return (
    <>
      <instancedMesh ref={ref} args={[crown, undefined, items.length]} castShadow receiveShadow>
        <meshStandardMaterial roughness={0.95} />
      </instancedMesh>
      <instancedMesh ref={tr} args={[undefined, undefined, items.length]} castShadow>
        <cylinderGeometry args={[0.35, 0.5, 5, 8]} />
        <meshStandardMaterial color="#5b4636" roughness={1} />
      </instancedMesh>
    </>
  );
};

/** autonomous rail transit (3 articulated cars) running on the axis guideway */
export const ART: React.FC<{ z: number; dir?: number }> = ({ z, dir = 1 }) => {
  const win = useMemo(
    () =>
      canvasTex("artWin", 256, (ctx, n) => {
        ctx.fillStyle = "#f2f2ee";
        ctx.fillRect(0, 0, n, n);
        ctx.fillStyle = "#1f2a33";
        ctx.fillRect(0, n * 0.22, n, n * 0.4);
        ctx.fillStyle = "#c8202a";
        ctx.fillRect(0, n * 0.72, n, n * 0.07);
        ctx.fillStyle = "#f2f2ee";
        for (let x = 0; x < n; x += 64) ctx.fillRect(x, n * 0.22, 5, n * 0.4);
      }),
    [],
  );
  return (
    <group position={[0, 0, z]} rotation={[0, dir > 0 ? 0 : Math.PI, 0]}>
      {[0, 1, 2].map((i) => (
        <group key={i} position={[0, 0, -i * 11]}>
          <mesh position={[0, 2.1, 0]} castShadow receiveShadow>
            <boxGeometry args={[2.7, 3.2, 10.4]} />
            <meshStandardMaterial map={win} roughness={0.35} metalness={0.2} />
          </mesh>
          <mesh position={[0, 3.75, 0]}>
            <boxGeometry args={[2.5, 0.3, 10]} />
            <meshStandardMaterial color="#d9dcdf" roughness={0.4} />
          </mesh>
          {[-1, 1].map((s) =>
            [-3.5, 3.5].map((zz) => (
              <mesh key={`${s}${zz}`} position={[s * 1.2, 0.45, zz]} rotation={[0, 0, Math.PI / 2]}>
                <cylinderGeometry args={[0.45, 0.45, 0.35, 16]} />
                <meshStandardMaterial color="#222" roughness={0.8} />
              </mesh>
            )),
          )}
        </group>
      ))}
      {/* rounded nose */}
      <mesh position={[0, 2.1, 5.3]} scale={[1, 1.15, 0.6]} castShadow>
        <sphereGeometry args={[1.38, 24, 16, 0, Math.PI * 2, 0, Math.PI]} />
        <meshStandardMaterial color="#f2f2ee" roughness={0.35} />
      </mesh>
    </group>
  );
};

/* ---------------- solar farm ---------------- */
export const SolarFarm: React.FC = () => {
  const tex = useMemo(
    () =>
      canvasTex("pv", 256, (ctx, n) => {
        ctx.fillStyle = "#c9ced3";
        ctx.fillRect(0, 0, n, n);
        ctx.fillStyle = "#1c2c48";
        for (let y = 0; y < n; y += 64) for (let x = 0; x < n; x += 32) ctx.fillRect(x + 2, y + 2, 28, 60);
      }),
    [],
  );
  const rows = 34;
  const ref = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.32, 0, 0));
    for (let r = 0; r < rows; r++) {
      m.compose(new THREE.Vector3(SOLAR.x, 55 + 1.6, SOLAR.z - SOLAR.d / 2 + 12 + r * 10.5), q, new THREE.Vector3(1, 1, 1));
      ref.current!.setMatrixAt(r, m);
    }
    ref.current!.instanceMatrix.needsUpdate = true;
  });
  const t2 = useMemo(() => {
    const x = tex.clone();
    x.needsUpdate = true;
    x.wrapS = x.wrapT = THREE.RepeatWrapping;
    x.repeat.set((SOLAR.w - 40) / 6, 1);
    return x;
  }, [tex]);
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, rows]} castShadow receiveShadow>
      <boxGeometry args={[SOLAR.w - 40, 0.2, 8.5]} />
      <meshStandardMaterial map={t2} roughness={0.25} metalness={0.5} />
    </instancedMesh>
  );
};

/* ---------------- construction cranes (solid, chunky => stable) ---------------- */
export const Crane: React.FC<{ position: [number, number, number]; yaw?: number; h?: number }> = ({ position, yaw = 0, h = 70 }) => (
  <group position={position} rotation={[0, yaw, 0]}>
    <mesh position={[0, h / 2, 0]} castShadow>
      <boxGeometry args={[2.4, h, 2.4]} />
      <meshStandardMaterial color="#e0b21f" roughness={0.5} metalness={0.3} />
    </mesh>
    <mesh position={[14, h, 0]} castShadow>
      <boxGeometry args={[48, 1.8, 1.8]} />
      <meshStandardMaterial color="#e0b21f" roughness={0.5} metalness={0.3} />
    </mesh>
    <mesh position={[-14, h - 1.5, 0]} castShadow>
      <boxGeometry args={[6, 3, 3]} />
      <meshStandardMaterial color="#8a8f94" roughness={0.6} />
    </mesh>
    <mesh position={[0, h + 1.5, 0]}>
      <boxGeometry args={[3.2, 3, 3.2]} />
      <meshStandardMaterial color="#e9e9e3" roughness={0.6} />
    </mesh>
  </group>
);

/** an unfinished concrete frame building */
export const Frame: React.FC<{ position: [number, number, number]; floors?: number; w?: number; d?: number }> = ({ position, floors = 8, w = 40, d = 30 }) => (
  <group position={position}>
    {Array.from({ length: floors }).map((_, f) => (
      <mesh key={f} position={[0, 2 + f * 4, 0]} castShadow receiveShadow>
        <boxGeometry args={[w, 0.6, d]} />
        <meshStandardMaterial color="#b9b5ad" roughness={0.9} />
      </mesh>
    ))}
    {[-1, 1].map((sx) =>
      [-1, 1].map((sz) => (
        <mesh key={`${sx}${sz}`} position={[sx * (w / 2 - 1.5), floors * 2, sz * (d / 2 - 1.5)]} castShadow>
          <boxGeometry args={[1.6, floors * 4, 1.6]} />
          <meshStandardMaterial color="#a9a59d" roughness={0.9} />
        </mesh>
      )),
    )}
    <mesh position={[0, floors * 2, 0]} castShadow>
      <boxGeometry args={[6, floors * 4, 6]} />
      <meshStandardMaterial color="#aaa69e" roughness={0.9} />
    </mesh>
  </group>
);

/** the whole core area */
export const City: React.FC<{ t: number; patina?: number; tram?: number }> = ({ t, patina = 0.35, tram }) => (
  <group>
    <Terrain />
    <IstanaGaruda patina={patina} />
    <Plaza t={t} />
    <Buildings />
    <Roads />
    <ART z={tram ?? 500 + ((t * 9) % 900)} />
    <SolarFarm />
    <Crane position={[-420, 0, 980]} yaw={0.6} />
    <Crane position={[430, 0, 1050]} yaw={2.2} h={60} />
    <Frame position={[-380, 0, 1040]} />
    <Frame position={[390, 0, 1120]} floors={6} />
  </group>
);

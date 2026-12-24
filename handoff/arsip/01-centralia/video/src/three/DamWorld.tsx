import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { staticFile, useDelayRender } from "remotion";
import { rand } from "../theme";

/* =========================================================
   World units: 1 unit = 1 metre.  River flows toward +z.
   Dam axis along x at z = 0 (upstream face).
   ========================================================= */
export const WL = 110; // reservoir surface
export const CREST = 120;
export const BED = -30;
export const DAM_HALF = 1450;
export const SLOPE = 0.72;
export const faceZ = (y: number) => 15 + Math.max(0, CREST - 18 - y) * SLOPE; // downstream face z at height y
export const TOE_Z = faceZ(BED);
export const LIFT_X = -1080; // ship lift centre
export const LOCK_X = -1560; // five-step lock centre line
export const LOCK_LEVELS = [92, 72, 52, 32, 12];

/* ---------------- noise ---------------- */
const hash = (x: number, y: number) => {
  const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
  return s - Math.floor(s);
};
const vnoise = (x: number, y: number) => {
  const xi = Math.floor(x);
  const yi = Math.floor(y);
  const xf = x - xi;
  const yf = y - yi;
  const u = xf * xf * (3 - 2 * xf);
  const v = yf * yf * (3 - 2 * yf);
  const a = hash(xi, yi);
  const b = hash(xi + 1, yi);
  const c = hash(xi, yi + 1);
  const d = hash(xi + 1, yi + 1);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
};
export const fbm = (x: number, y: number, o = 5) => {
  let s = 0;
  let a = 0.5;
  let f = 1;
  let n = 0;
  for (let i = 0; i < o; i++) {
    s += a * vnoise(x * f + i * 17.3, y * f - i * 9.1);
    n += a;
    f *= 2.03;
    a *= 0.5;
  }
  return s / n;
};
const sstep = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/* ---------------- river course ---------------- */
export const riverX = (z: number) =>
  z < 0 ? (-620 * Math.sin(-z / 2900) + 340 * Math.sin(-z / 1350)) * sstep(0, -1800, z) : -320 * Math.sin(z / 2300);
export const riverHalf = (z: number) =>
  z < 0 ? lerp(1150, 620 + 300 * fbm(z / 2600, 3.3, 3), sstep(-150, -1500, z)) : lerp(1150, 540, sstep(250, 1500, z));

/* ---------------- channels carved for the ship lift + locks ---------------- */
type CP = [number, number, number]; // x, z, floor
const LOCK_PATH: CP[] = [
  [-900, -1500, WL - 14],
  [-1300, -900, WL - 14],
  [LOCK_X, -420, WL - 14],
  [LOCK_X, 1320, -14],
  [-1300, 2000, -14],
  [-900, 2500, -14],
];
const segDist = (px: number, pz: number, a: CP, b: CP) => {
  const vx = b[0] - a[0];
  const vz = b[1] - a[1];
  const t = Math.max(0, Math.min(1, ((px - a[0]) * vx + (pz - a[1]) * vz) / (vx * vx + vz * vz)));
  const dx = a[0] + vx * t - px;
  const dz = a[1] + vz * t - pz;
  return { d: Math.hypot(dx, dz), floor: lerp(a[2], b[2], t) };
};
const carve = (x: number, z: number, h: number) => {
  let out = h;
  for (let i = 0; i < LOCK_PATH.length - 1; i++) {
    const { d, floor } = segDist(x, z, LOCK_PATH[i], LOCK_PATH[i + 1]);
    const halfW = 62;
    if (d < halfW + 400) out = Math.min(out, floor + Math.max(0, d - halfW) * 0.9);
  }
  return out;
};

/** terrain height */
const H0 = (x: number, z: number) => {
  const d = Math.abs(x - riverX(z));
  const e = d - riverHalf(z);
  const az = Math.abs(z);
  const span = lerp(500, 950, sstep(300, 1600, az));
  const s = sstep(-60, span, e);
  const rr = 1 - Math.abs(2 * fbm(x / 1500 + 3, z / 1500 - 4, 4) - 1);
  const hill = 200 + 380 * fbm(x / 2300 + 5, z / 2300 + 9) + 220 * rr * rr + 0.07 * Math.max(0, d - 1600);
  const fine = 46 * (fbm(x / 330, z / 330, 4) - 0.5);
  let h = BED + (hill - BED) * s + fine * s;
  // flat working area at the dam toe and terraces for powerhouses
  h = carve(x, z, h);
  return h;
};

/* flat terrace for the riverside village that gets flooded */
export const VZ = -3300;
const VX0 = (() => {
  const cx = riverX(VZ);
  for (let d = 0; d < 5000; d += 4) if (H0(cx - d, VZ) > WL - 22) return cx - d;
  return cx - 900;
})();
export const VILLAGE: [number, number] = [VX0 - 90, VZ];
export const H = (x: number, z: number) => {
  const h = H0(x, z);
  const dd = Math.hypot(x - VILLAGE[0], (z - VILLAGE[1]) * 0.8);
  if (dd > 330) return h;
  const k = sstep(330, 200, dd);
  const flat = WL - 24 + 6 * sstep(60, 200, x < VILLAGE[0] ? VILLAGE[0] - x : 0);
  return h + (flat - h) * k;
};

/* ---------------- textures (procedural, mip-mapped => no shimmer) ---------------- */
const texCache: Record<string, THREE.Texture> = {};
export const canvasTex = (key: string, size: number, draw: (ctx: CanvasRenderingContext2D, s: number) => void, srgb = true, repeat = 1) => {
  if (texCache[key]) return texCache[key];
  const c = document.createElement("canvas");
  c.width = size;
  c.height = size;
  const ctx = c.getContext("2d")!;
  draw(ctx, size);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeat, repeat);
  t.anisotropy = 16;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  texCache[key] = t;
  return t;
};

/** forest canopy height field (shared by colour + normal) */
const canopy = (() => {
  let data: Float32Array | null = null;
  const N = 512;
  return () => {
    if (data) return { data, N };
    data = new Float32Array(N * N);
    // crowns
    for (let i = 0; i < 5200; i++) {
      const cx = rand(i * 3 + 1) * N;
      const cy = rand(i * 3 + 2) * N;
      const r = 3 + rand(i * 3 + 3) * 6;
      const hgt = 0.6 + rand(i * 7 + 5) * 0.4;
      for (let y = Math.floor(cy - r); y <= cy + r; y++)
        for (let x = Math.floor(cx - r); x <= cx + r; x++) {
          const dd = ((x - cx) ** 2 + (y - cy) ** 2) / (r * r);
          if (dd > 1) continue;
          const xx = (x + N) % N;
          const yy = (y + N) % N;
          const v = hgt * Math.sqrt(1 - dd);
          if (v > data[yy * N + xx]) data[yy * N + xx] = v;
        }
    }
    return { data, N };
  };
})();

export const forestColorTex = () =>
  canvasTex("forestC", 512, (ctx, n) => {
    const { data } = canopy();
    const img = ctx.createImageData(n, n);
    for (let i = 0; i < n * n; i++) {
      const v = data[i];
      const x = i % n;
      const y = Math.floor(i / n);
      const big = fbm(x / 64, y / 64, 3);
      const l = 112 + v * 125 + (big - 0.5) * 50;
      img.data[i * 4] = l;
      img.data[i * 4 + 1] = l;
      img.data[i * 4 + 2] = l;
      img.data[i * 4 + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  });

export const forestNormalTex = () =>
  canvasTex(
    "forestN",
    512,
    (ctx, n) => {
      const { data } = canopy();
      const img = ctx.createImageData(n, n);
      const at = (x: number, y: number) => data[((y + n) % n) * n + ((x + n) % n)];
      for (let y = 0; y < n; y++)
        for (let x = 0; x < n; x++) {
          const dx = (at(x + 1, y) - at(x - 1, y)) * 2.2;
          const dy = (at(x, y + 1) - at(x, y - 1)) * 2.2;
          const len = Math.hypot(dx, dy, 1);
          const i = (y * n + x) * 4;
          img.data[i] = ((-dx / len) * 0.5 + 0.5) * 255;
          img.data[i + 1] = ((dy / len) * 0.5 + 0.5) * 255;
          img.data[i + 2] = ((1 / len) * 0.5 + 0.5) * 255;
          img.data[i + 3] = 255;
        }
      ctx.putImageData(img, 0, 0);
    },
    false,
  );

/** weathered concrete with soft block joints + water streaks */
export const concreteTex = () =>
  canvasTex("concrete", 1024, (ctx, n) => {
    ctx.fillStyle = "#cfcbc2";
    ctx.fillRect(0, 0, n, n);
    const img = ctx.getImageData(0, 0, n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const k = (fbm(x / 90, y / 90, 4) - 0.5) * 34 + (fbm(x / 6, y / 6, 2) - 0.5) * 10 - (fbm(x / 14, y / 180, 3) > 0.62 ? 18 : 0);
        img.data[i] += k;
        img.data[i + 1] += k;
        img.data[i + 2] += k * 0.95;
      }
    ctx.putImageData(img, 0, 0);
    // soft block joints (wide, low contrast) => stable under minification
    ctx.fillStyle = "rgba(70,68,62,0.16)";
    for (let x = 0; x < n; x += n / 3) ctx.fillRect(x, 0, 5, n);
    ctx.fillStyle = "rgba(70,68,62,0.08)";
    for (let y = 0; y < n; y += n / 12) ctx.fillRect(0, y, n, 3);
  });

/* ---------------- async image textures ---------------- */
const loaded: Record<string, Promise<THREE.Texture>> = {};
const loadTex = (file: string) => {
  if (!loaded[file])
    loaded[file] = new Promise((res, rej) => new THREE.TextureLoader().load(staticFile(file), res, undefined, rej));
  return loaded[file];
};
const TEXC: Record<string, THREE.Texture> = {};
const ALL_TEX = ["tex/waternormals.jpg", "tex/earth_atmos_2048.jpg", "tex/earth_normal_2048.jpg", "tex/earth_specular_2048.jpg", "tex/earth_clouds_1024.png"];
/** call in the DOM part of a scene (outside the canvas) so delayRender really blocks */
export const usePreloadTex = () => {
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => (ALL_TEX.every((f) => TEXC[f]) ? null : delayRender("textures")));
  const [, force] = useState(0);
  useEffect(() => {
    if (handle === null) return;
    Promise.all(ALL_TEX.map((f) => loadTex(f).then((t) => (TEXC[f] = t))))
      .then(() => {
        force(1);
        requestAnimationFrame(() => requestAnimationFrame(() => continueRender(handle)));
      })
      .catch((e) => cancelRender(e));
  }, [handle, continueRender, cancelRender]);
};
export const useImgTex = (file: string, setup?: (t: THREE.Texture) => void) => {
  const base = TEXC[file];
  return useMemo(() => {
    if (!base) return null;
    const c = base.clone();
    c.needsUpdate = true;
    setup?.(c);
    return c;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [base]);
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
    const forest = new THREE.Color("#33472a");
    const forest2 = new THREE.Color("#4d6233");
    const field = new THREE.Color("#8b8a5c");
    const rock = new THREE.Color("#6e6a58");
    const soil = new THREE.Color("#a39377");
    const tmp = new THREE.Color();
    for (let j = 0; j <= seg; j++)
      for (let i = 0; i <= seg; i++) {
        const x = cx + map((i / seg) * 2 - 1);
        const z = cz + map((j / seg) * 2 - 1);
        const y = H(x, z);
        pos.push(x, y, z);
        uv.push(x / 260, z / 260);
        // slope estimate
        const e = 12;
        const sx = (H(x + e, z) - H(x - e, z)) / (2 * e);
        const sz = (H(x, z + e) - H(x, z - e)) / (2 * e);
        const slope = Math.hypot(sx, sz);
        const n1 = fbm(x / 900, z / 900, 4);
        tmp.copy(forest).lerp(forest2, sstep(0.35, 0.7, n1));
        // farmland terraces on gentle low slopes
        const fieldMask = sstep(0.55, 0.75, fbm(x / 600 + 40, z / 600, 3)) * (1 - sstep(0.18, 0.35, slope));
        tmp.lerp(field, fieldMask * 0.7);
        tmp.lerp(rock, sstep(0.9, 1.6, slope) * 0.55);
        // bare draw-down band at the shorelines
        const upstream = z < 30;
        const lvl = upstream ? WL : 0;
        const band = (1 - sstep(4, 14, y - lvl)) * sstep(lvl - 6, lvl - 1, y);
        tmp.lerp(soil, band * 0.85);
        col.push(tmp.r, tmp.g, tmp.b);
      }
    const idx: number[] = [];
    for (let j = 0; j < seg; j++)
      for (let i = 0; i < seg; i++) {
        const a = j * (seg + 1) + i;
        const b = a + 1;
        const c = a + seg + 1;
        const d = c + 1;
        idx.push(a, c, b, b, c, d);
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

export const Terrain: React.FC<{ center?: [number, number]; ext?: number; seg?: number; power?: number; shadows?: boolean }> = ({
  center = [0, -1500],
  ext = 16000,
  seg = 420,
  power = 1.9,
  shadows = true,
}) => {
  const geo = useMemo(() => terrainGeo(center[0], center[1], ext, seg, power), [center, ext, seg, power]);
  const map = useMemo(() => forestColorTex(), []);
  const nmap = useMemo(() => forestNormalTex(), []);
  return (
    <mesh geometry={geo} receiveShadow castShadow={shadows}>
      <meshStandardMaterial vertexColors map={map} normalMap={nmap} normalScale={new THREE.Vector2(0.9, 0.9)} roughness={0.95} metalness={0} />
    </mesh>
  );
};

/* ---------------- water ---------------- */
export const RiverWater: React.FC<{
  t: number;
  y: number;
  x0: number;
  x1: number;
  z0: number;
  z1: number;
  color?: string;
  tile?: number;
  speed?: number;
  rough?: number;
}> = ({ t, y, x0, x1, z0, z1, color = "#5d6150", tile = 90, speed = 1, rough = 0.07 }) => {
  const w = x1 - x0;
  const d = z1 - z0;
  const nm = useImgTex("tex/waternormals.jpg", (tx) => {
    tx.wrapS = tx.wrapT = THREE.RepeatWrapping;
    tx.anisotropy = 16;
  });
  const vm = useMemo(() => {
    const v = waterVar().clone();
    v.needsUpdate = true;
    v.repeat.set(w / 3500, d / 3500);
    return v;
  }, [w, d]);
  if (nm) {
    nm.repeat.set(w / tile, d / tile);
    nm.offset.set(t * 0.012 * speed, t * 0.03 * speed);
  }
  return (
    <mesh position={[(x0 + x1) / 2, y, (z0 + z1) / 2]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[w, d]} />
      <meshStandardMaterial color={color} map={vm} roughness={rough} metalness={0.05} normalMap={nm ?? undefined} normalScale={new THREE.Vector2(0.5, 0.5)} envMapIntensity={0.75} />
    </mesh>
  );
};

const waterVar = () =>
  canvasTex("waterVar", 512, (ctx, n) => {
    const img = ctx.createImageData(n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const v = fbm(x / 70, y / 40, 5);
        const l = 205 + (v - 0.5) * 90;
        img.data[i] = l;
        img.data[i + 1] = l;
        img.data[i + 2] = l * 0.97;
        img.data[i + 3] = 255;
      }
    ctx.putImageData(img, 0, 0);
  });

/** reservoir + downstream river (two levels) */
export const Waters: React.FC<{ t: number; reservoir?: number }> = ({ t, reservoir = WL }) => (
  <>
    <RiverWater t={t} y={reservoir} x0={-9000} x1={9000} z0={-18000} z1={2} color="#3f4c3c" tile={110} rough={0.12} />
    <RiverWater t={t} y={0} x0={-9000} x1={9000} z0={TOE_Z - 40} z1={14000} color="#55553f" tile={80} speed={1.6} rough={0.14} />
  </>
);

/* ---------------- dam ---------------- */
/** bake world-space UVs (triplanar-by-normal) so textures have a fixed metre scale */
const worldUV = (g: THREE.BufferGeometry, scale: number) => {
  const geo = g.index ? g.toNonIndexed() : g;
  geo.computeVertexNormals();
  const p = geo.attributes.position;
  const n = geo.attributes.normal;
  const uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    const ax = Math.abs(n.getX(i));
    const ay = Math.abs(n.getY(i));
    const az = Math.abs(n.getZ(i));
    let u = 0;
    let v = 0;
    if (ay >= ax && ay >= az) {
      u = p.getX(i);
      v = p.getZ(i);
    } else if (az >= ax) {
      u = p.getX(i);
      v = p.getY(i) + p.getZ(i) * 0.6;
    } else {
      u = p.getZ(i);
      v = p.getY(i);
    }
    uv[i * 2] = u / scale;
    uv[i * 2 + 1] = v / scale;
  }
  geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  return geo;
};

/** dam cross-section extruded along x between x0..x1 (world space geometry) */
const damBodyGeo = (x0: number, x1: number, crest = CREST, profileTop = CREST - 18) => {
  const sh = new THREE.Shape();
  // shape coords: (sx = -z, sy = y)
  sh.moveTo(0, BED - 20);
  sh.lineTo(0, crest);
  sh.lineTo(-17, crest);
  sh.lineTo(-17, profileTop);
  sh.lineTo(-(15 + (profileTop - (BED - 20)) * SLOPE), BED - 20);
  sh.closePath();
  const g = new THREE.ExtrudeGeometry(sh, { depth: x1 - x0, bevelEnabled: false });
  g.applyMatrix4(new THREE.Matrix4().makeRotationY(Math.PI / 2));
  g.applyMatrix4(new THREE.Matrix4().makeTranslation(x0, 0, 0));
  return worldUV(g, 60);
};

const boxGeo = (sx: number, sy: number, sz: number, px: number, py: number, pz: number, rx = 0) => {
  const g = new THREE.BoxGeometry(sx, sy, sz);
  if (rx) g.applyMatrix4(new THREE.Matrix4().makeRotationX(rx));
  g.applyMatrix4(new THREE.Matrix4().makeTranslation(px, py, pz));
  return g;
};

const merge = (geos: THREE.BufferGeometry[]) => {
  // simple merge (all non-indexed)
  const arrs = geos.map((g) => (g.index ? g.toNonIndexed() : g));
  let n = 0;
  arrs.forEach((g) => (n += g.attributes.position.count));
  const pos = new Float32Array(n * 3);
  let o = 0;
  arrs.forEach((g) => {
    pos.set(g.attributes.position.array as Float32Array, o * 3);
    o += g.attributes.position.count;
  });
  const out = new THREE.BufferGeometry();
  out.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  return worldUV(out, 60);
};

export const UNITS_L = Array.from({ length: 14 }, (_, i) => -960 + i * 42);
export const UNITS_R = Array.from({ length: 12 }, (_, i) => 380 + i * 44);
export const SPILL = { x0: -235, x1: 235, n: 22 };

const damGeos = (() => {
  let cache: { body: THREE.BufferGeometry; piers: THREE.BufferGeometry; powerhouse: THREE.BufferGeometry; roof: THREE.BufferGeometry; walls: THREE.BufferGeometry } | null = null;
  return () => {
    if (cache) return cache;
    const body = [damBodyGeo(-DAM_HALF, LIFT_X - 32), damBodyGeo(LIFT_X + 32, DAM_HALF)];
    // spillway piers running down the downstream face
    const piers: THREE.BufferGeometry[] = [];
    const pw = (SPILL.x1 - SPILL.x0) / SPILL.n;
    for (let i = 0; i <= SPILL.n; i++) {
      const x = SPILL.x0 + i * pw;
      const len = Math.hypot(CREST - 18 - BED, (CREST - 18 - BED) * SLOPE);
      const ang = Math.atan2(CREST - 18 - BED, (CREST - 18 - BED) * SLOPE);
      const g = new THREE.BoxGeometry(5.5, 9, len);
      g.applyMatrix4(new THREE.Matrix4().makeRotationX(ang));
      g.applyMatrix4(new THREE.Matrix4().makeTranslation(x, (CREST - 18 + BED) / 2 + 4, (faceZ(CREST - 18) + TOE_Z) / 2 + 3));
      piers.push(g);
      // hoist frame on the crest
      piers.push(boxGeo(4, 22, 30, x, CREST + 11, 4));
    }
    piers.push(boxGeo(SPILL.x1 - SPILL.x0 + 6, 6, 30, 0, CREST + 25, 4));
    // training walls separating spillway from tailraces
    const walls = [boxGeo(10, 42, 520, SPILL.x0 - 24, -9, TOE_Z + 250), boxGeo(10, 42, 520, SPILL.x1 + 24, -9, TOE_Z + 250)];
    // powerhouses at the toe
    const ph: THREE.BufferGeometry[] = [];
    const roof: THREE.BufferGeometry[] = [];
    const houses: [number, number][] = [
      [UNITS_L[0] - 30, UNITS_L[UNITS_L.length - 1] + 30],
      [UNITS_R[0] - 30, UNITS_R[UNITS_R.length - 1] + 30],
    ];
    houses.forEach(([a, b]) => {
      ph.push(boxGeo(b - a, 70, 62, (a + b) / 2, 5, TOE_Z - 4));
      roof.push(boxGeo(b - a + 2, 3, 64, (a + b) / 2, 41.5, TOE_Z - 4));
      // tailrace deck in front
      ph.push(boxGeo(b - a, 4, 26, (a + b) / 2, 10, TOE_Z + 40));
    });
    cache = { body: merge(body), piers: merge(piers), powerhouse: merge(ph), roof: merge(roof), walls: merge(walls) };
    return cache;
  };
})();

const penstockGeo = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => {
    if (g) return g;
    const yTop = 92;
    const yBot = 40;
    const pts = [
      new THREE.Vector3(0, yTop + 6, faceZ(yTop) - 6),
      new THREE.Vector3(0, yTop, faceZ(yTop) + 5),
      new THREE.Vector3(0, (yTop + yBot) / 2, faceZ((yTop + yBot) / 2) + 6),
      new THREE.Vector3(0, yBot + 2, faceZ(yBot) + 5),
      new THREE.Vector3(0, yBot - 6, faceZ(yBot) + 10),
    ];
    g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 40, 6.2, 20, false);
    return g;
  };
})();

const Penstocks: React.FC = () => {
  const geo = penstockGeo();
  const xs = [...UNITS_L, ...UNITS_R];
  const ref = React.useRef<THREE.InstancedMesh>(null);
  React.useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    xs.forEach((x, i) => {
      m.makeTranslation(x, 0, 0);
      ref.current!.setMatrixAt(i, m);
    });
    ref.current!.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[geo, undefined, xs.length]} castShadow receiveShadow>
      <meshStandardMaterial color="#8d8f8c" roughness={0.6} metalness={0.4} />
    </instancedMesh>
  );
};

const GantryCrane: React.FC<{ x: number; z?: number; color?: string }> = ({ x, z = 6, color = "#c8402e" }) => (
  <group position={[x, CREST, z]}>
    {[-12, 12].map((dx) =>
      [-9, 9].map((dz) => (
        <mesh key={`${dx}${dz}`} position={[dx, 18, dz]} castShadow>
          <boxGeometry args={[2.6, 36, 2.6]} />
          <meshStandardMaterial color={color} roughness={0.6} metalness={0.3} />
        </mesh>
      )),
    )}
    <mesh position={[0, 37, 0]} castShadow>
      <boxGeometry args={[30, 5, 22]} />
      <meshStandardMaterial color={color} roughness={0.6} metalness={0.3} />
    </mesh>
    <mesh position={[0, 41.5, 0]} castShadow>
      <boxGeometry args={[12, 4, 10]} />
      <meshStandardMaterial color="#e9e6df" roughness={0.6} />
    </mesh>
  </group>
);

export const Dam: React.FC<{ cranes?: boolean; liftY?: number; liftShip?: boolean }> = ({ cranes = true, liftY = 0, liftShip = false }) => {
  const g = damGeos();
  const tex = useMemo(() => concreteTex(), []);
  return (
    <group>
      <mesh geometry={g.body} castShadow receiveShadow>
        <meshStandardMaterial map={tex} roughness={0.88} color="#cdc9c0" />
      </mesh>
      <mesh geometry={g.piers} castShadow receiveShadow>
        <meshStandardMaterial map={tex} roughness={0.88} color="#c9c5bc" />
      </mesh>
      <mesh geometry={g.walls} castShadow receiveShadow>
        <meshStandardMaterial map={tex} roughness={0.9} color="#cdc9c0" />
      </mesh>
      <mesh geometry={g.powerhouse} castShadow receiveShadow>
        <meshStandardMaterial map={tex} roughness={0.85} color="#d9d8d4" />
      </mesh>
      <mesh geometry={g.roof} castShadow receiveShadow>
        <meshStandardMaterial color="#6f7a80" roughness={0.7} metalness={0.2} />
      </mesh>
      <PowerhouseWindows />
      <Penstocks />
      {cranes && (
        <>
          <GantryCrane x={-700} z={-2} />
          <GantryCrane x={-420} z={-2} color="#d9a21b" />
          <GantryCrane x={560} z={-2} />
          <GantryCrane x={800} z={-2} color="#d9a21b" />
        </>
      )}
      <ShipLift chamberY={liftY} ship={liftShip} />
      <Locks />
    </group>
  );
};

/** dark window band on the powerhouse facades (one plane, no thin geometry) */
const PowerhouseWindows: React.FC = () => {
  const tex = useMemo(
    () =>
      canvasTex("phWin", 256, (ctx, n) => {
        ctx.fillStyle = "#d9d8d4";
        ctx.fillRect(0, 0, n, n);
        ctx.fillStyle = "#3d4a52";
        for (let x = 0; x < n; x += 32) ctx.fillRect(x + 6, 40, 20, 150);
      }),
    [],
  );
  const houses: [number, number][] = [
    [UNITS_L[0] - 30, UNITS_L[UNITS_L.length - 1] + 30],
    [UNITS_R[0] - 30, UNITS_R[UNITS_R.length - 1] + 30],
  ];
  return (
    <>
      {houses.map(([a, b]) => {
        const t = tex.clone();
        t.needsUpdate = true;
        t.repeat.set((b - a) / 16, 1);
        return (
          <mesh key={a} position={[(a + b) / 2, 26, TOE_Z + 27.2]} receiveShadow>
            <planeGeometry args={[b - a, 28]} />
            <meshStandardMaterial map={t} roughness={0.5} metalness={0.1} />
          </mesh>
        );
      })}
    </>
  );
};

/* ---------------- ship ---------------- */
const shipHullGeo = (() => {
  const cache: Record<number, THREE.BufferGeometry> = {};
  return (L: number) => {
    if (cache[L]) return cache[L];
    const B = L * 0.16;
    const s = new THREE.Shape();
    s.moveTo(-L / 2, -B / 2);
    s.lineTo(L / 2 - B, -B / 2);
    s.quadraticCurveTo(L / 2, -B / 2, L / 2, 0);
    s.quadraticCurveTo(L / 2, B / 2, L / 2 - B, B / 2);
    s.lineTo(-L / 2, B / 2);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, { depth: 7, bevelEnabled: true, bevelSize: 0.6, bevelThickness: 0.6, bevelSegments: 2 });
    g.rotateX(-Math.PI / 2);
    g.translate(0, -3, 0);
    cache[L] = g;
    return g;
  };
})();

const CONT = ["#b5442f", "#2f5f8a", "#d2a23a", "#4b7a4d", "#8a8f94", "#c46a2b"];
export const Ship: React.FC<{ position: [number, number, number]; rotY?: number; L?: number; seed?: number; hull?: string }> = ({
  position,
  rotY = 0,
  L = 85,
  seed = 1,
  hull = "#3b3f46",
}) => {
  const B = L * 0.16;
  const rows = Math.floor((L * 0.55) / 6.4);
  return (
    <group position={position} rotation={[0, rotY, 0]}>
      <mesh geometry={shipHullGeo(L)} castShadow receiveShadow>
        <meshStandardMaterial color={hull} roughness={0.6} metalness={0.2} />
      </mesh>
      {/* white bridge at the stern */}
      <mesh position={[-L / 2 + 7, 8, 0]} castShadow receiveShadow>
        <boxGeometry args={[10, 9, B * 0.85]} />
        <meshStandardMaterial color="#efefea" roughness={0.6} />
      </mesh>
      <mesh position={[-L / 2 + 7, 13.5, 0]} castShadow>
        <boxGeometry args={[7, 2.4, B * 0.95]} />
        <meshStandardMaterial color="#e7e7e2" roughness={0.5} />
      </mesh>
      <mesh position={[-L / 2 + 11.6, 13.5, 0]}>
        <boxGeometry args={[0.3, 1.4, B * 0.8]} />
        <meshStandardMaterial color="#26323a" roughness={0.2} metalness={0.5} />
      </mesh>
      {/* containers */}
      {Array.from({ length: rows }).map((_, i) =>
        [0, 1].map((lv) => (
          <mesh key={`${i}-${lv}`} position={[-L / 2 + 16 + i * 6.4, 6.6 + lv * 2.7, 0]} castShadow receiveShadow>
            <boxGeometry args={[6.0, 2.6, B * 0.82]} />
            <meshStandardMaterial color={CONT[Math.floor(rand(seed * 31 + i * 7 + lv) * CONT.length)]} roughness={0.7} metalness={0.2} />
          </mesh>
        )),
      )}
    </group>
  );
};

/* ---------------- ship lift ---------------- */
export const LIFT = { z0: 8, z1: 132, inner: 20 };
export const ShipLift: React.FC<{ chamberY: number; ship?: boolean; t?: number }> = ({ chamberY, ship = false }) => {
  const tex = useMemo(() => concreteTex(), []);
  const towersZ = [24, 56, 88, 120];
  const side = LIFT.inner / 2 + 14;
  return (
    <group position={[LIFT_X, 0, 0]}>
      {towersZ.map((z) =>
        [-side, side].map((x) => (
          <mesh key={`${x}${z}`} position={[x, (BED + CREST + 38) / 2, z]} castShadow receiveShadow>
            <boxGeometry args={[24, CREST + 38 - BED, 26]} />
            <meshStandardMaterial map={tex} color="#dad6ce" roughness={0.88} />
          </mesh>
        )),
      )}
      {/* machine hall on top */}
      <mesh position={[0, CREST + 46, 72]} castShadow receiveShadow>
        <boxGeometry args={[side * 2 + 26, 16, 124]} />
        <meshStandardMaterial color="#e8e6e0" roughness={0.6} />
      </mesh>
      <mesh position={[0, CREST + 55, 72]} castShadow>
        <boxGeometry args={[side * 2 + 28, 2.5, 126]} />
        <meshStandardMaterial color="#5b6a73" roughness={0.6} metalness={0.3} />
      </mesh>
      {/* upper aqueduct to the reservoir */}
      <mesh position={[0, WL - 6, -40]} castShadow receiveShadow>
        <boxGeometry args={[LIFT.inner + 10, 12, 100]} />
        <meshStandardMaterial map={tex} color="#d4d0c8" roughness={0.9} />
      </mesh>
      {/* chamber */}
      <group position={[0, chamberY, 70]}>
        <mesh position={[0, -4, 0]} castShadow receiveShadow>
          <boxGeometry args={[LIFT.inner + 3, 6, 124]} />
          <meshStandardMaterial color="#56606a" roughness={0.5} metalness={0.6} />
        </mesh>
        {[-1, 1].map((s) => (
          <mesh key={s} position={[s * (LIFT.inner / 2 + 1), 1.5, 0]} castShadow receiveShadow>
            <boxGeometry args={[2, 6, 124]} />
            <meshStandardMaterial color="#6a737b" roughness={0.5} metalness={0.6} />
          </mesh>
        ))}
        <mesh position={[0, -0.6, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[LIFT.inner, 120]} />
          <meshStandardMaterial color="#4c5a50" roughness={0.1} />
        </mesh>
        {ship && <Ship position={[0, 0.2, 2]} rotY={-Math.PI / 2} L={82} seed={4} />}
      </group>
    </group>
  );
};

/* ---------------- five-step locks ---------------- */
export const Locks: React.FC = () => {
  const tex = useMemo(() => concreteTex(), []);
  const z0 = -420;
  const z1 = 1320;
  const n = LOCK_LEVELS.length;
  const len = (z1 - z0) / n;
  const prev = [WL, ...LOCK_LEVELS];
  return (
    <group position={[LOCK_X, 0, 0]}>
      {LOCK_LEVELS.map((lv, i) => {
        const zc = z0 + len * (i + 0.5);
        const top = prev[i] + 5;
        const bot = lv - 14;
        return (
          <group key={i}>
            {[-48, 0, 48].map((x) => (
              <mesh key={x} position={[x, (top + bot) / 2, zc]} castShadow receiveShadow>
                <boxGeometry args={[x === 0 ? 16 : 14, top - bot, len]} />
                <meshStandardMaterial map={tex} color="#d6d2ca" roughness={0.9} />
              </mesh>
            ))}
            {/* gate block at the upstream end of the chamber */}
            <mesh position={[0, (top + bot) / 2, z0 + len * i]} castShadow receiveShadow>
              <boxGeometry args={[110, top - bot, 10]} />
              <meshStandardMaterial map={tex} color="#c9c5bd" roughness={0.9} />
            </mesh>
            {[-24, 24].map((x) => (
              <mesh key={x} position={[x, lv, zc]} rotation={[-Math.PI / 2, 0, 0]}>
                <planeGeometry args={[34, len - 10]} />
                <meshStandardMaterial color="#4e5c4f" roughness={0.08} />
              </mesh>
            ))}
          </group>
        );
      })}
    </group>
  );
};

/* ---------------- spillway jets + spray ---------------- */
const foamTex = () =>
  canvasTex("foam", 256, (ctx, n) => {
    const img = ctx.createImageData(n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const v = fbm(x / 22, y / 6, 4);
        const l = 200 + v * 55;
        img.data[i] = l;
        img.data[i + 1] = l;
        img.data[i + 2] = l * 0.98;
        img.data[i + 3] = 255 * Math.min(1, 0.55 + v * 0.6);
      }
    ctx.putImageData(img, 0, 0);
  });
const puffTex = () =>
  canvasTex("puff", 256, (ctx, n) => {
    const img = ctx.createImageData(n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const r = Math.hypot(x - n / 2, y - n / 2) / (n / 2);
        const v = fbm(x / 30, y / 30, 4);
        const a = Math.max(0, 1 - r) ** 1.6 * (0.5 + v);
        img.data[i] = 245;
        img.data[i + 1] = 245;
        img.data[i + 2] = 242;
        img.data[i + 3] = Math.min(255, a * 255);
      }
    ctx.putImageData(img, 0, 0);
  });

const jetGeo = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => {
    if (g) return g;
    // parabolic sheet leaving a mid-height outlet
    const y0 = 62;
    const z0 = faceZ(y0) + 2;
    const pts: THREE.Vector3[] = [];
    for (let i = 0; i <= 24; i++) {
      const s = i / 24;
      const z = z0 + s * 150;
      const y = y0 + s * 22 - s * s * 95;
      pts.push(new THREE.Vector3(0, y, z));
    }
    g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 48, 5, 10, false);
    return g;
  };
})();

export const SpillJets: React.FC<{ t: number; amount: number }> = ({ t, amount }) => {
  const ft = useMemo(() => {
    const x = foamTex().clone();
    x.needsUpdate = true;
    x.wrapS = x.wrapT = THREE.RepeatWrapping;
    x.repeat.set(3, 2);
    return x;
  }, []);
  ft.offset.set(-t * 1.4, 0);
  const pt = useMemo(() => puffTex(), []);
  if (amount <= 0.01) return null;
  const pw = (SPILL.x1 - SPILL.x0) / SPILL.n;
  const jets = Array.from({ length: SPILL.n }, (_, i) => SPILL.x0 + (i + 0.5) * pw);
  const puffs = Array.from({ length: 70 }, (_, i) => i);
  return (
    <group>
      {jets.map((x) => (
        <mesh key={x} geometry={jetGeo()} position={[x, 0, 0]} scale={[1.4, 1, 1]}>
          <meshStandardMaterial map={ft} transparent opacity={0.92 * amount} roughness={0.6} color="#f4f4f0" depthWrite={false} />
        </mesh>
      ))}
      {puffs.map((i) => {
        const life = (t * 0.35 + rand(i * 3)) % 1;
        const x = SPILL.x0 + rand(i * 5) * (SPILL.x1 - SPILL.x0);
        const z = faceZ(0) + 150 + rand(i * 7) * 90 + life * 120;
        const y = 4 + life * 70;
        const sc = 40 + life * 90;
        return (
          <sprite key={i} position={[x, y, z]} scale={[sc, sc, 1]}>
            <spriteMaterial map={pt} transparent opacity={amount * 0.5 * Math.sin(life * Math.PI)} depthWrite={false} fog />
          </sprite>
        );
      })}
    </group>
  );
};

/* ---------------- shoreline village (for the relocation beat) ---------------- */
export const findShore = (z: number, level: number, dir = -1) => {
  // walk from the river centre outwards until terrain rises above level
  const cx = riverX(z);
  for (let d = 0; d < 5000; d += 5) {
    const x = cx + dir * d;
    if (H(x, z) > level) return x;
  }
  return cx + dir * 1000;
};

export const ShoreVillage: React.FC<{ n?: number; seed?: number }> = ({ n = 46, seed = 5 }) => {
  const houses = useMemo(() => {
    const out: { p: [number, number, number]; r: number; s: [number, number, number]; roof: string }[] = [];
    for (let i = 0; i < 600 && out.length < n; i++) {
      const a = rand(seed + i * 3) * Math.PI * 2;
      const rr = Math.sqrt(rand(seed + i * 5)) * 170;
      const x = VILLAGE[0] + Math.cos(a) * rr;
      const z = VILLAGE[1] + Math.sin(a) * rr;
      if (out.some((o) => Math.hypot(o.p[0] - x, o.p[2] - z) < 17)) continue;
      const w = 10 + rand(seed + i * 7) * 6;
      out.push({ p: [x, H(x, z), z], r: Math.round(rand(seed + i) * 2) * 0.12, s: [w, 7 + rand(i) * 6, w * 0.65], roof: rand(i * 11) > 0.45 ? "#4b4f55" : "#7a4a38" });
    }
    return out;
  }, [n, seed]);
  return (
    <group>
      {houses.map((h, i) => (
        <group key={i} position={h.p} rotation={[0, h.r, 0]}>
          <mesh position={[0, h.s[1] / 2 - 1, 0]} castShadow receiveShadow>
            <boxGeometry args={[h.s[0], h.s[1] + 2, h.s[2]]} />
            <meshStandardMaterial color="#e3ded2" roughness={0.85} />
          </mesh>
          <mesh position={[0, h.s[1] + 1.4, 0]} rotation={[0, Math.PI / 4, 0]} scale={[1, 1, h.s[2] / h.s[0]]} castShadow>
            <coneGeometry args={[h.s[0] * 0.75, 4.2, 4, 1]} />
            <meshStandardMaterial color={h.roof} roughness={0.8} />
          </mesh>
        </group>
      ))}
    </group>
  );
};

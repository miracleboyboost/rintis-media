/**
 * Boeing 767-233 C-GAUN in the 1983 Air Canada livery (after the Toronto 14 Jul 1984 photo and the Gimli photos).
 * Units: metres. Aircraft frame: +x forward (nose), +y up, +z = starboard (right wing). Origin: fuselage centre line at the wing box.
 * Real dimensions: length 48.51, span 47.57, height 15.85, fuselage 5.03 wide x 5.41 high, wing sweep ~31.5 deg.
 */
import React, { useMemo } from "react";
import * as THREE from "three";
import { canvasTex } from "./util";

export const X_NOSE = 24.2;
export const X_TAIL = -24.3;
export const GROUND_Y = -5.05; // ground plane in aircraft frame with the gear down and the jet sitting level
export const MAIN_X = -1.6;
export const NOSE_X = 18.1;
export const ENGINE_Z = 7.75;
export const ENGINE_FRONT = 5.6;
export const ENGINE_Y = -3.0;

export const AC_RED = "#b5432c"; // Air Canada 1980s rust red
const PAINT = "#ecebe6";

/* ------------------------------------------------------------------ fuselage section along x */
export const section = (x: number) => {
  let top = 2.705, bot = -2.705, hw = 2.515;
  if (x > 15.5) {
    const s = Math.min(1, (x - 15.5) / (X_NOSE - 15.5));
    const f = Math.pow(Math.max(0, 1 - Math.pow(s, 2.3)), 0.5);
    // the nose droops: the top line falls faster than the bottom one (cockpit roof slope)
    const topF = Math.pow(Math.max(0, 1 - Math.pow(s, 1.75)), 0.55);
    top = -0.55 * s + (2.705 + 0.55 * s) * topF;
    bot = -0.55 * s - (2.705 - 0.55 * s) * f;
    hw = 2.515 * Math.pow(Math.max(0, 1 - Math.pow(s, 2.1)), 0.5);
  } else if (x < -7.5) {
    const s = Math.min(1, (-7.5 - x) / (-7.5 - X_TAIL));
    top = 2.705 - (2.705 - 1.62) * Math.pow(s, 1.9);
    bot = -2.705 + (2.705 + 0.98) * Math.pow(s, 1.25);
    hw = 2.515 - (2.515 - 0.3) * Math.pow(s, 1.55);
  }
  return { cy: (top + bot) / 2, hh: Math.max(0.02, (top - bot) / 2), hw: Math.max(0.02, hw) };
};

const fuselageGeo = () => {
  const NX = 220, NT = 96;
  const xs: number[] = [];
  for (let i = 0; i <= NX; i++) {
    const k = i / NX;
    // denser near the nose and the tail cone
    const kk = k < 0.5 ? 0.5 * Math.pow(k * 2, 1.15) : 1 - 0.5 * Math.pow((1 - k) * 2, 1.35);
    xs.push(X_TAIL + (X_NOSE - X_TAIL) * kk);
  }
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  for (let i = 0; i <= NX; i++) {
    const x = xs[i];
    const { cy, hh, hw } = section(x);
    for (let j = 0; j <= NT; j++) {
      const th = (j / NT) * Math.PI * 2;
      // slightly squarer lower lobe (cargo hold) - superellipse below the floor
      const c = Math.cos(th), s = Math.sin(th);
      const e = c < 0 ? 2.25 : 2.0;
      const yy = Math.sign(c) * Math.pow(Math.abs(c), 2 / e);
      const zz = Math.sign(s) * Math.pow(Math.abs(s), 2 / e);
      pos.push(x, cy + hh * yy, hw * zz);
      uv.push((x - X_TAIL) / (X_NOSE - X_TAIL), j / NT);
    }
  }
  for (let i = 0; i < NX; i++)
    for (let j = 0; j < NT; j++) {
      const a = i * (NT + 1) + j, b = a + NT + 1;
      idx.push(a, a + 1, b, b, a + 1, b + 1);
    }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
};

/* ------------------------------------------------------------------ livery texture (u = along x, v = angle from top, clockwise to +z) */
const TW = 8192, TH = 2048;
const U = (x: number) => ((x - X_TAIL) / (X_NOSE - X_TAIL)) * TW;
/** v (px) of a point at height y on the given side (+1 right / -1 left) for the section at x */
const V = (x: number, y: number, side: 1 | -1) => {
  const { cy, hh } = section(x);
  const c = Math.max(-1, Math.min(1, (y - cy) / hh));
  const th = Math.acos(c); // 0 top .. pi bottom
  return ((side > 0 ? th : Math.PI * 2 - th) / (Math.PI * 2)) * TH;
};

const liveryTex = () =>
  canvasTex(
    TW,
    TH,
    (g) => {
      g.fillStyle = PAINT;
      g.fillRect(0, 0, TW, TH);
      // belly: very light grey below the lower lobe
      g.fillStyle = "#d9dbdc";
      g.fillRect(0, TH * 0.4, TW, TH * 0.2);
      const band = (side: 1 | -1, y0: number, y1: number, color: string, xFrom = X_TAIL, xTo = X_NOSE) => {
        // band heights are given for the constant section and follow the section proportionally (converges at nose/tail)
        const c0 = y0 / 2.705, c1 = y1 / 2.705;
        const Vc = (x: number, c: number) => {
          const { cy, hh } = section(x);
          return V(x, cy + c * hh, side);
        };
        g.fillStyle = color;
        g.beginPath();
        const pts: [number, number][] = [];
        for (let x = xFrom; x <= xTo; x += 0.1) pts.push([U(x), Vc(x, c1)]);
        for (let x = xTo; x >= xFrom; x -= 0.1) pts.push([U(x), Vc(x, c0)]);
        pts.forEach(([a, b], i) => (i ? g.lineTo(a, b) : g.moveTo(a, b)));
        g.closePath();
        g.fill();
      };
      for (const side of [1, -1] as const) {
        // cheatline: rust red through the windows, from the tail cone to under the cockpit
        band(side, -0.12, 1.12, AC_RED, X_TAIL + 0.4, 22.9);
        // windows (dark) inside the band
        const win = (x: number) => {
          const u = U(x), v0 = V(x, 0.72, side), v1 = V(x, 0.36, side);
          const w = 0.24 * (TW / 48.5);
          g.fillStyle = "#20262c";
          const y = Math.min(v0, v1), h = Math.abs(v1 - v0);
          g.beginPath();
          g.roundRect(u - w / 2, y, w, h, w * 0.45);
          g.fill();
        };
        for (let x = 15.6; x > -14.2; x -= 0.508) {
          if (x < 16.2 && x > 14.9) continue;
          if (x < 0.4 && x > -1.6) continue; // overwing exit
          win(x);
        }
        // doors: thin outlines
        const door = (x: number, w: number, y0: number, y1: number) => {
          g.strokeStyle = "rgba(60,60,60,0.55)";
          g.lineWidth = 4;
          const a = U(x - w / 2), b = U(x + w / 2);
          const p0 = V(x, y1, side), p1 = V(x, y0, side);
          g.strokeRect(a, Math.min(p0, p1), b - a, Math.abs(p1 - p0));
        };
        door(15.55, 1.07, -1.25, 0.95);
        door(-13.6, 1.07, -1.25, 0.95);
        door(-0.6, 0.55, -0.1, 0.95);
        // cockpit windows
        g.fillStyle = "#1b2026";
        const cw = (x0: number, x1: number, ya: number, yb: number, yc: number, yd: number) => {
          g.beginPath();
          g.moveTo(U(x0), V(x0, ya, side));
          g.lineTo(U(x1), V(x1, yb, side));
          g.lineTo(U(x1), V(x1, yc, side));
          g.lineTo(U(x0), V(x0, yd, side));
          g.closePath();
          g.fill();
        };
        cw(21.15, 21.95, 1.65, 1.38, 0.95, 1.05);
        cw(20.45, 21.05, 1.82, 1.68, 1.08, 1.14);
        cw(19.75, 20.35, 1.92, 1.86, 1.16, 1.2);
        // titles: AIR CANADA above the cheatline, forward of the wing
        g.save();
        const x0 = 4.2, x1 = 13.6;
        const v = V(9, 1.62, side);
        g.translate((U(x0) + U(x1)) / 2, v);
        if (side < 0) g.rotate(Math.PI);
        g.fillStyle = AC_RED;
        g.font = `700 ${Math.round(0.95 * (TH / 16.5))}px Helvetica, Arial, sans-serif`;
        g.textAlign = "center";
        g.textBaseline = "middle";
        const sx = (U(x1) - U(x0)) / g.measureText("AIR CANADA").width;
        g.scale(sx, 1);
        g.fillText("AIR CANADA", 0, 0);
        g.restore();
        // small maple roundel near the front door
        g.save();
        g.translate(U(17.2), V(17.2, 1.5, side));
        g.fillStyle = AC_RED;
        g.beginPath();
        g.arc(0, 0, 0.32 * (TH / 16.5), 0, Math.PI * 2);
        g.fill();
        g.restore();
        // registration on the rear fuselage
        g.save();
        g.translate(U(-17.5), V(-17.5, 1.5, side));
        if (side < 0) g.rotate(Math.PI);
        g.fillStyle = "#2a2a2a";
        g.font = `600 ${Math.round(0.42 * (TH / 16.5))}px Helvetica, Arial, sans-serif`;
        g.textAlign = "center";
        g.textBaseline = "middle";
        g.fillText("C-GAUN", 0, 0);
        g.restore();
      }
      // front windshield panes across the top seam
      g.fillStyle = "#1b2026";
      {
        const xa = 21.98, xb = 22.62;
        const top = (x: number, y: number) => [V(x, y, 1), V(x, y, -1)];
        const [ra, la] = top(xa, 1.4), [rb, lb] = top(xb, 1.02);
        const [ra2, la2] = top(xa, 2.6), [rb2, lb2] = top(xb, 2.6);
        g.beginPath(); g.moveTo(U(xa), Math.min(ra2, 4)); g.lineTo(U(xa), ra); g.lineTo(U(xb), rb); g.lineTo(U(xb), Math.min(rb2, 4)); g.closePath(); g.fill();
        g.beginPath(); g.moveTo(U(xa), Math.max(la2, TH - 4)); g.lineTo(U(xa), la); g.lineTo(U(xb), lb); g.lineTo(U(xb), Math.max(lb2, TH - 4)); g.closePath(); g.fill();
        g.fillRect(U(xa), 0, U(xb) - U(xa), 4); g.fillRect(U(xa), TH - 4, U(xb) - U(xa), 4);
        // centre post
        g.fillStyle = PAINT; g.fillRect(U(xa), 0, U(xb) - U(xa), 10); g.fillRect(U(xa), TH - 10, U(xb) - U(xa), 10);
      }
      // tail cone red
      g.fillStyle = AC_RED;
      g.fillRect(0, 0, U(X_TAIL + 0.55), TH);
      // panel seams (very faint)
      g.fillStyle = "rgba(90,95,100,0.10)";
      for (let x = -22; x < 22; x += 1.9) g.fillRect(U(x), 0, 2, TH);
      // radome seam
      g.fillStyle = "rgba(120,120,120,0.35)";
      g.fillRect(U(23.2), 0, 3, TH);
    },
    [1, 1],
    false,
  );

/* ------------------------------------------------------------------ lifting surfaces */
export type Station = { le: [number, number, number]; chord: number; t: number };
/** span axis given by station positions; chord along -x; thickness along `thick` (y for wings, z for the fin) */
export const surfaceGeo = (st: Station[], thick: "y" | "z", camber = 0.25, n = 28) => {
  const cs: number[] = [];
  for (let i = 0; i <= n; i++) cs.push(0.5 - 0.5 * Math.cos((i / n) * Math.PI));
  const yt = (c: number, t: number) => 5 * t * (0.2969 * Math.sqrt(c) - 0.126 * c - 0.3516 * c * c + 0.2843 * c * c * c - 0.1036 * c * c * c * c);
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const ring = 2 * n; // upper TE->LE (n+1), lower LE+1 -> TE-1 (n-1)
  st.forEach((s, k) => {
    const pts: [number, number][] = [];
    for (let i = n; i >= 0; i--) pts.push([cs[i], yt(cs[i], s.t) * (1 + camber)]);
    for (let i = 1; i < n; i++) pts.push([cs[i], -yt(cs[i], s.t) * (1 - camber)]);
    pts.forEach(([c, h]) => {
      const x = s.le[0] - c * s.chord;
      const th = h * s.chord;
      if (thick === "y") pos.push(x, s.le[1] + th, s.le[2]);
      else pos.push(x, s.le[1], s.le[2] + th);
      uv.push(c, k / (st.length - 1));
    });
  });
  for (let k = 0; k < st.length - 1; k++)
    for (let i = 0; i < ring; i++) {
      const a = k * ring + i, b = k * ring + ((i + 1) % ring), c = a + ring, d = b + ring;
      idx.push(a, c, b, b, c, d);
    }
  // caps
  for (const k of [0, st.length - 1]) {
    const base = k * ring;
    for (let i = 1; i < ring - 1; i++) {
      if (k === 0) idx.push(base, base + i + 1, base + i);
      else idx.push(base, base + i, base + i + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
};

export const mirrorZ = (g: THREE.BufferGeometry) => {
  const m = g.clone();
  m.scale(1, 1, -1);
  const ix = m.getIndex()!.array as Uint32Array | Uint16Array;
  for (let i = 0; i < ix.length; i += 3) {
    const t = ix[i + 1];
    ix[i + 1] = ix[i + 2];
    ix[i + 2] = t;
  }
  m.getIndex()!.needsUpdate = true;
  m.computeVertexNormals();
  return m;
};

export const WING: Station[] = [
  { le: [6.0, -1.62, 1.6], chord: 12.3, t: 0.15 },
  { le: [5.6, -1.6, 2.3], chord: 11.9, t: 0.15 },
  { le: [1.32, -1.0, 8.6], chord: 8.0, t: 0.125 },
  { le: [-8.2, 0.55, 23.4], chord: 2.45, t: 0.1 },
  { le: [-8.55, 0.6, 23.78], chord: 2.05, t: 0.09 },
];
const FIN: Station[] = [
  { le: [-11.2, 1.7, 0], chord: 9.8, t: 0.1 },
  { le: [-12.6, 3.0, 0], chord: 8.7, t: 0.1 },
  { le: [-19.0, 10.45, 0], chord: 3.3, t: 0.09 },
  { le: [-19.25, 10.65, 0], chord: 3.0, t: 0.08 },
];
const STAB: Station[] = [
  { le: [-16.4, 1.0, 0.4], chord: 5.9, t: 0.1 },
  { le: [-22.15, 2.0, 9.3], chord: 1.9, t: 0.08 },
];

/** wing skin: light grey with flap/slat lines (u = chord 0 LE .. 1 TE, v = span) */
const wingTex = () =>
  canvasTex(
    1024,
    1024,
    (g) => {
      g.fillStyle = "#b7bcc0";
      g.fillRect(0, 0, 1024, 1024);
      // leading-edge slats, bare metal
      g.fillStyle = "#c9ced2";
      g.fillRect(0, 0, 0.12 * 1024, 1024);
      g.fillStyle = "rgba(70,75,80,0.55)";
      g.fillRect(0.12 * 1024, 0, 3, 1024);
      // flaps / ailerons hinge lines
      g.fillRect(0.74 * 1024, 0, 3, 1024);
      for (const v of [0.12, 0.33, 0.5, 0.67, 0.85]) g.fillRect(0.74 * 1024, v * 1024, 0.26 * 1024, 3);
      for (let i = 0; i < 40; i++) g.fillRect(0.12 * 1024 + (i % 2) * 300 + 120, (i / 40) * 1024, 300, 1);
      g.fillStyle = "rgba(60,64,70,0.18)";
      for (let i = 1; i < 14; i++) g.fillRect(0, (i / 14) * 1024, 1024, 2);
    },
    [1, 1],
  );

/** fin: red with a white ring and maple leaf, both sides (planar u = x, v = y) */
const FIN_X0 = -22.6, FIN_X1 = -11.0, FIN_Y0 = 1.6, FIN_Y1 = 10.8;
const mapleLeaf = (g: CanvasRenderingContext2D, cx: number, cy: number, s: number) => {
  // stylised 11-point maple leaf, unit coordinates (y up), drawn into canvas (y down)
  const P: [number, number][] = [
    [0, 1.0], [0.12, 0.74], [0.3, 0.82], [0.25, 0.42], [0.55, 0.62], [0.6, 0.5], [0.86, 0.56], [0.78, 0.3], [0.9, 0.26],
    [0.5, -0.06], [0.58, -0.2], [0.06, -0.14], [0.06, -0.52], [-0.06, -0.52], [-0.06, -0.14], [-0.58, -0.2], [-0.5, -0.06],
    [-0.9, 0.26], [-0.78, 0.3], [-0.86, 0.56], [-0.6, 0.5], [-0.55, 0.62], [-0.25, 0.42], [-0.3, 0.82], [-0.12, 0.74],
  ];
  g.beginPath();
  P.forEach(([x, y], i) => (i ? g.lineTo(cx + x * s, cy - y * s) : g.moveTo(cx + x * s, cy - y * s)));
  g.closePath();
  g.fill();
};
const finTex = () =>
  canvasTex(
    2048,
    2048,
    (g) => {
      g.fillStyle = AC_RED;
      g.fillRect(0, 0, 2048, 2048);
      const px = (x: number) => ((x - FIN_X0) / (FIN_X1 - FIN_X0)) * 2048;
      const py = (y: number) => (1 - (y - FIN_Y0) / (FIN_Y1 - FIN_Y0)) * 2048;
      const cx = px(-17.4), cy = py(6.6), R = (2.3 / (FIN_X1 - FIN_X0)) * 2048;
      g.strokeStyle = "#f1efe9";
      g.lineWidth = R * 0.16;
      g.beginPath();
      g.arc(cx, cy, R, 0, Math.PI * 2);
      g.stroke();
      g.fillStyle = "#f1efe9";
      mapleLeaf(g, cx, cy + R * 0.12, R * 0.66);
      // rudder hinge line
      g.fillStyle = "rgba(40,10,5,0.35)";
      g.save();
      g.translate(px(-19.0), py(1.6));
      g.rotate(-0.35);
      g.fillRect(0, -2048, 4, 2400);
      g.restore();
    },
    [1, 1],
  );

const planarUV = (geo: THREE.BufferGeometry, ax: "xy" | "xz", x0: number, x1: number, y0: number, y1: number) => {
  const p = geo.getAttribute("position");
  const uv: number[] = [];
  for (let i = 0; i < p.count; i++) {
    const a = p.getX(i), b = ax === "xy" ? p.getY(i) : p.getZ(i);
    uv.push((a - x0) / (x1 - x0), (b - y0) / (y1 - y0));
  }
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  return geo;
};

/* ------------------------------------------------------------------ engine (JT9D-7R4) */
const nacelleGeo = () => {
  // profile from the inlet lip (x=0) back; lathe around +y then rotated to x
  const pr: [number, number][] = [
    [1.08, 0.0], [1.2, -0.05], [1.33, -0.35], [1.38, -0.9], [1.37, -2.0], [1.3, -3.4], [1.17, -4.55], [1.12, -4.62],
  ];
  const pts = pr.map(([r, x]) => new THREE.Vector2(r, x));
  const g = new THREE.LatheGeometry(pts, 96);
  g.rotateZ(-Math.PI / 2); // lathe axis y -> x (profile x<=0 runs backwards from the lip)
  g.computeVertexNormals();
  return g;
};
const lipGeo = () => {
  const pts = [new THREE.Vector2(1.0, 0.25), new THREE.Vector2(1.05, 0.04), new THREE.Vector2(1.13, -0.03), new THREE.Vector2(1.22, -0.04), new THREE.Vector2(1.3, -0.25)];
  const g = new THREE.LatheGeometry(pts, 96);
  g.rotateZ(-Math.PI / 2);
  return g;
};
const coreGeo = () => {
  const pr: [number, number][] = [
    [0.92, -4.2], [0.86, -4.7], [0.72, -5.6], [0.58, -6.25], [0.5, -6.3], [0.34, -6.7], [0.06, -7.25],
  ];
  const g = new THREE.LatheGeometry(pr.map(([r, x]) => new THREE.Vector2(r, x)), 64);
  g.rotateZ(-Math.PI / 2);
  return g;
};

const fanGeo = () => {
  // fan disc: 40 blades as thin twisted boxes merged + hub
  const geos: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 40; i++) {
    const b = new THREE.BoxGeometry(0.035, 0.74, 0.2, 1, 4, 1);
    const p = b.getAttribute("position");
    for (let k = 0; k < p.count; k++) {
      const y = p.getY(k);
      const tw = 0.9 - (y + 0.37) * 0.8; // twist root->tip
      const z = p.getZ(k), x = p.getX(k);
      p.setXYZ(k, x * Math.cos(tw) - z * Math.sin(tw), y + 0.37 + 0.3, x * Math.sin(tw) + z * Math.cos(tw));
    }
    b.rotateX((i / 40) * Math.PI * 2);
    geos.push(b);
  }
  const merged = mergeGeos(geos);
  merged.computeVertexNormals();
  return merged;
};
const mergeGeos = (gs: THREE.BufferGeometry[]) => {
  const pos: number[] = [], idx: number[] = [];
  let off = 0;
  for (const g of gs) {
    const ng = g.index ? g : g;
    const p = ng.getAttribute("position");
    for (let i = 0; i < p.count; i++) pos.push(p.getX(i), p.getY(i), p.getZ(i));
    const ix = ng.getIndex()!.array;
    for (let i = 0; i < ix.length; i++) idx.push(ix[i] + off);
    off += p.count;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  return g;
};

export type PlaneMats = ReturnType<typeof usePlaneMats>;
export const usePlaneMats = (env: THREE.Texture) =>
  useMemo(() => {
    const paint = new THREE.MeshPhysicalMaterial({ map: liveryTex(), roughness: 0.42, metalness: 0, clearcoat: 0.6, clearcoatRoughness: 0.25, envMap: env, envMapIntensity: 0.55 });
    const wing = new THREE.MeshStandardMaterial({ map: wingTex(), roughness: 0.48, metalness: 0.35, envMap: env, envMapIntensity: 0.7 });
    const fin = new THREE.MeshPhysicalMaterial({ map: finTex(), roughness: 0.42, clearcoat: 0.5, clearcoatRoughness: 0.3, envMap: env, envMapIntensity: 0.55 });
    const white = new THREE.MeshPhysicalMaterial({ color: PAINT, roughness: 0.42, clearcoat: 0.5, envMap: env, envMapIntensity: 0.55 });
    const fairing = new THREE.MeshStandardMaterial({ color: "#cfd2d4", roughness: 0.5, envMap: env, envMapIntensity: 0.5 });
    const metal = new THREE.MeshStandardMaterial({ color: "#c5cacf", metalness: 0.9, roughness: 0.28, envMap: env, envMapIntensity: 1.0 });
    const darkMetal = new THREE.MeshStandardMaterial({ color: "#5d6267", metalness: 0.75, roughness: 0.45, envMap: env, envMapIntensity: 0.8 });
    const inlet = new THREE.MeshStandardMaterial({ color: "#3b3f44", metalness: 0.4, roughness: 0.6, side: THREE.DoubleSide, envMap: env, envMapIntensity: 0.4 });
    const fan = new THREE.MeshStandardMaterial({ color: "#8f969c", metalness: 0.85, roughness: 0.35, envMap: env, envMapIntensity: 0.9 });
    const tyre = new THREE.MeshStandardMaterial({ color: "#2b2c2f", roughness: 0.82 });
    const strut = new THREE.MeshStandardMaterial({ color: "#a9adb1", metalness: 0.8, roughness: 0.3, envMap: env });
    const gearBay = new THREE.MeshStandardMaterial({ color: "#6f7478", roughness: 0.7 });
    const red = new THREE.MeshPhysicalMaterial({ color: AC_RED, roughness: 0.42, clearcoat: 0.5, envMap: env, envMapIntensity: 0.5 });
    const ghost = new THREE.MeshStandardMaterial({ map: wingTex(), color: "#dfe7ee", roughness: 0.4, metalness: 0.1, transparent: true, opacity: 0.3, depthWrite: false, envMap: env, envMapIntensity: 0.6 });
    return { paint, wing, fin, white, fairing, metal, darkMetal, inlet, fan, tyre, strut, gearBay, red, ghost };
  }, [env]);

const useGeos = () =>
  useMemo(() => {
    const fus = fuselageGeo();
    const wingR = surfaceGeo(WING, "y", 0.3);
    const wingL = mirrorZ(wingR);
    const fin = planarUV(surfaceGeo(FIN, "z", 0), "xy", FIN_X0, FIN_X1, FIN_Y0, FIN_Y1);
    const stabR = surfaceGeo(STAB, "y", 0);
    const stabL = mirrorZ(stabR);
    const nac = nacelleGeo(), lip = lipGeo(), core = coreGeo(), fan = fanGeo();
    // wing-to-body fairing: flattened ellipsoid under the centre section
    const fair = new THREE.SphereGeometry(1, 64, 32);
    // pylon: slim fairing in engine coordinates (front of the inlet at x = 0), ramping up from the nacelle top into the wing
    const sh = new THREE.Shape();
    sh.moveTo(-0.7, 1.3);
    sh.bezierCurveTo(-1.8, 1.42, -3.0, 1.75, -3.9, 1.98);
    sh.lineTo(-7.2, 2.0);
    sh.lineTo(-7.2, 1.55);
    sh.bezierCurveTo(-6.6, 1.3, -6.0, 1.2, -5.2, 1.22);
    sh.lineTo(-0.7, 1.3);
    const pyl = new THREE.ExtrudeGeometry(sh, { depth: 0.38, bevelEnabled: true, bevelThickness: 0.06, bevelSize: 0.05, bevelSegments: 3, curveSegments: 24 });
    pyl.translate(0, 0, -0.19);
    pyl.computeVertexNormals();
    return { fus, wingR, wingL, fin, stabR, stabL, nac, lip, core, fan, fair, pyl };
  }, []);

export type GearState = "down" | "up" | "noseCollapsed";
export type PlaneProps = {
  env: THREE.Texture;
  gear?: GearState;
  fanL?: number; // fan rotation (radians)
  fanR?: number;
  rat?: number; // 0 stowed .. 1 deployed
  ratSpin?: number;
  flaps?: number; // degrees
  shadows?: boolean;
  ghost?: boolean; // see-through wings with the fuel tanks drawn inside
  fuel?: number; // 0..1 of the tank span filled
  need?: boolean; // dashed outline of a full tank
};

/** wing station interpolated at span z (right wing) */
const wingAt = (z: number): Station => {
  for (let i = 1; i < WING.length; i++) {
    const a = WING[i - 1], b = WING[i];
    if (z <= b.le[2]) {
      const k = (z - a.le[2]) / (b.le[2] - a.le[2]);
      const L = (u: number, v: number) => u + (v - u) * k;
      return { le: [L(a.le[0], b.le[0]), L(a.le[1], b.le[1]), z], chord: L(a.chord, b.chord), t: L(a.t, b.t) };
    }
  }
  return WING[WING.length - 1];
};
const TANK_Z0 = 2.6, TANK_Z1 = 16.5;
/** fuel volume inside the wing box (front spar 15% .. rear spar 62% chord), from the root out to fraction f of the tank span */
export const tankGeo = (f: number) => {
  const z1 = TANK_Z0 + Math.max(0.02, f) * (TANK_Z1 - TANK_Z0);
  const st: Station[] = [];
  for (let i = 0; i <= 8; i++) {
    const z = TANK_Z0 + ((z1 - TANK_Z0) * i) / 8;
    const w = wingAt(z);
    st.push({ le: [w.le[0] - 0.15 * w.chord, w.le[1] + 0.01, z], chord: 0.47 * w.chord, t: w.t * 0.62 / 0.47 * 0.75 });
  }
  return surfaceGeo(st, "y", 0.2, 12);
};

export const Plane: React.FC<PlaneProps> = ({ env, gear = "up", fanL = 0, fanR = 0, rat = 0, ratSpin = 0, flaps = 0, shadows = true, ghost = false, fuel = 0, need = false }) => {
  const m = usePlaneMats(env);
  const G = useGeos();
  const cs = shadows;
  const engine = (side: 1 | -1, fan: number) => (
    <group position={[ENGINE_FRONT, ENGINE_Y, side * ENGINE_Z]}>
      <mesh geometry={G.nac} material={m.white} castShadow={cs} receiveShadow={cs} />
      <mesh geometry={G.lip} material={m.metal} />
      {/* inlet duct */}
      <mesh position={[-0.6, 0, 0]} rotation={[0, 0, Math.PI / 2]} material={m.inlet}>
        <cylinderGeometry args={[1.05, 1.05, 1.3, 64, 1, true]} />
      </mesh>
      <group position={[-0.75, 0, 0]} rotation={[fan, 0, 0]}>
        <mesh geometry={G.fan} material={m.fan} />
        {/* spinner */}
        <mesh position={[0.32, 0, 0]} rotation={[0, 0, -Math.PI / 2]} material={m.darkMetal}>
          <coneGeometry args={[0.34, 0.75, 48]} />
        </mesh>
      </group>
      <mesh position={[-1.0, 0, 0]} rotation={[0, 0, Math.PI / 2]} material={m.inlet}>
        <circleGeometry args={[1.04, 48]} />
      </mesh>
      <mesh geometry={G.core} material={m.darkMetal} castShadow={cs} />
      {/* pylon */}
      <mesh geometry={G.pyl} material={m.white} castShadow={cs} />
    </group>
  );
  const bogie = (side: 1 | -1) => (
    <group position={[MAIN_X, 0, side * 4.65]}>
      <mesh position={[0.15, -2.9, 0]} material={m.strut} castShadow={cs}>
        <cylinderGeometry args={[0.17, 0.2, 3.3, 24]} />
      </mesh>
      <mesh position={[0, -4.48, 0]} rotation={[0, 0, Math.PI / 2]} material={m.strut} castShadow={cs}>
        <cylinderGeometry args={[0.12, 0.12, 2.1, 16]} />
      </mesh>
      {[-0.72, 0.72].map((dx) =>
        [-0.45, 0.45].map((dz) => (
          <group key={`${dx}${dz}`} position={[dx, GROUND_Y + 0.585, dz]} rotation={[Math.PI / 2, 0, 0]}>
            <mesh material={m.tyre} castShadow={cs}>
              <cylinderGeometry args={[0.585, 0.585, 0.38, 40]} />
            </mesh>
            <mesh position={[0, dz > 0 ? -0.195 : 0.195, 0]} material={m.strut}>
              <cylinderGeometry args={[0.3, 0.3, 0.02, 32]} />
            </mesh>
          </group>
        )),
      )}
      {/* gear door */}
      <mesh position={[0.1, -2.6, side * 0.32]} material={m.white} castShadow={cs}>
        <boxGeometry args={[1.6, 2.2, 0.05]} />
      </mesh>
    </group>
  );
  const noseGear = (
    <group position={[NOSE_X, 0, 0]}>
      <mesh position={[0, -3.5, 0]} material={m.strut} castShadow={cs}>
        <cylinderGeometry args={[0.12, 0.14, 2.6, 20]} />
      </mesh>
      {[-0.32, 0.32].map((dz) => (
        <mesh key={dz} position={[0, GROUND_Y + 0.5, dz]} rotation={[Math.PI / 2, 0, 0]} material={m.tyre} castShadow={cs}>
          <cylinderGeometry args={[0.5, 0.5, 0.3, 36]} />
        </mesh>
      ))}
    </group>
  );
  const flapRad = (flaps * Math.PI) / 180;
  return (
    <group>
      <mesh geometry={G.fus} material={m.paint} castShadow={cs} receiveShadow={cs} />
      <mesh geometry={G.fair} position={[-1.2, -2.05, 0]} scale={[9.6, 1.05, 2.75]} material={m.fairing} castShadow={cs} />
      {ghost ? (
        <>
          <Tanks fuel={fuel} need={need} />
          <mesh geometry={G.wingR} material={m.ghost} renderOrder={5} />
          <mesh geometry={G.wingL} material={m.ghost} renderOrder={5} />
        </>
      ) : (
        <>
          <mesh geometry={G.wingR} material={m.wing} castShadow={cs} receiveShadow={cs} />
          <mesh geometry={G.wingL} material={m.wing} castShadow={cs} receiveShadow={cs} />
        </>
      )}
      <mesh geometry={G.fin} material={m.fin} castShadow={cs} />
      <mesh geometry={G.stabR} material={m.white} castShadow={cs} />
      <mesh geometry={G.stabL} material={m.white} castShadow={cs} />
      {engine(1, fanR)}
      {engine(-1, fanL)}
      {/* flap track fairings under the wing */}
      {[1, -1].map((s) =>
        [4.2, 11.5, 15.5].map((z) => {
          const k = (z - 2.3) / (23.78 - 2.3);
          const te = THREE.MathUtils.lerp(5.6 - 11.9, -8.55 - 2.05, k) + 1.2;
          const y = THREE.MathUtils.lerp(-1.6, 0.6, k) - 0.35;
          return (
            <mesh key={`${s}${z}`} position={[te, y, s * z]} scale={[2.2, 0.32, 0.3]} rotation={[0, 0, flapRad * 0.5]} material={m.wing}>
              <sphereGeometry args={[1, 24, 12]} />
            </mesh>
          );
        }),
      )}
      {gear !== "up" && bogie(1)}
      {gear !== "up" && bogie(-1)}
      {gear === "down" && noseGear}
      {/* ram air turbine: swings down out of the right wing-to-body fairing; strut + small pod + two-blade propeller */}
      {rat > 0 && (
        <group position={[-5.0, -2.75, 1.55]} rotation={[0, 0, (1 - rat) * 1.45]}>
          <mesh position={[0, -0.55, 0]} rotation={[0, 0, 0.12]} material={m.strut}>
            <boxGeometry args={[0.16, 1.1, 0.12]} />
          </mesh>
          <group position={[0.1, -1.12, 0]}>
            <mesh rotation={[0, 0, Math.PI / 2]} material={m.white}>
              <capsuleGeometry args={[0.13, 0.42, 8, 24]} />
            </mesh>
            <group position={[0.38, 0, 0]} rotation={[ratSpin, 0, 0]}>
              <mesh rotation={[0, 0, -Math.PI / 2]} material={m.darkMetal}>
                <coneGeometry args={[0.13, 0.26, 24]} />
              </mesh>
              {[0, Math.PI].map((a) => (
                <group key={a} rotation={[a, 0, 0]}>
                  <mesh position={[0, 0.3, 0]} rotation={[0.35, 0, 0]} material={m.darkMetal}>
                    <boxGeometry args={[0.035, 0.52, 0.13]} />
                  </mesh>
                </group>
              ))}
            </group>
          </group>
        </group>
      )}
    </group>
  );
};

const fuelMat = new THREE.MeshStandardMaterial({ color: "#e8a21c", emissive: "#5a3300", emissiveIntensity: 0.35, roughness: 0.35, metalness: 0.0 });
const needMat = new THREE.LineDashedMaterial({ color: "#ffd43b", dashSize: 0.45, gapSize: 0.3, linewidth: 1 });
const Tanks: React.FC<{ fuel: number; need: boolean }> = ({ fuel, need }) => {
  const g = useMemo(() => {
    const r = tankGeo(fuel);
    return { r, l: mirrorZ(r) };
  }, [fuel]);
  const full = useMemo(() => {
    const r = new THREE.EdgesGeometry(tankGeo(1), 25);
    const l = new THREE.EdgesGeometry(mirrorZ(tankGeo(1)), 25);
    const a = new THREE.LineSegments(r, needMat), b = new THREE.LineSegments(l, needMat);
    a.computeLineDistances();
    b.computeLineDistances();
    a.renderOrder = b.renderOrder = 6;
    return [a, b];
  }, []);
  return (
    <>
      {fuel > 0.005 && <mesh geometry={g.r} material={fuelMat} />}
      {fuel > 0.005 && <mesh geometry={g.l} material={fuelMat} />}
      {need && <primitive object={full[0]} />}
      {need && <primitive object={full[1]} />}
    </>
  );
};

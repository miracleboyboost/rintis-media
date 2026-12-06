import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { fbm } from "./DamWorld";
import { rand } from "../theme";

/*
  Geological cut-away block ("diorama") under Centralia.  1 unit = 1 m.
  The block spans x0..x1, z0..z1 (front face at z = z1), from the surface (y = 0) down to -D.
  World objects above are clipped to the block with `blockClip()`.
*/
export type Block = { x0: number; x1: number; z0: number; z1: number; D: number };
export const BLOCK: Block = { x0: -300, x1: 300, z0: -250, z1: 60, D: 130 };

/** anthracite seams: top surface y(x) and thickness. Seam A outcrops at the old strip-mine pit (west). */
export const SEAMS = [
  { top: (x: number) => -15 - (x + 300) * 0.055, th: 5 },
  { top: (x: number) => -66 - (x + 300) * 0.045, th: 6 },
];
export const PIT = { x: -266, z: -20, rx: 24, rz: 30, depth: 17 };
export const pitDig = (x: number, z: number) => {
  const d = Math.hypot((x - PIT.x) / PIT.rx, (z - PIT.z) / PIT.rz);
  if (d >= 1.15) return 0;
  const k = Math.min(1, Math.max(0, (1.15 - d) / 0.45));
  const terr = Math.floor(k * 4) / 4; // stepped benches like a strip-mine
  const smooth = k * k * (3 - 2 * k);
  return -PIT.depth * (0.55 * smooth + 0.45 * terr) + (fbm(x / 6, z / 6, 2) - 0.5) * 1.2 * k;
};

export const blockClip = (b: Block = BLOCK) => [
  new THREE.Plane(new THREE.Vector3(1, 0, 0), -b.x0),
  new THREE.Plane(new THREE.Vector3(-1, 0, 0), b.x1),
  new THREE.Plane(new THREE.Vector3(0, 0, 1), -b.z0),
  new THREE.Plane(new THREE.Vector3(0, 0, -1), b.z1),
];

/* tunnels (gangways along z inside each seam, cross-cuts along x, rock slopes between seams) */
export type Tun = { a: THREE.Vector3; b: THREE.Vector3; w: number; h: number };
export const tunnels = (b: Block = BLOCK): Tun[] => {
  const out: Tun[] = [];
  const gx = [-200, -140, -80, -20, 40, 100, 160, 220];
  SEAMS.forEach((s, si) => {
    for (const x of gx) {
      const y = s.top(x) - s.th + 1.8;
      out.push({ a: new THREE.Vector3(x, y, b.z0 + 30), b: new THREE.Vector3(x, y, b.z1 + 0.5), w: 3.6, h: 3.2 });
    }
    for (const z of [-20, -100, -180]) {
      for (let i = 0; i + 1 < gx.length; i++) {
        if (rand(si * 31 + i * 7 + z) < 0.2) continue;
        const x0 = gx[i];
        const x1 = gx[i + 1];
        out.push({ a: new THREE.Vector3(x0, s.top(x0) - s.th + 1.8, z), b: new THREE.Vector3(x1, s.top(x1) - s.th + 1.8, z), w: 3.2, h: 3.0 });
      }
    }
  });
  // slopes (inclines) connecting seam A to seam B
  for (const [x, z] of [
    [-110, -60],
    [70, -140],
    [190, -40],
  ]) {
    out.push({ a: new THREE.Vector3(x, SEAMS[0].top(x) - 3, z), b: new THREE.Vector3(x + 40, SEAMS[1].top(x + 40) - 3, z), w: 3, h: 2.8 });
  }
  return out;
};

/* ---------- strata colouring ---------- */
const strataRGB = (x: number, y: number): [number, number, number] => {
  // seams
  for (const s of SEAMS) {
    const t = s.top(x);
    if (y <= t && y >= t - s.th) {
      const g = fbm(x / 3, y / 1.2, 3);
      const v = 22 + g * 26;
      return [v, v + 1, v + 4];
    }
  }
  if (y > -1.2) {
    const g = fbm(x / 4, y * 2, 3);
    return [70 + g * 30, 52 + g * 22, 38 + g * 16];
  }
  if (y > -7) {
    const g = fbm(x / 8, y, 3);
    return [128 + g * 34, 96 + g * 26, 66 + g * 18];
  }
  // dipping sandstone / shale beds parallel to the seams
  const dip = y + (x + 300) * 0.05;
  const bed = fbm(dip / 2.6, x / 90, 3);
  const g = fbm(x / 5, y / 5, 3);
  const sand = bed > 0.5;
  const base = sand ? [150, 138, 118] : [92, 92, 90];
  const k = (g - 0.5) * 36 + (fbm(dip / 0.7, x / 30, 2) - 0.5) * 14 + (fbm(x * 2.2, y * 2.2, 2) - 0.5) * 26;
  return [base[0] + k, base[1] + k, base[2] + k * 0.9];
};

const faceCanvas = (key: string, w: number, h: number, fx: (u: number) => number, D: number) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const ctx = c.getContext("2d")!;
  const img = ctx.createImageData(w, h);
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      const x = fx(i / (w - 1));
      const y = -(j / (h - 1)) * D;
      const [r, g, b] = strataRGB(x, y);
      const k = (j * w + i) * 4;
      img.data[k] = r;
      img.data[k + 1] = g;
      img.data[k + 2] = b;
      img.data[k + 3] = 255;
    }
  ctx.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 16;
  t.name = key;
  return t;
};
const TEXC: Record<string, THREE.Texture> = {};
const faceTex = (key: string, w: number, h: number, fx: (u: number) => number, D: number) => (TEXC[key] ??= faceCanvas(key, w, h, fx, D));

/** fire glow painted onto the front face (seam bands burn behind the spreading front) */
const useFireMap = (b: Block, front: number, t: number, enabled: boolean, hole?: { x: number; w: number; y0: number; y1: number }) =>
  useMemo(() => {
    const W = 1024;
    const H = 256;
    const c = document.createElement("canvas");
    c.width = W;
    c.height = H;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, W, H);
    if (enabled) {
      const X = (x: number) => ((x - b.x0) / (b.x1 - b.x0)) * W;
      const Y = (y: number) => (-y / b.D) * H;
      for (let si = 0; si < SEAMS.length; si++) {
        const s = SEAMS[si];
        const step = (b.x1 - b.x0) / W;
        for (let px = 0; px < W; px++) {
          const x = b.x0 + (px + 0.5) * step;
          if (x >= front) break;
          const behind = front - x;
          const flick = 0.82 + 0.18 * (fbm(x / 14 + t * 0.6, si * 3.3, 2) - 0.5) * 2;
          const hot = Math.min(1, behind / 25) * (0.55 + 0.45 * fbm(x / 9, si * 5 + t * 0.4, 2));
          const edge = Math.exp(-((behind - 4) ** 2) / 40);
          const a = Math.min(1, (hot * 0.8 + edge * 0.9) * flick);
          const y0 = Y(s.top(x) + 1.0);
          const y1 = Y(s.top(x) - s.th - 1.0);
          const g = ctx.createLinearGradient(0, y0 - 10, 0, y1 + 10);
          g.addColorStop(0, "rgba(255,90,20,0)");
          g.addColorStop(0.3, `rgba(255,${110 + edge * 80},30,${a})`);
          g.addColorStop(0.7, `rgba(255,${110 + edge * 80},30,${a})`);
          g.addColorStop(1, "rgba(255,90,20,0)");
          ctx.fillStyle = g;
          ctx.fillRect(px, y0 - 10, 1, y1 - y0 + 20);
        }
      }
      ctx.globalCompositeOperation = "lighter";
      if (hole) {
        // heat rising up the collapse shaft
        const g = ctx.createRadialGradient(X(hole.x), Y(hole.y1), 0, X(hole.x), Y(hole.y1), X(hole.x + 3.5) - X(hole.x));
        g.addColorStop(0, "rgba(255,110,40,0.35)");
        g.addColorStop(1, "rgba(255,110,40,0)");
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, W, H);
      }
    }
    const tx = new THREE.CanvasTexture(c);
    tx.colorSpace = THREE.SRGBColorSpace;
    return tx;
  }, [b, front, t, enabled, hole]);

/** the cut-away earth block with tunnel mouths in the front face */
export const EarthBlock: React.FC<{
  b?: Block;
  t: number;
  front?: number; // x of the fire front (≤ x0 = no fire)
  rockOpacity?: number;
  holes?: { x: number; y: number; w: number; h: number }[];
  shaft?: { x: number; w: number; y0: number; y1: number };
  showTunnels?: boolean;
  burnGlow?: number;
  xray?: number;
}> = ({ b = BLOCK, t, front = -1e9, rockOpacity = 1, holes, shaft, showTunnels = true, burnGlow = 1, xray = 0 }) => {
  const tun = useMemo(() => tunnels(b), [b]);
  const mouth = useMemo(() => holes ?? tun.filter((k) => Math.abs(k.b.z - b.z1) < 1).map((k) => ({ x: k.b.x, y: k.b.y, w: k.w, h: k.h })), [holes, tun, b]);
  const geo = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(b.x0, -b.D);
    s.lineTo(b.x1, -b.D);
    s.lineTo(b.x1, 0);
    if (shaft) {
      s.lineTo(shaft.x + shaft.w / 2, 0);
      s.lineTo(shaft.x + shaft.w / 2, shaft.y1);
      s.lineTo(shaft.x - shaft.w / 2, shaft.y1);
      s.lineTo(shaft.x - shaft.w / 2, 0);
    }
    s.lineTo(b.x0, 0);
    s.closePath();
    for (const m of mouth) {
      const h = new THREE.Path();
      // arched mouth: flat floor, rounded crown
      h.moveTo(m.x - m.w / 2, m.y - m.h / 2);
      h.lineTo(m.x + m.w / 2, m.y - m.h / 2);
      h.lineTo(m.x + m.w / 2, m.y + m.h / 2 - 0.6);
      h.quadraticCurveTo(m.x, m.y + m.h / 2 + 0.5, m.x - m.w / 2, m.y + m.h / 2 - 0.6);
      h.closePath();
      s.holes.push(h);
    }
    const g = new THREE.ShapeGeometry(s, 8);
    const p = g.attributes.position;
    const uv = g.attributes.uv;
    for (let i = 0; i < p.count; i++) uv.setXY(i, (p.getX(i) - b.x0) / (b.x1 - b.x0), 1 + p.getY(i) / b.D);
    g.translate(0, 0, b.z1);
    return g;
  }, [b, mouth, shaft]);
  const fw = 2048;
  const fh = Math.min(2048, Math.max(512, Math.round((fw * b.D) / (b.x1 - b.x0) / 4) * 4));
  const frontTex = faceTex(`front${b.x0}${b.x1}${b.D}`, fw, fh, (u) => b.x0 + u * (b.x1 - b.x0), b.D);
  const sideR = faceTex(`sideR${b.x1}${b.D}`, 1024, 512, () => b.x1, b.D);
  const sideL = faceTex(`sideL${b.x0}${b.D}`, 1024, 512, () => b.x0, b.D);
  for (const tx of [frontTex, sideR, sideL]) tx.flipY = true;
  const fire = useFireMap(b, front, Math.round(t * 30) / 30, front > b.x0 || !!shaft, shaft);
  const mats = useMemo(() => {
    const mk = (map: THREE.Texture, em?: THREE.Texture) =>
      new THREE.MeshStandardMaterial({
        map,
        emissiveMap: em ?? null,
        emissive: em ? new THREE.Color("#ffffff") : new THREE.Color("#000000"),
        emissiveIntensity: em ? 1.6 : 0,
        roughness: 0.95,
        transparent: rockOpacity < 1,
        opacity: rockOpacity,
        depthWrite: rockOpacity >= 1,
        side: THREE.FrontSide,
      });
    return { front: mk(frontTex, fire), r: mk(sideR), l: mk(sideL), bottom: new THREE.MeshStandardMaterial({ color: "#3a3936", roughness: 1, transparent: rockOpacity < 1, opacity: rockOpacity }) };
  }, [frontTex, sideR, sideL, fire, rockOpacity]);
  useLayoutEffect(() => () => fire.dispose(), [fire]);
  const W = b.x1 - b.x0;
  const L = b.z1 - b.z0;
  return (
    <group>
      <mesh geometry={geo} material={mats.front} receiveShadow renderOrder={rockOpacity < 1 ? 3 : 0} />
      <mesh position={[b.x1, -b.D / 2, (b.z0 + b.z1) / 2]} rotation={[0, Math.PI / 2, 0]} material={mats.r} renderOrder={rockOpacity < 1 ? 2 : 0}>
        <planeGeometry args={[L, b.D]} />
      </mesh>
      <mesh position={[b.x0, -b.D / 2, (b.z0 + b.z1) / 2]} rotation={[0, -Math.PI / 2, 0]} material={mats.l} renderOrder={rockOpacity < 1 ? 2 : 0}>
        <planeGeometry args={[L, b.D]} />
      </mesh>
      <mesh position={[(b.x0 + b.x1) / 2, -b.D, (b.z0 + b.z1) / 2]} rotation={[Math.PI / 2, 0, 0]} material={mats.bottom}>
        <planeGeometry args={[W, L]} />
      </mesh>
      {showTunnels && <Tunnels list={tun} front={front} t={t} glow={burnGlow} />}
      {shaft && <ShaftTube b={b} s={shaft} />}
      {xray > 0 && <XRay list={tun} a={xray} />}
    </group>
  );
};

/** tunnels as hollow rock tubes with timber sets; glow once the fire front passes */
export const Tunnels: React.FC<{ list: Tun[]; front: number; t: number; glow?: number }> = ({ list, front, t, glow = 1 }) => {
  const timber = useMemo(() => new THREE.MeshStandardMaterial({ color: "#6b4a2e", roughness: 0.9 }), []);
  return (
    <>
      {list.map((k, i) => {
        const len = k.a.distanceTo(k.b);
        const mid = k.a.clone().lerp(k.b, 0.5);
        const dir = k.b.clone().sub(k.a).normalize();
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), dir);
        const minX = Math.min(k.a.x, k.b.x);
        const burn = front > minX ? Math.min(1, (front - minX) / 30) : 0;
        const fl = 0.8 + 0.2 * Math.sin(t * 6 + i * 1.7);
        const sets = Math.floor(len / 6);
        return (
          <group key={i} position={mid} quaternion={q}>
            <mesh>
              <boxGeometry args={[k.w, k.h, len]} />
              <meshStandardMaterial color="#2a2622" roughness={1} side={THREE.BackSide} emissive="#ff5a14" emissiveIntensity={burn * glow * 1.6 * fl} />
            </mesh>
            {Array.from({ length: sets }).map((_, j) => {
              const z = -len / 2 + 3 + j * 6;
              return (
                <group key={j} position={[0, 0, z]}>
                  <mesh material={timber} position={[-k.w / 2 + 0.2, 0, 0]}>
                    <boxGeometry args={[0.25, k.h, 0.25]} />
                  </mesh>
                  <mesh material={timber} position={[k.w / 2 - 0.2, 0, 0]}>
                    <boxGeometry args={[0.25, k.h, 0.25]} />
                  </mesh>
                  <mesh material={timber} position={[0, k.h / 2 - 0.2, 0]}>
                    <boxGeometry args={[k.w, 0.25, 0.25]} />
                  </mesh>
                </group>
              );
            })}
          </group>
        );
      })}
    </>
  );
};

/** the 1.2 m collapse shaft behind the face (half-cylinder back wall) */
const ShaftTube: React.FC<{ b: Block; s: { x: number; w: number; y0: number; y1: number } }> = ({ b, s }) => {
  const h = s.y0 - s.y1;
  return (
    <group>
    <mesh position={[s.x, s.y1 + 0.01, b.z1 - s.w / 4]} rotation={[-Math.PI / 2, 0, 0]}>
      <planeGeometry args={[s.w, s.w / 2]} />
      <meshStandardMaterial color="#2a211b" roughness={1} />
    </mesh>
    <mesh position={[s.x, s.y1 + h / 2, b.z1]}>
      <cylinderGeometry args={[s.w / 2, s.w / 2, h, 24, 8, true, Math.PI / 2, Math.PI]} />
      <meshStandardMaterial color="#4a4038" roughness={1} side={THREE.BackSide} />
    </mesh>
    </group>
  );
};

/** see-through "x-ray" overlay of the tunnel network (drawn over the opaque rock) */
const XRay: React.FC<{ list: Tun[]; a: number }> = ({ list, a }) => {
  const mat = useMemo(() => new THREE.MeshBasicMaterial({ color: "#ffc24a", transparent: true, depthTest: false, depthWrite: false, toneMapped: false }), []);
  mat.opacity = a * 0.55;
  return (
    <>
      {list.map((k, i) => {
        const len = k.a.distanceTo(k.b);
        const mid = k.a.clone().lerp(k.b, 0.5);
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), k.b.clone().sub(k.a).normalize());
        return (
          <mesh key={i} position={mid} quaternion={q} material={mat} renderOrder={20}>
            <boxGeometry args={[k.w, k.h, len]} />
          </mesh>
        );
      })}
    </>
  );
};

import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { DesertSky } from "./Desert";
import { rand } from "../theme";

/* ---------- textures ---------- */
const cache: Record<string, THREE.Texture> = {};
const once = (k: string, f: () => THREE.Texture) => (cache[k] ??= f());
const canvasTex = (w: number, h: number, draw: (c: CanvasRenderingContext2D) => void, srgb = true) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
};

/** procedural water normal map (smooth noise -> normals) */
const waterNormals = () =>
  once("wn", () => {
    const N = 256;
    const h = new Float32Array(N * N);
    // tileable value noise, several octaves
    const lattice = (g: number, seed: number) => {
      const v = new Float32Array(g * g);
      for (let i = 0; i < g * g; i++) v[i] = rand(i * 1.37 + seed);
      return (x: number, y: number) => {
        const fx = (x / N) * g;
        const fy = (y / N) * g;
        const x0 = Math.floor(fx);
        const y0 = Math.floor(fy);
        const tx = fx - x0;
        const ty = fy - y0;
        const sx = tx * tx * (3 - 2 * tx);
        const sy = ty * ty * (3 - 2 * ty);
        const at = (a: number, b: number) => v[((b % g) + g) % g * g + (((a % g) + g) % g)];
        const a = at(x0, y0) * (1 - sx) + at(x0 + 1, y0) * sx;
        const b = at(x0, y0 + 1) * (1 - sx) + at(x0 + 1, y0 + 1) * sx;
        return a * (1 - sy) + b * sy;
      };
    };
    [8, 16, 32, 64].forEach((g, k) => {
      const f = lattice(g, k * 10);
      const amp = 1 / (k + 1);
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) h[y * N + x] += f(x, y) * amp;
    });
    return canvasTex(
      N,
      N,
      (ctx) => {
        const img = ctx.createImageData(N, N);
        for (let y = 0; y < N; y++)
          for (let x = 0; x < N; x++) {
            const dx = h[y * N + ((x + 1) % N)] - h[y * N + ((x - 1 + N) % N)];
            const dy = h[((y + 1) % N) * N + x] - h[((y - 1 + N) % N) * N + x];
            const v = new THREE.Vector3(-dx * 6, -dy * 6, 1).normalize();
            const i = (y * N + x) * 4;
            img.data[i] = (v.x * 0.5 + 0.5) * 255;
            img.data[i + 1] = (v.y * 0.5 + 0.5) * 255;
            img.data[i + 2] = (v.z * 0.5 + 0.5) * 255;
            img.data[i + 3] = 255;
          }
        ctx.putImageData(img, 0, 0);
      },
      false,
    );
  });

const facadeTex = (variant: number) =>
  once(`fac${variant}`, () =>
    canvasTex(256, 512, (ctx) => {
      const base = ["#5d7186", "#6e8494", "#4e6476", "#7b8c99"][variant % 4];
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, 256, 512);
      const cols = 8;
      const rows = 24;
      for (let r = 0; r < rows; r++)
        for (let c = 0; c < cols; c++) {
          const v = rand(variant * 1000 + r * 31 + c);
          ctx.fillStyle = v > 0.92 ? "#e9d9a8" : v > 0.6 ? "#9fb3c4" : "#3e5264";
          ctx.fillRect(c * 32 + 3, r * 21 + 3, 26, 15);
        }
      ctx.fillStyle = "rgba(220,228,236,0.55)";
      for (let c = 0; c <= cols; c++) ctx.fillRect(c * 32, 0, 3, 512);
      for (let r = 0; r <= rows; r++) ctx.fillRect(0, r * 21, 256, 2);
    }),
  );

const concreteTex = () =>
  once("conc", () =>
    canvasTex(256, 256, (ctx) => {
      ctx.fillStyle = "#b9b6ae";
      ctx.fillRect(0, 0, 256, 256);
      for (let i = 0; i < 9000; i++) {
        const v = rand(i) * 30 - 15;
        ctx.fillStyle = `rgba(${170 + v},${168 + v},${160 + v},0.6)`;
        ctx.fillRect(rand(i * 3) * 256, rand(i * 7) * 256, 2, 2);
      }
      ctx.strokeStyle = "rgba(90,90,90,0.25)";
      ctx.lineWidth = 2;
      for (let y = 0; y < 256; y += 64) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(256, y);
        ctx.stroke();
      }
    }),
  );

const grassTex = () =>
  once("grass", () =>
    canvasTex(256, 256, (ctx) => {
      ctx.fillStyle = "#4d7a3a";
      ctx.fillRect(0, 0, 256, 256);
      for (let i = 0; i < 12000; i++) {
        const v = rand(i) * 40 - 20;
        ctx.fillStyle = `rgba(${70 + v},${120 + v},${55 + v},0.7)`;
        ctx.fillRect(rand(i * 3) * 256, rand(i * 7) * 256, 2, 3);
      }
    }),
  );

/* ---------- sky presets ---------- */
export const TropicSky: React.FC<{ rain?: number; center?: [number, number, number]; size?: number; elevation?: number }> = ({
  rain = 0,
  center = [0, 0, 0],
  size = 400,
  elevation = 25,
}) => (
  <DesertSky
    elevation={elevation}
    azimuth={210}
    turbidity={rain > 0.5 ? 18 : 9}
    exposure={rain > 0.5 ? 0.36 : 0.45}
    fogColor={rain > 0.5 ? "#6e7a84" : "#b4c3cf"}
    fogNear={rain > 0.5 ? 220 : 600}
    fogFar={rain > 0.5 ? 2600 : 6000}
    sunIntensity={rain > 0.5 ? 0.9 : 2.8}
    sunColor={rain > 0.5 ? "#cfd8e0" : "#fff3e2"}
    hemi={rain > 0.5 ? 1.0 : 0.6}
    envGround="#5f7466"
    shadowSize={size}
    shadowCenter={center}
  />
);

/* ---------- water ---------- */
export const Water: React.FC<{ t: number; y?: number; size?: number; position?: [number, number]; color?: string; rough?: number; w?: number; d?: number }> = ({
  t,
  y = 0,
  size = 6000,
  position = [0, 0],
  color = "#1d4450",
  rough = 0.22,
  w,
  d,
}) => {
  const n = waterNormals();
  const mat = useMemo(() => {
    const tex = n.clone();
    tex.needsUpdate = true;
    tex.repeat.set(90, 90);
    return new THREE.MeshPhysicalMaterial({
      color,
      roughness: rough,
      metalness: 0.0,
      normalMap: tex,
      normalScale: new THREE.Vector2(0.5, 0.5),
      clearcoat: 0.25,
      clearcoatRoughness: 0.1,
      envMapIntensity: 0.32,
    });
  }, [n, color, rough]);
  (mat.normalMap as THREE.Texture).offset.set(t * 0.012, t * 0.007);
  return (
    <mesh position={[position[0], y, position[1]]} rotation={[-Math.PI / 2, 0, 0]} material={mat} receiveShadow>
      <planeGeometry args={[w ?? size, d ?? size]} />
    </mesh>
  );
};

/* ---------- rain ---------- */
export const Rain: React.FC<{ t: number; center: [number, number, number]; spread?: number; height?: number; count?: number; amount?: number }> = ({
  t,
  center,
  spread = 160,
  height = 120,
  count = 1400,
  amount = 1,
}) => {
  const ref = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  useLayoutEffect(() => {
    const m = ref.current;
    if (!m) return;
    for (let i = 0; i < count; i++) {
      const x = center[0] + (rand(i) - 0.5) * spread;
      const z = center[2] + (rand(i + 77) - 0.5) * spread;
      const y = center[1] + height - (((t * 28 + rand(i + 5) * height) % height) + height) % height;
      tmp.position.set(x, y, z);
      tmp.rotation.set(0, 0, 0.08);
      tmp.scale.set(1, i / count < amount ? 1 : 0.0001, 1);
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
    }
    m.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]}>
      <boxGeometry args={[0.04, 1.8, 0.04]} />
      <meshBasicMaterial color="#d9e2ea" transparent opacity={0.45} depthWrite={false} />
    </instancedMesh>
  );
};

/** overcast cloud deck */
export const Clouds: React.FC<{ y?: number; opacity?: number; t?: number }> = ({ y = 520, opacity = 0.9, t = 0 }) => {
  const tex = useMemo(
    () =>
      once("clouds", () =>
        canvasTex(512, 512, (ctx) => {
          ctx.fillStyle = "rgba(0,0,0,0)";
          ctx.clearRect(0, 0, 512, 512);
          for (let i = 0; i < 260; i++) {
            const x = rand(i) * 512;
            const yy = rand(i + 9) * 512;
            const r = 30 + rand(i + 3) * 90;
            const g = ctx.createRadialGradient(x, yy, 0, x, yy, r);
            const s = 150 + rand(i + 5) * 60;
            g.addColorStop(0, `rgba(${s},${s + 5},${s + 10},0.55)`);
            g.addColorStop(1, `rgba(${s},${s},${s},0)`);
            ctx.fillStyle = g;
            ctx.fillRect(x - r, yy - r, r * 2, r * 2);
          }
        }),
      ),
    [],
  );
  const mat = useMemo(() => {
    const tx = tex.clone();
    tx.needsUpdate = true;
    tx.repeat.set(4, 4);
    return new THREE.MeshBasicMaterial({ map: tx, transparent: true, opacity, depthWrite: false, fog: false, side: THREE.DoubleSide });
  }, [tex, opacity]);
  (mat.map as THREE.Texture).offset.set(t * 0.003, 0);
  return (
    <mesh position={[0, y, 0]} rotation={[Math.PI / 2, 0, 0]} material={mat}>
      <planeGeometry args={[12000, 12000]} />
    </mesh>
  );
};

/* ---------- city ---------- */
type Tower = { x: number; z: number; w: number; d: number; h: number; v: number; round: boolean };
export const makeTowers = (cx: number, cz: number, wx: number, wz: number, n: number, seed = 1, maxH = 240): Tower[] => {
  const arr: Tower[] = [];
  for (let i = 0; i < n; i++) {
    const r = rand(i * 7 + seed);
    arr.push({
      x: cx + (rand(i * 13 + seed) - 0.5) * wx,
      z: cz + (rand(i * 17 + seed) - 0.5) * wz,
      w: 22 + rand(i * 19 + seed) * 26,
      d: 22 + rand(i * 23 + seed) * 26,
      h: 40 + Math.pow(r, 1.6) * maxH,
      v: Math.floor(rand(i * 29 + seed) * 4),
      round: rand(i * 31 + seed) > 0.85,
    });
  }
  return arr;
};

const glassMats: Record<number, THREE.MeshStandardMaterial> = {};
const glassMat = (v: number) =>
  (glassMats[v] ??= new THREE.MeshStandardMaterial({ map: facadeTex(v), metalness: 0.55, roughness: 0.18, envMapIntensity: 1.0 }));

export const City: React.FC<{ towers: Tower[] }> = ({ towers }) => (
  <group>
    {towers.map((b, i) => (
      <group key={i} position={[b.x, 0, b.z]}>
        {b.round ? (
          <mesh position={[0, b.h / 2, 0]} material={glassMat(b.v)} castShadow receiveShadow>
            <cylinderGeometry args={[b.w / 2, b.w / 2, b.h, 24]} />
          </mesh>
        ) : (
          <mesh position={[0, b.h / 2, 0]} material={glassMat(b.v)} castShadow receiveShadow>
            <boxGeometry args={[b.w, b.h, b.d]} />
          </mesh>
        )}
        {/* roof plant */}
        <mesh position={[0, b.h + 2, 0]} castShadow>
          <boxGeometry args={[b.w * 0.5, 4, b.d * 0.5]} />
          <meshStandardMaterial color="#8a9096" roughness={0.6} />
        </mesh>
        {/* podium */}
        <mesh position={[0, 6, 0]} castShadow receiveShadow>
          <boxGeometry args={[b.w * 1.35, 12, b.d * 1.35]} />
          <meshStandardMaterial color="#d8d4cc" roughness={0.7} />
        </mesh>
      </group>
    ))}
  </group>
);

export const Trees: React.FC<{ cx: number; cz: number; wx: number; wz: number; n?: number; seed?: number; scale?: number }> = ({ cx, cz, wx, wz, n = 120, seed = 4, scale = 1 }) => {
  const ref = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  useLayoutEffect(() => {
    const m = ref.current;
    if (!m) return;
    for (let i = 0; i < n; i++) {
      tmp.position.set(cx + (rand(i + seed) - 0.5) * wx, 5 * scale, cz + (rand(i * 3 + seed) - 0.5) * wz);
      const s = (0.7 + rand(i * 5 + seed) * 0.6) * scale;
      tmp.scale.set(s, s * 0.8, s);
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
    }
    m.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, n]} castShadow receiveShadow>
      <icosahedronGeometry args={[5, 1]} />
      <meshStandardMaterial color="#3f6b35" roughness={0.9} flatShading />
    </instancedMesh>
  );
};

export const Ground: React.FC<{ x: number; z: number; w: number; d: number; y?: number; kind?: "grass" | "paving" }> = ({ x, z, w, d, y = 0, kind = "paving" }) => {
  const mat = useMemo(() => {
    const t = (kind === "grass" ? grassTex() : concreteTex()).clone();
    t.needsUpdate = true;
    t.repeat.set(w / 20, d / 20);
    return new THREE.MeshStandardMaterial({ map: t, roughness: 0.85, color: kind === "grass" ? "#ffffff" : "#d4d0c8" });
  }, [kind, w, d]);
  return (
    <mesh position={[x, y, z]} rotation={[-Math.PI / 2, 0, 0]} material={mat} receiveShadow>
      <planeGeometry args={[w, d]} />
    </mesh>
  );
};

/* ---------- Marina Barrage (stylised) ---------- */
const concMat = () =>
  once("cm", () => {
    const t = concreteTex().clone();
    t.needsUpdate = true;
    t.repeat.set(2, 1);
    return t;
  });
const steelMat = new THREE.MeshStandardMaterial({ color: "#6f7a86", metalness: 0.85, roughness: 0.35 });

/** Barrage spans X from -175..175 at z=0. gate angle 0 = upright (closed), 1 = lowered (open). */
export const Barrage: React.FC<{ gate?: number; pumps?: number; t?: number }> = ({ gate = 0, pumps = 0, t = 0 }) => {
  const conc = useMemo(() => new THREE.MeshStandardMaterial({ map: concMat(), roughness: 0.8, color: "#e2ddd3" }), []);
  const bays = 9;
  const bayW = 30;
  const pierW = 6;
  const total = bays * bayW + (bays + 1) * pierW; // ~330
  const x0 = -total / 2;
  const roofGeo = useMemo(() => new RoundedBoxGeometry(70, 6, 46, 4, 2), []);
  return (
    <group>
      {/* piers */}
      {new Array(bays + 1).fill(0).map((_, i) => {
        const x = x0 + i * (bayW + pierW) + pierW / 2;
        return (
          <mesh key={`p${i}`} position={[x, 2, 0]} material={conc} castShadow receiveShadow>
            <boxGeometry args={[pierW, 16, 26]} />
          </mesh>
        );
      })}
      {/* sill */}
      <mesh position={[0, -5, 0]} material={conc} receiveShadow>
        <boxGeometry args={[total, 4, 26]} />
      </mesh>
      {/* crest gates (hinged at sill, facing sea side +z) */}
      {new Array(bays).fill(0).map((_, i) => {
        const x = x0 + pierW + i * (bayW + pierW) + bayW / 2;
        const ang = -gate * 1.35;
        return (
          <group key={`g${i}`} position={[x, -3, 2]} rotation={[ang, 0, 0]}>
            <mesh position={[0, 4.5, 0]} material={steelMat} castShadow>
              <boxGeometry args={[bayW - 0.6, 9, 1.2]} />
            </mesh>
            <mesh position={[0, 9.1, 0]}>
              <boxGeometry args={[bayW - 0.6, 0.3, 1.3]} />
              <meshStandardMaterial color="#ffc21a" />
            </mesh>
          </group>
        );
      })}
      {/* bridge deck */}
      <mesh position={[0, 10.6, -6]} material={conc} castShadow receiveShadow>
        <boxGeometry args={[total, 1.4, 10]} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[0, 11.9, -6 + s * 4.8]}>
          <boxGeometry args={[total, 1.2, 0.15]} />
          <meshStandardMaterial color="#c9ced6" metalness={0.8} roughness={0.3} />
        </mesh>
      ))}
      {/* pump house with green roof at the east end */}
      <group position={[total / 2 + 40, 0, -6]}>
        <mesh position={[0, 6, 0]} castShadow receiveShadow>
          <boxGeometry args={[66, 16, 42]} />
          <meshStandardMaterial color="#d9dee3" metalness={0.3} roughness={0.35} />
        </mesh>
        <mesh position={[0, 7, 21.05]}>
          <planeGeometry args={[60, 8]} />
          <meshStandardMaterial color="#29404f" metalness={0.6} roughness={0.15} />
        </mesh>
        <mesh geometry={roofGeo} position={[0, 16, 0]} rotation={[0, 0, -0.08]} castShadow receiveShadow>
          <meshStandardMaterial color="#5a8f45" roughness={0.9} />
        </mesh>
        {/* 7 pump outlets to the sea side */}
        {new Array(7).fill(0).map((_, i) => (
          <group key={i} position={[-27 + i * 9, 3.5, 23]}>
            <mesh rotation={[Math.PI / 2, 0, 0]} material={steelMat}>
              <cylinderGeometry args={[2.2, 2.2, 6, 24]} />
            </mesh>
            {pumps > 0.01 &&
              new Array(10).fill(0).map((__, k) => {
                const u = ((t * 1.6 + k / 10 + i * 0.13) % 1 + 1) % 1;
                return (
                  <mesh key={k} position={[(rand(k + i) - 0.5) * 2, 0.5 - u * 4 + Math.sin(u * 3) * 1.5, 3 + u * 16]} scale={pumps}>
                    <sphereGeometry args={[1.4 + u * 1.6, 10, 8]} />
                    <meshStandardMaterial color="#eaf6fb" transparent opacity={0.55 * (1 - u)} roughness={0.2} depthWrite={false} />
                  </mesh>
                );
              })}
          </group>
        ))}
      </group>
    </group>
  );
};

/** foam / overflow over lowered gates */
export const Overflow: React.FC<{ t: number; amount: number; x0?: number; x1?: number }> = ({ t, amount, x0 = -160, x1 = 160 }) => {
  if (amount <= 0.01) return null;
  return (
    <group>
      {new Array(140).fill(0).map((_, i) => {
        const u = ((t * 0.9 + rand(i)) % 1 + 1) % 1;
        const x = x0 + rand(i + 3) * (x1 - x0);
        return (
          <mesh key={i} position={[x, -0.2 - u * 1.6, 6 + u * 22]}>
            <sphereGeometry args={[1.0 + u * 1.5, 8, 6]} />
            <meshStandardMaterial color="#f2f8fb" transparent opacity={0.5 * (1 - u) * amount} roughness={0.25} depthWrite={false} />
          </mesh>
        );
      })}
    </group>
  );
};

/* ---------- underground detention tank (cutaway) ---------- */
export const TankCutaway: React.FC<{ fill: number; t: number }> = ({ fill, t }) => {
  const W = 70;
  const D = 50;
  const H = 16;
  const top = 0;
  const soil = useMemo(
    () =>
      canvasTex(256, 256, (ctx) => {
        const g = ctx.createLinearGradient(0, 0, 0, 256);
        g.addColorStop(0, "#6b4f35");
        g.addColorStop(0.15, "#8a6a48");
        g.addColorStop(1, "#5a4330");
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, 256, 256);
        for (let i = 0; i < 6000; i++) {
          const v = rand(i) * 40 - 20;
          ctx.fillStyle = `rgba(${120 + v},${90 + v},${60 + v},0.6)`;
          ctx.fillRect(rand(i * 3) * 256, rand(i * 7) * 256, 3, 3);
        }
      }),
    [],
  );
  const conc = useMemo(() => new THREE.MeshStandardMaterial({ map: concMat(), roughness: 0.85, color: "#cfcac0" }), []);
  const lvl = -H - 4 + 2 + fill * (H - 1);
  return (
    <group>
      {/* soil block behind and below (front face open as a cutaway) */}
      <mesh position={[0, -16, -D / 2 - 8]} receiveShadow>
        <boxGeometry args={[W + 60, 32, 16]} />
        <meshStandardMaterial map={soil} roughness={1} />
      </mesh>
      <mesh position={[0, -H - 10, 0]} receiveShadow>
        <boxGeometry args={[W + 60, 12, D + 16]} />
        <meshStandardMaterial map={soil} roughness={1} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[s * (W / 2 + 18), -16, 0]} receiveShadow>
          <boxGeometry args={[36, 32, D + 16]} />
          <meshStandardMaterial map={soil} roughness={1} />
        </mesh>
      ))}
      {/* park on top (back half only so the tank stays visible) */}
      <Ground x={0} z={-D / 2 - 4} w={W + 60} d={26} y={top + 0.05} kind="grass" />
      <Trees cx={0} cz={-D / 2 - 4} wx={W + 40} wz={18} n={26} seed={12} scale={0.9} />
      {/* tank shell: floor, back wall, side walls, roof slab (front open) */}
      <mesh position={[0, -H - 4, 0]} material={conc} receiveShadow>
        <boxGeometry args={[W, 2, D]} />
      </mesh>
      <mesh position={[0, -H / 2 - 3, -D / 2]} material={conc} receiveShadow>
        <boxGeometry args={[W, H + 2, 2]} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={`w${s}`} position={[s * (W / 2), -H / 2 - 3, 0]} material={conc} receiveShadow>
          <boxGeometry args={[2, H + 2, D]} />
        </mesh>
      ))}
      <mesh position={[0, -2, -D / 4]} material={conc} castShadow receiveShadow>
        <boxGeometry args={[W, 2, D / 2]} />
      </mesh>
      {/* columns */}
      {new Array(5).fill(0).map((_, i) =>
        [-1, 0, 1].map((r) => (
          <mesh key={`c${i}${r}`} position={[-W / 2 + 11 + i * 12, -H / 2 - 3, r * 14]} material={conc} castShadow receiveShadow>
            <boxGeometry args={[1.6, H, 1.6]} />
          </mesh>
        )),
      )}
      {/* water inside */}
      {fill > 0.01 && (
        <mesh position={[0, (lvl + (-H - 3)) / 2, 0]}>
          <boxGeometry args={[W - 2.2, Math.max(0.1, lvl + H + 3), D - 2.2]} />
          <meshPhysicalMaterial color="#1f5f73" transparent opacity={0.86} roughness={0.1} metalness={0} depthWrite={false} />
        </mesh>
      )}
      {/* inflow pipe */}
      <mesh position={[-W / 2 - 10, -5, -10]} rotation={[0, 0, Math.PI / 2]} material={conc}>
        <cylinderGeometry args={[3, 3, 22, 24]} />
      </mesh>
      {fill < 0.98 &&
        new Array(16).fill(0).map((_, k) => {
          const u = ((t * 1.2 + k / 16) % 1 + 1) % 1;
          return (
            <mesh key={k} position={[-W / 2 + 2 + u * 10, -5 - u * u * 10, -10 + (rand(k) - 0.5) * 3]}>
              <sphereGeometry args={[1.2, 8, 6]} />
              <meshStandardMaterial color="#9ed3e3" transparent opacity={0.6 * (1 - u)} depthWrite={false} />
            </mesh>
          );
        })}
    </group>
  );
};

/* ---------- canal with sensor ---------- */
export const Canal: React.FC<{ t: number; level: number; length?: number }> = ({ t, level, length = 300 }) => {
  const conc = useMemo(() => {
    const tex = concreteTex().clone();
    tex.needsUpdate = true;
    tex.repeat.set(length / 10, 1);
    return new THREE.MeshStandardMaterial({ map: tex, roughness: 0.85, color: "#d6d1c8" });
  }, [length]);
  return (
    <group>
      {/* floor + sloped walls */}
      <mesh position={[0, -6, 0]} material={conc} receiveShadow>
        <boxGeometry args={[length, 1, 14]} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[0, -3, s * 10]} rotation={[s * 0.55, 0, 0]} material={conc} receiveShadow>
          <boxGeometry args={[length, 1, 9]} />
        </mesh>
      ))}
      <Water t={t * 6} y={-5.5 + level * 4.5} w={length} d={13 + level * 6} color="#4b6b63" rough={0.12} />
      {/* banks */}
      {[-1, 1].map((s) => (
        <group key={`b${s}`}>
          <Ground x={0} z={s * 30} w={length} d={32} y={0.02} kind="grass" />
          <mesh position={[0, 0.6, s * 14.2]}>
            <boxGeometry args={[length, 1.2, 0.2]} />
            <meshStandardMaterial color="#5b6470" metalness={0.6} roughness={0.4} />
          </mesh>
        </group>
      ))}
    </group>
  );
};

export const SensorPole: React.FC<{ position: [number, number, number]; blink: boolean }> = ({ position, blink }) => (
  <group position={position}>
    <mesh position={[0, 3, 0]} castShadow>
      <cylinderGeometry args={[0.12, 0.15, 6, 12]} />
      <meshStandardMaterial color="#9aa3ad" metalness={0.8} roughness={0.3} />
    </mesh>
    <mesh position={[0.4, 6.1, 0]} castShadow>
      <boxGeometry args={[1.1, 0.8, 0.7]} />
      <meshStandardMaterial color="#eef1f4" roughness={0.4} />
    </mesh>
    <mesh position={[0.4, 6.7, 0]}>
      <cylinderGeometry args={[0.6, 0.6, 0.05, 20]} />
      <meshStandardMaterial color="#1e3a5f" metalness={0.5} roughness={0.2} />
    </mesh>
    <mesh position={[0.97, 6.1, 0]}>
      <sphereGeometry args={[0.12, 12, 12]} />
      <meshBasicMaterial color={blink ? "#ff3b3b" : "#3b0b0b"} toneMapped={false} />
    </mesh>
    {/* level gauge board */}
    <mesh position={[0, -1.6, 0.35]}>
      <boxGeometry args={[0.6, 7, 0.08]} />
      <meshStandardMaterial color="#f8fafc" />
    </mesh>
    {new Array(14).fill(0).map((_, i) => (
      <mesh key={i} position={[0.1, -4.9 + i * 0.5, 0.4]}>
        <boxGeometry args={[i % 2 ? 0.2 : 0.4, 0.06, 0.02]} />
        <meshBasicMaterial color={i > 9 ? "#ef4444" : "#111827"} />
      </mesh>
    ))}
  </group>
);

/* ---------- building cross-section (platform level + basement barrier) ---------- */
export const BuildingSection: React.FC<{ flood: number; barrier: number }> = ({ flood, barrier }) => (
  <group>
    {/* street */}
    <mesh position={[-30, -0.25, 0]} receiveShadow>
      <boxGeometry args={[60, 0.5, 30]} />
      <meshStandardMaterial color="#3d4148" roughness={0.9} />
    </mesh>
    {/* raised platform */}
    <mesh position={[22, 0.9, 0]} receiveShadow castShadow>
      <boxGeometry args={[44, 1.8, 30]} />
      <meshStandardMaterial color="#d8d4cc" roughness={0.7} />
    </mesh>
    {/* building */}
    <mesh position={[26, 16, -2]} castShadow receiveShadow>
      <boxGeometry args={[30, 28, 22]} />
      <meshStandardMaterial map={facadeTex(1)} metalness={0.5} roughness={0.2} />
    </mesh>
    {/* basement ramp entrance */}
    <mesh position={[4, 0.4, 10]} rotation={[0, 0, -0.18]} receiveShadow>
      <boxGeometry args={[14, 0.6, 6]} />
      <meshStandardMaterial color="#6b7280" roughness={0.8} />
    </mesh>
    {/* flood barrier plate */}
    <mesh position={[-3, -0.5 + barrier * 1.6, 10]} castShadow>
      <boxGeometry args={[0.4, 2.2, 6.2]} />
      <meshStandardMaterial color="#ffc21a" metalness={0.6} roughness={0.35} />
    </mesh>
    {/* flood water on street */}
    {flood > 0.01 && (
      <mesh position={[-28, -0.4 + flood * 1.0, 0]}>
        <boxGeometry args={[56, 0.2 + flood * 0.2, 30]} />
        <meshPhysicalMaterial color="#6d8c86" transparent opacity={0.75} roughness={0.1} />
      </mesh>
    )}
  </group>
);

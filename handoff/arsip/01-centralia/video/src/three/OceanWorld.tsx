import React, { useMemo } from "react";
import * as THREE from "three";
import { canvasTex, fbm, useImgTex } from "./DamWorld";
import { rand } from "../theme";

/* =========================================================
   1 unit = 1 m. Fleet heads toward +x. Sea level y = 0.
   ========================================================= */

/* ---------------- gerstner waves (shared by GPU + CPU) ---------------- */
type Wave = [number, number, number, number]; // wavelength, amplitude, dirX, dirZ
const WAVES: Wave[] = [
  [140, 0.65, 1, 0.35],
  [92, 0.45, 0.8, -0.6],
  [61, 0.3, 0.3, 1],
  [48, 0.18, -0.7, 0.7],
];
const norm = (w: Wave): Wave => {
  const l = Math.hypot(w[2], w[3]);
  return [w[0], w[1], w[2] / l, w[3] / l];
};
const WN = WAVES.map(norm);
const Q = 0.35;

/** sea surface height at (x,z) — CPU twin of the shader */
export const seaY = (x: number, z: number, t: number, amp = 1) => {
  let y = 0;
  for (const [wl, a, dx, dz] of WN) {
    const k = (2 * Math.PI) / wl;
    const c = Math.sqrt(9.8 / k);
    y += a * amp * Math.sin(k * (dx * x + dz * z - c * t));
  }
  return y;
};
/** surface slope for pitching boats/debris */
export const seaTilt = (x: number, z: number, t: number, amp = 1, e = 4) => ({
  rx: Math.atan2(seaY(x, z + e, t, amp) - seaY(x, z - e, t, amp), 2 * e),
  rz: -Math.atan2(seaY(x + e, z, t, amp) - seaY(x - e, z, t, amp), 2 * e),
});

const waveGLSL = (amp: number) => `
uniform float uTime;
vec3 gerstnerPos(vec3 p, out vec3 nrm){
  vec3 o = p; vec3 n = vec3(0.0, 1.0, 0.0);
  float fade = 1.0 - smoothstep(700.0, 3000.0, distance(p.xz, cameraPosition.xz));
  ${WN.map(
    ([wl, a, dx, dz]) => `{
    float k = ${((2 * Math.PI) / wl).toFixed(6)}; float c = ${Math.sqrt(9.8 / ((2 * Math.PI) / wl)).toFixed(6)};
    vec2 d = vec2(${dx.toFixed(5)}, ${dz.toFixed(5)}); float A = ${(a * amp).toFixed(4)} * fade;
    float f = k * (dot(d, p.xz) - c * uTime);
    o.x += ${Q.toFixed(3)} * A * d.x * cos(f); o.z += ${Q.toFixed(3)} * A * d.y * cos(f); o.y += A * sin(f);
    n.x -= d.x * k * A * cos(f); n.z -= d.y * k * A * cos(f); n.y -= ${Q.toFixed(3)} * k * A * sin(f);
  }`,
  ).join("\n")}
  nrm = normalize(n);
  return o;
}
`;

/** patch any standard material so its (xz-plane) geometry rides the waves */
const waveMaterial = (mat: THREE.MeshStandardMaterial, amp: number, lift = 0) => {
  const u = { value: 0 };
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = u;
    sh.vertexShader = waveGLSL(amp) + sh.vertexShader;
    sh.vertexShader = sh.vertexShader
      .replace("#include <beginnormal_vertex>", "vec3 gN; vec3 gP = gerstnerPos(position, gN); vec3 objectNormal = gN;\n#ifdef USE_TANGENT\nvec3 objectTangent = vec3(1.0,0.0,0.0);\n#endif")
      .replace("#include <begin_vertex>", `vec3 transformed = gP + vec3(0.0, ${lift.toFixed(3)}, 0.0);`);
  };
  mat.customProgramCacheKey = () => `wave${amp}_${lift}`;
  return { mat, u };
};

const oceanGeo = (() => {
  const cache: Record<string, THREE.BufferGeometry> = {};
  return (cx: number, cz: number, ext: number, seg: number, power: number) => {
    const key = [cx, cz, ext, seg, power].join("|");
    if (cache[key]) return cache[key];
    const map = (u: number) => Math.sign(u) * Math.pow(Math.abs(u), power) * ext;
    const pos: number[] = [];
    const uv: number[] = [];
    for (let j = 0; j <= seg; j++)
      for (let i = 0; i <= seg; i++) {
        const x = cx + map((i / seg) * 2 - 1);
        const z = cz + map((j / seg) * 2 - 1);
        pos.push(x, 0, z);
        uv.push(x / 60, z / 60);
      }
    const idx: number[] = [];
    for (let j = 0; j < seg; j++)
      for (let i = 0; i < seg; i++) {
        const a = j * (seg + 1) + i;
        idx.push(a, a + seg + 1, a + 1, a + 1, a + seg + 1, a + seg + 2);
      }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(idx);
    g.computeVertexNormals();
    cache[key] = g;
    return g;
  };
})();

/** open ocean: gerstner swell + scrolling normal detail */
export const Ocean: React.FC<{ t: number; center?: [number, number]; ext?: number; color?: string; amp?: number; below?: boolean }> = ({
  t,
  center = [0, 0],
  ext = 14000,
  color = "#0e3a4f",
  amp = 1,
  below = false,
}) => {
  const geo = useMemo(() => oceanGeo(center[0], center[1], ext, 460, 2.2), [center, ext]);
  const nm = useImgTex("tex/waternormals.jpg", (x) => {
    x.wrapS = x.wrapT = THREE.RepeatWrapping;
    x.anisotropy = 16;
  });
  const { mat, u } = useMemo(() => {
    const m = new THREE.MeshStandardMaterial({ color, roughness: 0.22, metalness: 0.0, envMapIntensity: 0.6, side: below ? THREE.DoubleSide : THREE.FrontSide });
    return waveMaterial(m, amp);
  }, [color, amp, below]);
  if (nm && mat.normalMap !== nm) {
    mat.normalMap = nm;
    mat.normalScale = new THREE.Vector2(0.45, 0.45);
    mat.needsUpdate = true;
  }
  if (nm) nm.offset.set(t * 0.006, t * 0.011);
  u.value = t;
  return <mesh geometry={geo} material={mat} receiveShadow />;
};

/* ---------------- floating debris as a wave-following decal (stable at distance) ---------------- */
const debrisTex = () =>
  canvasTex("debris", 1024, (ctx, n) => {
    ctx.clearRect(0, 0, n, n);
    const cols = ["#e8e2d2", "#d9cdb0", "#3f7fbf", "#c94b3b", "#e3b23c", "#5f8f5a", "#f2f2ee", "#2d6a6a", "#9a8f7a"];
    for (let i = 0; i < 2600; i++) {
      const x = rand(i * 3) * n;
      const y = rand(i * 3 + 1) * n;
      const big = rand(i * 7) > 0.93;
      const w = big ? 6 + rand(i) * 10 : 1.5 + rand(i + 5) * 3.5;
      const h = w * (0.4 + rand(i + 9) * 0.6);
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(rand(i + 11) * 6.28);
      ctx.fillStyle = cols[Math.floor(rand(i + 13) * cols.length)];
      ctx.globalAlpha = 0.75 + rand(i + 17) * 0.25;
      ctx.fillRect(-w / 2, -h / 2, w, h);
      ctx.restore();
    }
    // tangled net clumps
    ctx.globalAlpha = 0.7;
    for (let i = 0; i < 30; i++) {
      const x = rand(i * 19 + 3) * n;
      const y = rand(i * 19 + 4) * n;
      ctx.strokeStyle = i % 2 ? "#3d7a5a" : "#6b6150";
      ctx.lineWidth = 2;
      for (let k = 0; k < 14; k++) {
        ctx.beginPath();
        ctx.arc(x + (rand(i * 50 + k) - 0.5) * 30, y + (rand(i * 50 + k + 1) - 0.5) * 30, 4 + rand(k + i) * 10, 0, 6.28);
        ctx.stroke();
      }
    }
  });

export const DebrisField: React.FC<{ t: number; center: [number, number]; size: number; tile?: number; opacity?: number }> = ({ t, center, size, tile = 70, opacity = 1 }) => {
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(size, size, 160, 160);
    g.rotateX(-Math.PI / 2);
    g.translate(center[0], 0, center[1]);
    // uv in metres
    const p = g.attributes.position;
    const uv = g.attributes.uv;
    for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / tile, p.getZ(i) / tile);
    return g;
  }, [center, size, tile]);
  const mask = useMemo(
    () =>
      canvasTex("debrisMask", 256, (ctx, n) => {
        const img = ctx.createImageData(n, n);
        for (let y = 0; y < n; y++)
          for (let x = 0; x < n; x++) {
            const r = Math.hypot(x - n / 2, y - n / 2) / (n / 2);
            const v = fbm(x / 40, y / 40, 4);
            const a = Math.max(0, Math.min(1, (v - 0.38) * 3)) * Math.max(0, 1 - r * r);
            const i = (y * n + x) * 4;
            img.data[i] = img.data[i + 1] = img.data[i + 2] = a * 255;
            img.data[i + 3] = 255;
          }
        ctx.putImageData(img, 0, 0);
      }, false),
    [],
  );
  const { mat, u } = useMemo(() => {
    const m = new THREE.MeshStandardMaterial({ map: debrisTex(), transparent: true, roughness: 0.7, depthWrite: false, opacity });
    // second uv-less mask: modulate alpha by large-scale mask via onBeforeCompile on top of wave patch
    const w = waveMaterial(m, 1, 0.08);
    const prev = m.onBeforeCompile;
    m.onBeforeCompile = (sh, r) => {
      prev(sh, r);
      sh.uniforms.uMask = { value: mask };
      sh.uniforms.uMaskBox = { value: new THREE.Vector4(center[0] - size / 2, center[1] - size / 2, size, size) };
      sh.vertexShader = sh.vertexShader.replace("void main() {", "varying vec2 vMaskUv; uniform vec4 uMaskBox;\nvoid main() {").replace(
        "#include <fog_vertex>",
        "#include <fog_vertex>\n vMaskUv = (position.xz - uMaskBox.xy) / uMaskBox.zw;",
      );
      sh.fragmentShader = sh.fragmentShader
        .replace("void main() {", "varying vec2 vMaskUv; uniform sampler2D uMask;\nvoid main() {")
        .replace("#include <alphamap_fragment>", "#include <alphamap_fragment>\n diffuseColor.a *= texture2D(uMask, vMaskUv).r;");
    };
    m.customProgramCacheKey = () => "debrisfield";
    return w;
  }, [mask, center, size, opacity]);
  u.value = t;
  return <mesh geometry={geo} material={mat} renderOrder={2} />;
};

/* ---------------- close-up debris pieces (instanced, bobbing) ---------------- */
const PIECES = [
  { geo: () => new THREE.CapsuleGeometry(0.09, 0.22, 4, 10), cols: ["#cfe3ee", "#9fd0e8", "#e8e8e2"], rough: 0.25 }, // bottle
  { geo: () => new THREE.BoxGeometry(0.55, 0.3, 0.4), cols: ["#c94b3b", "#2f6fb0", "#e3b23c"], rough: 0.6 }, // crate
  { geo: () => new THREE.BoxGeometry(0.6, 0.04, 0.45), cols: ["#f2f2ee", "#d9cdb0", "#6aa1c9"], rough: 0.8 }, // bag/sheet
  { geo: () => new THREE.TorusKnotGeometry(0.35, 0.06, 48, 6, 2, 5), cols: ["#3d7a5a", "#7a6a4a", "#2d5f6f"], rough: 0.9 }, // net
  { geo: () => new THREE.CylinderGeometry(0.22, 0.22, 0.35, 14), cols: ["#e07a2f", "#e8e2d2"], rough: 0.5 }, // buoy / bucket
];

export const DebrisPieces: React.FC<{ t: number; cx: number; cz: number; r: number; n?: number; seed?: number; scale?: number; drift?: [number, number]; calm?: boolean; rz?: number }> = ({
  t,
  cx,
  cz,
  r,
  n = 160,
  seed = 1,
  scale = 1,
  drift = [0, 0],
  calm = false,
  rz,
}) => {
  const items = useMemo(
    () =>
      Array.from({ length: n }, (_, i) => {
        const a = rand(seed + i * 3) * Math.PI * 2;
        const d = Math.sqrt(rand(seed + i * 5)) * r;
        const zs = rz !== undefined ? rz / r : 1;
        const kind = Math.floor(rand(seed + i * 7) * PIECES.length);
        const pc = PIECES[kind];
        return { x: cx + Math.cos(a) * d, z: cz + Math.sin(a) * d * zs, kind, col: pc.cols[Math.floor(rand(seed + i * 11) * pc.cols.length)], yaw: rand(i + seed) * 6.28, s: (0.8 + rand(i * 13 + seed) * 1.4) * scale };
      }),
    [cx, cz, r, n, seed, scale, rz],
  );
  const geos = useMemo(() => PIECES.map((p) => p.geo()), []);
  return (
    <group>
      {items.map((it, i) => {
        const x = it.x + drift[0] * t;
        const z = it.z + drift[1] * t;
        const y = calm ? 0.06 + Math.sin(t * 1.7 + i) * 0.04 : seaY(x, z, t) + 0.02;
        const tl = calm ? { rx: Math.sin(t + i) * 0.08, rz: Math.cos(t * 1.3 + i) * 0.08 } : seaTilt(x, z, t, 1, 2);
        return (
          <mesh key={i} geometry={geos[it.kind]} position={[x, y, z]} rotation={[tl.rx + (it.kind === 0 ? Math.PI / 2 : 0), it.yaw, tl.rz]} scale={it.s} castShadow>
            <meshStandardMaterial color={it.col} roughness={PIECES[it.kind].rough} transparent={it.kind === 0} opacity={it.kind === 0 ? 0.85 : 1} />
          </mesh>
        );
      })}
    </group>
  );
};

/* ---------------- support vessel (tow ship) ---------------- */
const windowsTex = () =>
  canvasTex("shipWin", 256, (ctx, n) => {
    ctx.fillStyle = "#f1f1ec";
    ctx.fillRect(0, 0, n, n);
    ctx.fillStyle = "#1d2a33";
    for (let x = 8; x < n; x += 32) ctx.fillRect(x, 70, 22, 60);
    ctx.fillStyle = "#d9d9d2";
    ctx.fillRect(0, 200, n, 8);
  });
const hullTex = () =>
  canvasTex("hullTex", 512, (ctx, n) => {
    ctx.fillStyle = "#1e3a5c";
    ctx.fillRect(0, 0, n, n);
    ctx.fillStyle = "#a83a2c";
    ctx.fillRect(0, n * 0.72, n, n * 0.28);
    ctx.fillStyle = "#f0f0ea";
    ctx.fillRect(0, n * 0.69, n, n * 0.03);
    const img = ctx.getImageData(0, 0, n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const k = (fbm(x / 30, y / 80, 3) - 0.5) * 26 - (fbm(x / 6, y / 120, 2) > 0.66 ? 12 : 0);
        img.data[i] += k;
        img.data[i + 1] += k;
        img.data[i + 2] += k;
      }
    ctx.putImageData(img, 0, 0);
  });

const shipHull = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => {
    if (g) return g;
    const L = 72;
    const B = 16;
    const s = new THREE.Shape();
    s.moveTo(-L / 2, -B / 2);
    s.lineTo(L / 2 - 16, -B / 2);
    s.bezierCurveTo(L / 2 - 4, -B / 2, L / 2, -B * 0.2, L / 2 + 1, 0);
    s.bezierCurveTo(L / 2, B * 0.2, L / 2 - 4, B / 2, L / 2 - 16, B / 2);
    s.lineTo(-L / 2, B / 2);
    s.closePath();
    const geo = new THREE.ExtrudeGeometry(s, { depth: 10, bevelEnabled: true, bevelSize: 0.8, bevelThickness: 0.8, bevelSegments: 3, curveSegments: 18 });
    geo.rotateX(-Math.PI / 2);
    geo.translate(0, -5.5, 0);
    // uv: (x, y) so the hull texture shows the waterline bands
    const p = geo.attributes.position;
    const uv = geo.attributes.uv;
    for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / 24, (p.getY(i) + 5.5) / 11.5);
    g = geo;
    return g;
  };
})();

export const SHIP_L = 72;
/** offshore support vessel; bow toward +x. pass world position; it bobs on the waves */
export const Vessel: React.FC<{ x: number; z: number; t: number; yaw?: number; crane?: number; bag?: number; bagFill?: number }> = ({ x, z, t, yaw = 0, crane = 0, bag = -1, bagFill = 1 }) => {
  const y = seaY(x, z, t) * 0.55;
  const tl = seaTilt(x, z, t, 0.5, 18);
  const wt = useMemo(() => {
    const w = windowsTex().clone();
    w.needsUpdate = true;
    w.wrapS = THREE.RepeatWrapping;
    w.repeat.set(2, 1);
    return w;
  }, []);
  const ht = useMemo(() => hullTex(), []);
  return (
    <group position={[x, y, z]} rotation={[tl.rx, yaw, tl.rz]}>
      <mesh geometry={shipHull()} castShadow receiveShadow>
        <meshStandardMaterial map={ht} roughness={0.55} metalness={0.2} />
      </mesh>
      {/* deck */}
      <mesh position={[-6, 5.2, 0]} receiveShadow>
        <boxGeometry args={[58, 0.5, 15]} />
        <meshStandardMaterial color="#6d7378" roughness={0.85} />
      </mesh>
      {/* bulwark */}
      {[-1, 1].map((s) => (
        <mesh key={s} position={[-8, 6.3, s * 7.6]} castShadow>
          <boxGeometry args={[52, 1.8, 0.4]} />
          <meshStandardMaterial color="#1e3a5c" roughness={0.6} />
        </mesh>
      ))}
      {/* superstructure forward: 3 decks */}
      {[0, 1, 2].map((k) => (
        <mesh key={k} position={[22 - k * 0.6, 8.2 + k * 3.2, 0]} castShadow receiveShadow>
          <boxGeometry args={[16 - k * 3, 3.2, 14 - k * 1.5]} />
          <meshStandardMaterial map={wt} roughness={0.5} />
        </mesh>
      ))}
      {/* bridge wings + roof */}
      <mesh position={[21, 16.6, 0]} castShadow>
        <boxGeometry args={[9, 0.6, 16]} />
        <meshStandardMaterial color="#e9e9e3" roughness={0.5} />
      </mesh>
      {/* mast */}
      <mesh position={[20, 21, 0]} castShadow>
        <cylinderGeometry args={[0.35, 0.45, 8, 10]} />
        <meshStandardMaterial color="#e9e9e3" roughness={0.5} />
      </mesh>
      <mesh position={[20, 23.5, 0]}>
        <boxGeometry args={[0.5, 0.5, 5]} />
        <meshStandardMaterial color="#e9e9e3" roughness={0.5} />
      </mesh>
      {/* funnel */}
      <mesh position={[12, 10, 4.5]} castShadow>
        <boxGeometry args={[3.5, 7, 2.6]} />
        <meshStandardMaterial color="#1e3a5c" roughness={0.6} />
      </mesh>
      {/* stern A-frame crane */}
      <group position={[-33, 5.4, 0]} rotation={[0, 0, -0.35 + crane * 0.75]}>
        {[-5.5, 5.5].map((s) => (
          <mesh key={s} position={[0, 7, s]} castShadow>
            <boxGeometry args={[1.1, 14, 1.1]} />
            <meshStandardMaterial color="#e0a21f" roughness={0.5} metalness={0.3} />
          </mesh>
        ))}
        <mesh position={[0, 14, 0]} castShadow>
          <boxGeometry args={[1.3, 1.3, 12.2]} />
          <meshStandardMaterial color="#e0a21f" roughness={0.5} metalness={0.3} />
        </mesh>
        {bag >= 0 && (
          <group position={[0, 14 - 6 - (1 - bag) * 6, 0]}>
            <mesh position={[0, 3, 0]}>
              <cylinderGeometry args={[0.12, 0.12, 6, 6]} />
              <meshStandardMaterial color="#333" />
            </mesh>
            <TrashBag fill={bagFill} />
          </group>
        )}
      </group>
      {/* containers / sorting bins on deck */}
      {[-18, -10].map((dx, i) => (
        <mesh key={dx} position={[dx, 7.0, -3.5]} castShadow receiveShadow>
          <boxGeometry args={[6, 3, 5]} />
          <meshStandardMaterial color={i ? "#2f6f9f" : "#3f7f4f"} roughness={0.6} metalness={0.3} />
        </mesh>
      ))}
      <BowWake />
    </group>
  );
};

/** soft foam around the bow and along the hull */
const foamTex = () =>
  canvasTex("seaFoam", 256, (ctx, n) => {
    const img = ctx.createImageData(n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const v = fbm(x / 14, y / 14, 5);
        const edge = Math.min(1, Math.min(x, n - x, y, n - y) / 40);
        img.data[i] = img.data[i + 1] = img.data[i + 2] = 245;
        img.data[i + 3] = Math.max(0, (v - 0.42) * 2.6) * 255 * edge;
      }
    ctx.putImageData(img, 0, 0);
  });
const BowWake: React.FC = () => {
  const ft = useMemo(() => foamTex(), []);
  return (
    <>
      <mesh position={[30, -0.3, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[22, 26]} />
        <meshStandardMaterial map={ft} transparent depthWrite={false} roughness={0.9} />
      </mesh>
      <mesh position={[-4, -0.3, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[70, 24]} />
        <meshStandardMaterial map={ft} transparent opacity={0.55} depthWrite={false} roughness={0.9} />
      </mesh>
    </>
  );
};

/** bulging net bag full of plastic */
const bagTex = () =>
  canvasTex("bagTex", 512, (ctx, n) => {
    ctx.fillStyle = "#3b3f3a";
    ctx.fillRect(0, 0, n, n);
    const cols = ["#e8e2d2", "#3f7fbf", "#c94b3b", "#e3b23c", "#5f8f5a", "#f2f2ee", "#9a8f7a", "#2d6a6a"];
    for (let i = 0; i < 1600; i++) {
      ctx.fillStyle = cols[Math.floor(rand(i * 5) * cols.length)];
      const w = 6 + rand(i) * 16;
      ctx.save();
      ctx.translate(rand(i * 3) * n, rand(i * 3 + 1) * n);
      ctx.rotate(rand(i + 7) * 6.28);
      ctx.fillRect(-w / 2, -w / 4, w, w / 2);
      ctx.restore();
    }
    ctx.strokeStyle = "rgba(20,24,22,0.8)";
    ctx.lineWidth = 3;
    for (let k = 0; k < n; k += 24) {
      ctx.beginPath();
      ctx.moveTo(k, 0);
      ctx.lineTo(k + 120, n);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(k, 0);
      ctx.lineTo(k - 120, n);
      ctx.stroke();
    }
  });
export const TrashBag: React.FC<{ fill?: number }> = ({ fill = 1 }) => {
  const tx = useMemo(() => bagTex(), []);
  return (
    <mesh position={[0, -1.5, 0]} scale={[3.4 * fill + 1, 3.2 * fill + 0.8, 3.4 * fill + 1]} castShadow>
      <sphereGeometry args={[1, 32, 20]} />
      <meshStandardMaterial map={tx} roughness={0.85} />
    </mesh>
  );
};

/* ---------------- U-shaped barrier ---------------- */
export type Fleet = { x: number; zL: number; zR: number; depth: number };
export const FLEET: Fleet = { x: 0, zL: -480, zR: 480, depth: 700 };
/** U path from left tow point -> apex -> right tow point (world xz), apex trails behind (−x) */
export const uPath = (f: Fleet, n = 120) => {
  const pts: THREE.Vector3[] = [];
  const tow = 70; // tow line length
  for (let i = 0; i <= n; i++) {
    const s = i / n; // 0..1
    const a = Math.PI * s; // 0..pi
    const z = f.zL + (f.zR - f.zL) * (0.5 - 0.5 * Math.cos(a));
    const x = f.x - SHIP_L / 2 - tow - f.depth * Math.pow(Math.sin(a), 1.4);
    pts.push(new THREE.Vector3(x, 0, z));
  }
  return pts;
};
export const apexOf = (f: Fleet): [number, number] => [f.x - SHIP_L / 2 - 70 - f.depth, (f.zL + f.zR) / 2];

export const Barrier: React.FC<{ t: number; fleet?: Fleet; screen?: boolean }> = ({ t, fleet = FLEET, screen = false }) => {
  const pts = useMemo(() => uPath(fleet), [fleet]);
  const curve = useMemo(() => new THREE.CatmullRomCurve3(pts), [pts]);
  // floats sit on the waves: rebuild centreline heights per frame (cheap: 120 pts)
  const live = pts.map((p) => new THREE.Vector3(p.x, seaY(p.x, p.z, t) * 0.8 + 0.4, p.z));
  const liveCurve = new THREE.CatmullRomCurve3(live);
  const tube = new THREE.TubeGeometry(liveCurve, 360, 1.6, 12, false);
  const ft = useMemo(() => foamTex(), []);
  const foamStrip = useMemo(() => {
    // flat ribbon of foam along the barrier (reads as a clean line from the air => no aliasing)
    const g = new THREE.BufferGeometry();
    const P: number[] = [];
    const U: number[] = [];
    const sp = curve.getSpacedPoints(300);
    for (let i = 0; i < sp.length; i++) {
      const p = sp[i];
      const tg = curve.getTangentAt(Math.min(1, i / (sp.length - 1)));
      const nx = -tg.z;
      const nz = tg.x;
      const w = 9;
      P.push(p.x + nx * w, 0.25, p.z + nz * w, p.x - nx * w, 0.25, p.z - nz * w);
      U.push(i / 8, 0, i / 8, 1);
    }
    const idx: number[] = [];
    for (let i = 0; i < sp.length - 1; i++) {
      const a = i * 2;
      idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
    }
    g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(U, 2));
    g.setIndex(idx);
    g.computeVertexNormals();
    return g;
  }, [curve]);
  const ap = apexOf(fleet);
  return (
    <group>
      <mesh geometry={tube} castShadow>
        <meshStandardMaterial color="#f0a21a" roughness={0.45} metalness={0.1} />
      </mesh>
      <mesh geometry={foamStrip} renderOrder={3}>
        <meshStandardMaterial map={ft} transparent opacity={0.85} depthWrite={false} roughness={0.9} />
      </mesh>
      {screen && <ScreenSkirt pts={pts} />}
      {/* tow lines */}
      {[fleet.zL, fleet.zR].map((z, i) => {
        const a = new THREE.Vector3(fleet.x - SHIP_L / 2, 1.5, z);
        const b = i === 0 ? live[0] : live[live.length - 1];
        const mid = a.clone().add(b).multiplyScalar(0.5);
        const len = a.distanceTo(b);
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
        return (
          <mesh key={i} position={mid} quaternion={q}>
            <cylinderGeometry args={[0.6, 0.6, len, 8]} />
            <meshStandardMaterial color="#2b2b2b" roughness={0.8} />
          </mesh>
        );
      })}
      {/* retention zone at the apex */}
      <group position={[ap[0] - 22, 0, ap[1]]}>
        <mesh position={[0, 0.4, 0]} castShadow>
          <boxGeometry args={[44, 1.6, 50]} />
          <meshStandardMaterial color="#f0a21a" roughness={0.5} transparent opacity={0.0} />
        </mesh>
        {[-25, 25].map((s) => (
          <mesh key={s} position={[0, 0.4 + seaY(ap[0], ap[1] + s, t) * 0.8, s]} castShadow>
            <boxGeometry args={[44, 1.8, 2]} />
            <meshStandardMaterial color="#f0a21a" roughness={0.5} />
          </mesh>
        ))}
        <mesh position={[-22, 0.4 + seaY(ap[0] - 44, ap[1], t) * 0.8, 0]} castShadow>
          <boxGeometry args={[2, 1.8, 52]} />
          <meshStandardMaterial color="#f0a21a" roughness={0.5} />
        </mesh>
      </group>
    </group>
  );
};

/** underwater screen hanging below the floats */
const netTex = () =>
  canvasTex("netTex", 256, (ctx, n) => {
    ctx.clearRect(0, 0, n, n);
    ctx.fillStyle = "rgba(30,38,40,0.55)";
    ctx.fillRect(0, 0, n, n);
    ctx.fillStyle = "rgba(20,26,28,0.9)";
    for (let k = 0; k < n; k += 16) {
      ctx.fillRect(k, 0, 3, n);
      ctx.fillRect(0, k, n, 3);
    }
  });
const ScreenSkirt: React.FC<{ pts: THREE.Vector3[] }> = ({ pts }) => {
  const geo = useMemo(() => {
    const P: number[] = [];
    const U: number[] = [];
    let acc = 0;
    for (let i = 0; i < pts.length; i++) {
      if (i) acc += pts[i].distanceTo(pts[i - 1]);
      P.push(pts[i].x, -0.2, pts[i].z, pts[i].x, -4.2, pts[i].z);
      U.push(acc / 4, 0, acc / 4, 1);
    }
    const idx: number[] = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const a = i * 2;
      idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(U, 2));
    g.setIndex(idx);
    g.computeVertexNormals();
    return g;
  }, [pts]);
  const tx = useMemo(() => netTex(), []);
  return (
    <mesh geometry={geo}>
      <meshStandardMaterial map={tx} transparent side={THREE.DoubleSide} depthWrite={false} roughness={0.9} />
    </mesh>
  );
};

/* ---------------- flow chevrons on the water ---------------- */
export const FlowArrows: React.FC<{ t: number; fleet?: Fleet; k: number }> = ({ t, fleet = FLEET, k }) => {
  const ap = apexOf(fleet);
  const rows = 5;
  const shape = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(0, 0);
    s.lineTo(-26, 22);
    s.lineTo(-14, 22);
    s.lineTo(10, 0);
    s.lineTo(-14, -22);
    s.lineTo(-26, -22);
    s.closePath();
    return s;
  }, []);
  if (k <= 0.01) return null;
  const out: React.ReactNode[] = [];
  for (let r = 0; r < rows; r++)
    for (let c = 0; c < 3; c++) {
      const ph = (t * 0.25 + r / rows) % 1;
      const zz = (c - 1) * 260 * (1 - ph * 0.85);
      const xx = fleet.x - 120 - ph * (fleet.x - 120 - ap[0] + 40);
      const op = k * Math.sin(ph * Math.PI) * 0.85;
      out.push(
        <mesh key={`${r}${c}`} position={[xx, 3, zz + ap[1]]} rotation={[-Math.PI / 2, 0, Math.PI]}>
          <shapeGeometry args={[shape]} />
          <meshBasicMaterial color="#ffd23f" transparent opacity={op} toneMapped={false} depthWrite={false} side={THREE.DoubleSide} />
        </mesh>,
      );
    }
  return <group>{out}</group>;
};

/* ---------------- underwater ---------------- */
export const Fish: React.FC<{ t: number; center: [number, number, number]; n?: number; seed?: number; dir?: number }> = ({ t, center, n = 70, seed = 3, dir = 1 }) => {
  const geo = useMemo(() => {
    const g = new THREE.SphereGeometry(0.5, 12, 8);
    g.scale(1.6, 0.55, 0.3);
    return g;
  }, []);
  const tail = useMemo(() => new THREE.ConeGeometry(0.28, 0.5, 4), []);
  return (
    <group>
      {Array.from({ length: n }).map((_, i) => {
        const ph = rand(seed + i) * 6.28;
        const x = center[0] + ((rand(seed + i * 3) - 0.5) * 30 + dir * t * (1.6 + rand(i) * 0.6)) % 60;
        const y = center[1] + (rand(seed + i * 5) - 0.5) * 6 + Math.sin(t * 1.3 + ph) * 0.3;
        const z = center[2] + (rand(seed + i * 7) - 0.5) * 22;
        const sw = Math.sin(t * 9 + ph) * 0.25;
        return (
          <group key={i} position={[x, y, z]} rotation={[0, dir > 0 ? 0 : Math.PI, 0]}>
            <mesh geometry={geo} rotation={[0, sw * 0.4, 0]}>
              <meshStandardMaterial color="#9fb7c4" metalness={0.7} roughness={0.3} />
            </mesh>
            <mesh geometry={tail} position={[-0.85, 0, 0]} rotation={[0, sw, Math.PI / 2]}>
              <meshStandardMaterial color="#7f98a6" metalness={0.6} roughness={0.35} />
            </mesh>
          </group>
        );
      })}
    </group>
  );
};

export const LightShafts: React.FC<{ t: number; center: [number, number, number] }> = ({ t, center }) => {
  const tx = useMemo(
    () =>
      canvasTex("shaft", 128, (ctx, n) => {
        const g = ctx.createLinearGradient(0, 0, 0, n);
        g.addColorStop(0, "rgba(200,235,255,0.55)");
        g.addColorStop(1, "rgba(200,235,255,0)");
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, n, n);
        const h = ctx.createLinearGradient(0, 0, n, 0);
        h.addColorStop(0, "rgba(0,0,0,1)");
        h.addColorStop(0.5, "rgba(0,0,0,0)");
        h.addColorStop(1, "rgba(0,0,0,1)");
        ctx.globalCompositeOperation = "destination-out";
        ctx.fillStyle = h;
        ctx.fillRect(0, 0, n, n);
      }),
    [],
  );
  return (
    <group position={center}>
      {Array.from({ length: 9 }).map((_, i) => (
        <mesh key={i} position={[(rand(i) - 0.5) * 40, -9, (rand(i + 4) - 0.5) * 20 - 6]} rotation={[0, (rand(i + 9) - 0.5) * 0.6, 0.25]}>
          <planeGeometry args={[3 + rand(i + 2) * 4, 22]} />
          <meshBasicMaterial map={tx} transparent opacity={0.35 + 0.15 * Math.sin(t * 0.8 + i)} blending={THREE.AdditiveBlending} depthWrite={false} side={THREE.DoubleSide} fog={false} />
        </mesh>
      ))}
    </group>
  );
};

/* ---------------- river (Jakarta) ---------------- */
/** detailed house: plastered walls in varied colours, windows with frames, door, clay-tile gable roof */
const wallTex = (seed: number, base: string) =>
  canvasTex("wall" + seed + base, 256, (ctx, n) => {
    ctx.fillStyle = base;
    ctx.fillRect(0, 0, n, n);
    const img = ctx.getImageData(0, 0, n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const k = (fbm(x / 20 + seed, y / 20, 4) - 0.5) * 30 - (y > n * 0.8 ? (fbm(x / 8, y / 40, 2) > 0.5 ? 22 : 8) : 0);
        img.data[i] += k;
        img.data[i + 1] += k;
        img.data[i + 2] += k;
      }
    ctx.putImageData(img, 0, 0);
    // two floors of windows
    for (let fl = 0; fl < 2; fl++) {
      const y0 = fl === 0 ? n * 0.56 : n * 0.12;
      for (let w = 0; w < 2; w++) {
        const x0 = n * (0.12 + w * 0.5);
        if (fl === 0 && w === 1) {
          // door
          ctx.fillStyle = "#5a3b28";
          ctx.fillRect(x0 + 10, y0 - 6, 52, n * 0.38);
          continue;
        }
        ctx.fillStyle = "#f3f0e8";
        ctx.fillRect(x0 - 4, y0 - 4, 82, 74);
        ctx.fillStyle = "#26333a";
        ctx.fillRect(x0, y0, 74, 66);
        ctx.fillStyle = "#f3f0e8";
        ctx.fillRect(x0 + 35, y0, 4, 66);
        ctx.fillRect(x0, y0 + 30, 74, 4);
        // half-drawn curtain
        ctx.fillStyle = "rgba(210,190,150,0.6)";
        ctx.fillRect(x0 + 2, y0 + 2, 20, 62);
      }
    }
  });
const roofTex = () =>
  canvasTex("roofTile", 256, (ctx, n) => {
    ctx.fillStyle = "#9a4a2e";
    ctx.fillRect(0, 0, n, n);
    for (let y = 0; y < n; y += 16)
      for (let x = 0; x < n; x += 22) {
        const off = (y / 16) % 2 ? 11 : 0;
        const k = rand(x * 7 + y) * 40 - 20;
        ctx.fillStyle = `rgb(${150 + k},${72 + k * 0.6},${46 + k * 0.4})`;
        ctx.fillRect(x + off, y, 20, 13);
        ctx.fillStyle = "rgba(40,20,10,0.35)";
        ctx.fillRect(x + off, y + 12, 20, 3);
      }
    // weathering
    const img = ctx.getImageData(0, 0, n, n);
    for (let i = 0; i < n * n; i++) {
      const k = (fbm((i % n) / 30, Math.floor(i / n) / 30, 3) - 0.5) * 50;
      img.data[i * 4] += k;
      img.data[i * 4 + 1] += k;
      img.data[i * 4 + 2] += k;
    }
    ctx.putImageData(img, 0, 0);
  });
const WALLS = ["#e9dfc8", "#cfe0c8", "#e8c9c1", "#c9d7e3", "#efe3b0", "#d8d2c8"];
const gableGeo = (w: number, d: number, h: number) => {
  const s = new THREE.Shape();
  s.moveTo(-w / 2 - 0.6, 0);
  s.lineTo(0, h);
  s.lineTo(w / 2 + 0.6, 0);
  s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: d + 1.2, bevelEnabled: false });
  g.translate(0, 0, -(d + 1.2) / 2);
  return g;
};
export const House: React.FC<{ position: [number, number, number]; rotY?: number; w?: number; d?: number; seed?: number; floors?: number }> = ({
  position,
  rotY = 0,
  w = 7,
  d = 9,
  seed = 1,
  floors = 2,
}) => {
  const base = WALLS[Math.floor(rand(seed * 3) * WALLS.length)];
  const wt = useMemo(() => wallTex(seed % 6, base), [seed, base]);
  const rt = useMemo(() => {
    const r = roofTex().clone();
    r.needsUpdate = true;
    r.repeat.set(w / 4, d / 4);
    return r;
  }, [w, d]);
  const H = floors * 3.2;
  const roof = useMemo(() => gableGeo(w, d, 2.6), [w, d]);
  return (
    <group position={position} rotation={[0, rotY, 0]}>
      <mesh position={[0, H / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[w, H, d]} />
        <meshStandardMaterial map={wt} roughness={0.9} />
      </mesh>
      <mesh geometry={roof} position={[0, H, 0]} castShadow receiveShadow>
        <meshStandardMaterial map={rt} roughness={0.85} />
      </mesh>
      {/* small balcony / awning */}
      <mesh position={[0, 3.3, d / 2 + 0.7]} castShadow>
        <boxGeometry args={[w * 0.8, 0.18, 1.4]} />
        <meshStandardMaterial color="#7d7f80" roughness={0.7} metalness={0.3} />
      </mesh>
    </group>
  );
};

export const RIVER = { w: 46, y: 0 };
const concreteBank = () =>
  canvasTex("bank", 256, (ctx, n) => {
    ctx.fillStyle = "#8f8b80";
    ctx.fillRect(0, 0, n, n);
    const img = ctx.getImageData(0, 0, n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const k = (fbm(x / 16, y / 16, 4) - 0.5) * 40 - (y > n * 0.7 ? 30 : 0);
        img.data[i] += k;
        img.data[i + 1] += k * 1.05;
        img.data[i + 2] += k * 0.9;
      }
    ctx.putImageData(img, 0, 0);
  });

/** river runs along x (flow toward +x). banks at z = ±RIVER.w/2 */
export const RiverScene: React.FC<{ t: number }> = ({ t }) => {
  const bt = useMemo(() => {
    const b = concreteBank().clone();
    b.needsUpdate = true;
    b.wrapS = b.wrapT = THREE.RepeatWrapping;
    b.repeat.set(60, 1);
    return b;
  }, []);
  const houses = useMemo(() => {
    const out: { p: [number, number, number]; r: number; w: number; d: number; s: number; f: number }[] = [];
    for (const side of [-1, 1])
      for (let i = 0; i < 120; i++) {
        const w = 6 + rand(i * 3 + side) * 3;
        const row = i % 4;
        const x = -260 + Math.floor(i / 4) * 15 + rand(i + side * 9) * 4 + (row % 2) * 6;
        const z = side * (RIVER.w / 2 + 11 + row * 13 + rand(i * 2) * 2);
        out.push({ p: [x, 3.2, z], r: side > 0 ? Math.PI : 0, w, d: 8 + rand(i) * 3, s: i * 7 + (side > 0 ? 3 : 0), f: rand(i * 11 + side) > 0.35 ? 2 : 1 });
      }
    return out;
  }, []);
  const nm = useImgTex("tex/waternormals.jpg", (x) => {
    x.wrapS = x.wrapT = THREE.RepeatWrapping;
    x.repeat.set(30, 3);
  });
  if (nm) nm.offset.set(-t * 0.05, 0);
  return (
    <group>
      {/* murky river */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
        <planeGeometry args={[1200, RIVER.w]} />
        <meshStandardMaterial color="#4e4a33" roughness={0.25} normalMap={nm ?? undefined} normalScale={new THREE.Vector2(0.3, 0.3)} />
      </mesh>
      {/* concrete walls + top ground */}
      {[-1, 1].map((s) => (
        <group key={s}>
          <mesh position={[0, 1.2, s * (RIVER.w / 2 + 0.6)]} receiveShadow castShadow>
            <boxGeometry args={[1200, 6, 1.2]} />
            <meshStandardMaterial map={bt} roughness={0.95} />
          </mesh>
          <mesh position={[0, 3.2, s * (RIVER.w / 2 + 60)]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
            <planeGeometry args={[1200, 118]} />
            <meshStandardMaterial color="#7d776b" roughness={1} />
          </mesh>
          {/* street along the bank */}
          <mesh position={[0, 3.25, s * (RIVER.w / 2 + 4.5)]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
            <planeGeometry args={[1200, 7]} />
            <meshStandardMaterial color="#55575a" roughness={0.9} />
          </mesh>
        </group>
      ))}
      <Skyline />
      {houses.map((h, i) => (
        <House key={i} position={h.p} rotY={h.r} w={h.w} d={h.d} seed={h.s} floors={h.f} />
      ))}
      {/* a few big trees (large enough to stay stable) */}
      {[-180, -95, 40, 150, 230].map((x, i) => (
        <group key={x} position={[x, 3.2, (i % 2 ? 1 : -1) * (RIVER.w / 2 + 5)]}>
          <mesh position={[0, 3, 0]} castShadow>
            <cylinderGeometry args={[0.35, 0.5, 6, 8]} />
            <meshStandardMaterial color="#5b4636" roughness={1} />
          </mesh>
          <mesh position={[0, 7.5, 0]} castShadow>
            <icosahedronGeometry args={[4.2, 3]} />
            <meshStandardMaterial color="#4c6a35" roughness={0.95} flatShading={false} />
          </mesh>
        </group>
      ))}
    </group>
  );
};

/** solar-powered river Interceptor (catamaran + conveyor + bins + solar roof) and a guiding boom */
export const Interceptor: React.FC<{ t: number; x?: number }> = ({ t, x = 0 }) => {
  const solar = useMemo(
    () =>
      canvasTex("solar", 256, (ctx, n) => {
        ctx.fillStyle = "#1b2b44";
        ctx.fillRect(0, 0, n, n);
        ctx.fillStyle = "#2a4166";
        for (let y = 4; y < n; y += 32) for (let xx = 4; xx < n; xx += 32) ctx.fillRect(xx, y, 26, 26);
      }),
    [],
  );
  const belt = useMemo(() => {
    const b = canvasTex("belt", 128, (ctx, n) => {
      ctx.fillStyle = "#2b2d2f";
      ctx.fillRect(0, 0, n, n);
      ctx.fillStyle = "#4a4d50";
      for (let y = 0; y < n; y += 16) ctx.fillRect(0, y, n, 5);
    }).clone();
    b.needsUpdate = true;
    b.wrapS = b.wrapT = THREE.RepeatWrapping;
    b.repeat.set(1, 6);
    return b;
  }, []);
  belt.offset.set(0, -t * 0.6);
  const bob = Math.sin(t * 1.2) * 0.08;
  return (
    <group position={[x, bob, -6]}>
      {/* pontoons */}
      {[-4.2, 4.2].map((z) => (
        <mesh key={z} position={[0, 0.2, z]} castShadow receiveShadow>
          <boxGeometry args={[24, 2.2, 2.6]} />
          <meshStandardMaterial color="#e6e6e0" roughness={0.6} />
        </mesh>
      ))}
      {/* deck */}
      <mesh position={[-3, 1.5, 0]} castShadow receiveShadow>
        <boxGeometry args={[16, 0.4, 11]} />
        <meshStandardMaterial color="#5f6468" roughness={0.8} />
      </mesh>
      {/* inclined conveyor at the mouth */}
      <mesh position={[7.5, 1.0, 0]} rotation={[0, 0, 0.42]} castShadow receiveShadow>
        <boxGeometry args={[10, 0.3, 5.2]} />
        <meshStandardMaterial map={belt} roughness={0.8} />
      </mesh>
      {[-2.8, 2.8].map((z) => (
        <mesh key={z} position={[7.5, 1.6, z]} rotation={[0, 0, 0.42]} castShadow>
          <boxGeometry args={[10.4, 1.4, 0.3]} />
          <meshStandardMaterial color="#0a77b8" roughness={0.5} />
        </mesh>
      ))}
      {/* dumpsters */}
      {[-1, -6, -11].map((dx) => (
        <mesh key={dx} position={[dx, 2.8, 0]} castShadow receiveShadow>
          <boxGeometry args={[4.2, 2.4, 6]} />
          <meshStandardMaterial color="#1e6fa8" roughness={0.6} metalness={0.3} />
        </mesh>
      ))}
      {/* solar roof on posts */}
      {[-14, 4].map((dx) =>
        [-5, 5].map((z) => (
          <mesh key={`${dx}${z}`} position={[dx, 4.6, z]} castShadow>
            <boxGeometry args={[0.35, 6, 0.35]} />
            <meshStandardMaterial color="#d9d9d4" roughness={0.6} />
          </mesh>
        )),
      )}
      <mesh position={[-5, 7.7, 0]} rotation={[0, 0, 0.05]} castShadow receiveShadow>
        <boxGeometry args={[20, 0.3, 12]} />
        <meshStandardMaterial map={solar} roughness={0.25} metalness={0.5} />
      </mesh>
      {/* guiding boom from the bank to the mouth */}
      <group position={[33, 0.25, -12]} rotation={[0, 0.5, 0]}>
        <mesh rotation={[0, 0, Math.PI / 2]} castShadow>
          <cylinderGeometry args={[0.5, 0.5, 44, 12]} />
          <meshStandardMaterial color="#f0a21a" roughness={0.5} />
        </mesh>
      </group>
    </group>
  );
};

/** distant city towers with lit-window texture (big, so they stay stable) */
const towerTex = () =>
  canvasTex("towerWin", 256, (ctx, n) => {
    ctx.fillStyle = "#8d969c";
    ctx.fillRect(0, 0, n, n);
    for (let y = 6; y < n; y += 16)
      for (let x = 6; x < n; x += 14) {
        const k = rand(x * 13 + y * 7);
        ctx.fillStyle = k > 0.85 ? "#8fa3b0" : "#5d6f7b";
        ctx.fillRect(x, y, 9, 10);
      }
  });
const Skyline: React.FC = () => {
  const items = useMemo(
    () =>
      Array.from({ length: 26 }, (_, i) => ({
        x: -500 + i * 42 + rand(i) * 20,
        z: -380 - rand(i * 3) * 300,
        w: 22 + rand(i * 5) * 20,
        h: 40 + rand(i * 7) * 110,
      })),
    [],
  );
  return (
    <>
      {items.map((b, i) => {
        const t = towerTex().clone();
        t.needsUpdate = true;
        t.wrapS = t.wrapT = THREE.RepeatWrapping;
        t.repeat.set(b.w / 16, b.h / 16);
        return (
          <mesh key={i} position={[b.x, 3 + b.h / 2, b.z]}>
            <boxGeometry args={[b.w, b.h, b.w]} />
            <meshStandardMaterial map={t} roughness={0.5} metalness={0.2} />
          </mesh>
        );
      })}
    </>
  );
};

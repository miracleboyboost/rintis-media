import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { canvasTex, fbm } from "./DamWorld";
import { rand } from "../theme";

/* =========================================================
   1 unit = 1 m. Robot field on a square grid of CELL metres.
   Pods (shelving towers) sit in blocks; aisles between them.
   ========================================================= */
export const CELL = 1.25;
export const GX = 48; // cells in x
export const GZ = 36; // cells in z
export const cx = (i: number) => (i - GX / 2 + 0.5) * CELL;
export const cz = (j: number) => (j - GZ / 2 + 0.5) * CELL;

/** is cell (i,j) a storage cell (pod parked) ? blocks of 2 wide x 5 long with aisles */
export const isStorage = (i: number, j: number) => {
  if (i < 4 || i >= GX - 6 || j < 3 || j >= GZ - 3) return false;
  const bi = (i - 4) % 3; // 2 cells pods + 1 aisle
  const bj = (j - 3) % 6; // 5 cells pods + 1 aisle
  return bi < 2 && bj < 5;
};

/* ---------------- floor with fiducial codes ---------------- */
const floorTex = () =>
  canvasTex("whFloor", 256, (ctx, n) => {
    ctx.fillStyle = "#7f8180";
    ctx.fillRect(0, 0, n, n);
    const img = ctx.getImageData(0, 0, n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const k = (fbm(x / 30, y / 30, 4) - 0.5) * 18 + (rand(x * 7 + y * 131) - 0.5) * 8;
        img.data[i] += k;
        img.data[i + 1] += k;
        img.data[i + 2] += k;
      }
    ctx.putImageData(img, 0, 0);
    // faint saw-cut joints at cell borders
    ctx.fillStyle = "rgba(60,60,60,0.25)";
    ctx.fillRect(0, 0, n, 2);
    ctx.fillRect(0, 0, 2, n);
    // fiducial sticker in the middle of the cell (2D matrix code)
    const s = 40;
    const x0 = n / 2 - s / 2;
    const y0 = n / 2 - s / 2;
    ctx.fillStyle = "#f2f2ee";
    ctx.fillRect(x0 - 4, y0 - 4, s + 8, s + 8);
    ctx.fillStyle = "#151515";
    ctx.fillRect(x0, y0, s, s);
    ctx.fillStyle = "#f2f2ee";
    const m = 8;
    const c = s / m;
    for (let a = 1; a < m - 1; a++)
      for (let b = 1; b < m - 1; b++) if (rand(a * 17 + b * 3 + 5) > 0.5) ctx.fillRect(x0 + a * c, y0 + b * c, c, c);
  });

export const Floor: React.FC = () => {
  const t = useMemo(() => {
    const x = floorTex().clone();
    x.needsUpdate = true;
    x.wrapS = x.wrapT = THREE.RepeatWrapping;
    x.repeat.set(GX + 24, GZ + 24);
    x.anisotropy = 16;
    return x;
  }, []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[(GX + 24) * CELL, (GZ + 24) * CELL]} />
        <meshStandardMaterial map={t} roughness={0.42} metalness={0.05} envMapIntensity={0.5} />
      </mesh>
      {/* yellow safety boundary of the robot field (wide line => stable) */}
      {[
        [0, -(GZ / 2) * CELL - 0.3, GX * CELL + 1.2, 0.18],
        [0, (GZ / 2) * CELL + 0.3, GX * CELL + 1.2, 0.18],
        [-(GX / 2) * CELL - 0.3, 0, 0.18, GZ * CELL + 1.2],
        [(GX / 2) * CELL + 0.3, 0, 0.18, GZ * CELL + 1.2],
      ].map(([x, z, w, d], i) => (
        <mesh key={i} rotation={[-Math.PI / 2, 0, 0]} position={[x, 0.01, z]}>
          <planeGeometry args={[w, d]} />
          <meshStandardMaterial color="#e0b21f" roughness={0.6} />
        </mesh>
      ))}
    </group>
  );
};

/* ---------------- pods (yellow fabric shelving towers) ---------------- */
const podTex = () =>
  canvasTex("podSide", 256, (ctx, n) => {
    ctx.fillStyle = "#d9a81e";
    ctx.fillRect(0, 0, n, n);
    const rows = 6;
    const cols = 3;
    const bh = n / rows;
    const bw = n / cols;
    const items = ["#c94b3b", "#2f6fb0", "#3f8a4a", "#e8e2d2", "#7a4a8a", "#d9cdb0", "#2b2b2b", "#e07a2f"];
    for (let r = 0; r < rows; r++)
      for (let c = 0; c < cols; c++) {
        const x = c * bw;
        const y = r * bh;
        // fabric bin face with darker opening + elastic band
        ctx.fillStyle = "#e3b52a";
        ctx.fillRect(x + 2, y + 2, bw - 4, bh - 4);
        ctx.fillStyle = "#4a3a12";
        ctx.fillRect(x + 6, y + 6, bw - 12, bh * 0.42);
        // items peeking out
        for (let k = 0; k < 3; k++) {
          ctx.fillStyle = items[Math.floor(rand(r * 31 + c * 7 + k) * items.length)];
          const iw = 8 + rand(r + c * 5 + k) * 18;
          ctx.fillRect(x + 8 + k * (bw - 16) / 3, y + 8 + rand(k + r) * 6, iw, bh * 0.36 - rand(c + k) * 6);
        }
        ctx.fillStyle = "#b4881a";
        ctx.fillRect(x + 2, y + bh * 0.5, bw - 4, 3);
      }
    // fabric weave noise
    const img = ctx.getImageData(0, 0, n, n);
    for (let i = 0; i < n * n; i++) {
      const k = (rand(i) - 0.5) * 10;
      img.data[i * 4] += k;
      img.data[i * 4 + 1] += k;
      img.data[i * 4 + 2] += k;
    }
    ctx.putImageData(img, 0, 0);
  });

export const POD_H = 2.35;
const POD_W = 0.92;
const LEG = 0.36; // clearance for the robot

/** a single detailed pod (for hero shots) */
export const Pod: React.FC<{ position?: [number, number, number]; yaw?: number; lift?: number }> = ({ position = [0, 0, 0], yaw = 0, lift = 0 }) => {
  const t = useMemo(() => podTex(), []);
  return (
    <group position={position} rotation={[0, yaw, 0]}>
      <group position={[0, lift, 0]}>
        <mesh position={[0, LEG + POD_H / 2, 0]} castShadow receiveShadow>
          <boxGeometry args={[POD_W, POD_H, POD_W]} />
          <meshStandardMaterial map={t} roughness={0.85} />
        </mesh>
        {/* steel frame + legs */}
        {[-1, 1].map((sx) =>
          [-1, 1].map((sz) => (
            <mesh key={`${sx}${sz}`} position={[sx * (POD_W / 2 - 0.02), (LEG + POD_H) / 2, sz * (POD_W / 2 - 0.02)]} castShadow>
              <boxGeometry args={[0.05, LEG + POD_H, 0.05]} />
              <meshStandardMaterial color="#3d4247" metalness={0.6} roughness={0.4} />
            </mesh>
          )),
        )}
        <mesh position={[0, LEG - 0.02, 0]} castShadow>
          <boxGeometry args={[POD_W, 0.05, POD_W]} />
          <meshStandardMaterial color="#3d4247" metalness={0.6} roughness={0.4} />
        </mesh>
        <mesh position={[0, LEG + POD_H + 0.02, 0]}>
          <boxGeometry args={[POD_W + 0.02, 0.04, POD_W + 0.02]} />
          <meshStandardMaterial color="#3d4247" metalness={0.6} roughness={0.4} />
        </mesh>
      </group>
    </group>
  );
};

/** hundreds of parked pods as instanced meshes */
export const PodField: React.FC<{ skip?: (i: number, j: number) => boolean }> = ({ skip }) => {
  const cells = useMemo(() => {
    const out: [number, number][] = [];
    for (let i = 0; i < GX; i++) for (let j = 0; j < GZ; j++) if (isStorage(i, j) && !(skip && skip(i, j)) && rand(i * 53 + j * 7) > 0.12) out.push([i, j]);
    return out;
  }, [skip]);
  const body = useRef<THREE.InstancedMesh>(null);
  const legs = useRef<THREE.InstancedMesh>(null);
  const t = useMemo(() => podTex(), []);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    cells.forEach(([i, j], k) => {
      const yaw = Math.floor(rand(i + j * 13) * 4) * (Math.PI / 2);
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw);
      m.compose(new THREE.Vector3(cx(i), LEG + POD_H / 2, cz(j)), q, new THREE.Vector3(1, 1, 1));
      body.current!.setMatrixAt(k, m);
      m.compose(new THREE.Vector3(cx(i), LEG / 2, cz(j)), q, new THREE.Vector3(1, 1, 1));
      legs.current!.setMatrixAt(k, m);
    });
    body.current!.instanceMatrix.needsUpdate = true;
    legs.current!.instanceMatrix.needsUpdate = true;
  });
  const legGeo = useMemo(() => {
    const parts: THREE.BufferGeometry[] = [];
    for (const sx of [-1, 1])
      for (const sz of [-1, 1]) {
        const g = new THREE.BoxGeometry(0.06, LEG, 0.06);
        g.translate(sx * (POD_W / 2 - 0.03), 0, sz * (POD_W / 2 - 0.03));
        parts.push(g.toNonIndexed());
      }
    const n = parts.reduce((a, g) => a + g.attributes.position.count, 0);
    const pos = new Float32Array(n * 3);
    const nor = new Float32Array(n * 3);
    let o = 0;
    parts.forEach((g) => {
      pos.set(g.attributes.position.array as Float32Array, o * 3);
      nor.set(g.attributes.normal.array as Float32Array, o * 3);
      o += g.attributes.position.count;
    });
    const out = new THREE.BufferGeometry();
    out.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    out.setAttribute("normal", new THREE.BufferAttribute(nor, 3));
    return out;
  }, []);
  return (
    <>
      <instancedMesh ref={body} args={[undefined, undefined, cells.length]} castShadow receiveShadow>
        <boxGeometry args={[POD_W, POD_H, POD_W]} />
        <meshStandardMaterial map={t} roughness={0.85} />
      </instancedMesh>
      <instancedMesh ref={legs} args={[legGeo, undefined, cells.length]} castShadow>
        <meshStandardMaterial color="#3d4247" metalness={0.6} roughness={0.4} />
      </instancedMesh>
    </>
  );
};

/* ---------------- drive unit robot ---------------- */
const roundedBox = (w: number, h: number, d: number, r: number) => {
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
  const g = new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: true, bevelSize: 0.02, bevelThickness: 0.02, bevelSegments: 3, curveSegments: 8 });
  g.rotateX(-Math.PI / 2);
  return g;
};
const BODY = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => (g ??= roundedBox(0.78, 0.2, 0.78, 0.12));
})();
const BUMPER = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => (g ??= roundedBox(0.82, 0.08, 0.82, 0.14));
})();

export const ROBOT_ORANGE = "#e9821f";
/** detailed drive unit. heading 0 = +x. lift raises the turntable (0..1) */
export const Robot: React.FC<{ position: [number, number, number]; heading?: number; lift?: number; spin?: number; led?: string; low?: boolean; camBeam?: number }> = ({
  position,
  heading = 0,
  lift = 0,
  spin = 0,
  led = "#2fd16b",
  low = false,
  camBeam = 0,
}) => (
  <group position={position} rotation={[0, -heading, 0]}>
    {/* black rubber bumper skirt */}
    <mesh geometry={BUMPER()} position={[0, 0.03, 0]} castShadow receiveShadow>
      <meshStandardMaterial color="#1e1f21" roughness={0.8} />
    </mesh>
    {/* orange shell */}
    <mesh geometry={BODY()} position={[0, 0.08, 0]} castShadow receiveShadow>
      <meshStandardMaterial color={ROBOT_ORANGE} roughness={0.42} metalness={0.15} />
    </mesh>
    {/* top deck plate */}
    <mesh position={[0, 0.305, 0]} receiveShadow>
      <boxGeometry args={[0.66, 0.01, 0.66]} />
      <meshStandardMaterial color="#c86a14" roughness={0.5} />
    </mesh>
    {/* lift turntable */}
    <group position={[0, 0.31 + lift * 0.05, 0]} rotation={[0, spin, 0]}>
      <mesh castShadow>
        <cylinderGeometry args={[0.27, 0.29, 0.05, 40]} />
        <meshStandardMaterial color="#2c2f33" metalness={0.5} roughness={0.35} />
      </mesh>
      {[0, 1, 2, 3].map((k) => (
        <mesh key={k} position={[Math.cos((k * Math.PI) / 2) * 0.2, 0.03, Math.sin((k * Math.PI) / 2) * 0.2]}>
          <cylinderGeometry args={[0.025, 0.025, 0.02, 12]} />
          <meshStandardMaterial color="#8a9096" metalness={0.8} roughness={0.25} />
        </mesh>
      ))}
    </group>
    {/* front sensor windows + status LED strip */}
    <mesh position={[0.405, 0.15, 0]}>
      <boxGeometry args={[0.01, 0.06, 0.34]} />
      <meshStandardMaterial color="#0d0f12" roughness={0.1} metalness={0.6} />
    </mesh>
    {[-0.1, 0.1].map((z) => (
      <mesh key={z} position={[0.41, 0.15, z]}>
        <circleGeometry args={[0.018, 16]} />
        <meshBasicMaterial color="#3fa0ff" toneMapped={false} side={THREE.DoubleSide} />
      </mesh>
    ))}
    <mesh position={[-0.405, 0.2, 0]}>
      <boxGeometry args={[0.01, 0.025, 0.3]} />
      <meshBasicMaterial color={low ? "#ff4d3a" : led} toneMapped={false} />
    </mesh>
    {/* label plate */}
    <mesh position={[0, 0.2, 0.405]}>
      <boxGeometry args={[0.22, 0.06, 0.01]} />
      <meshStandardMaterial color="#1e1f21" roughness={0.6} />
    </mesh>
    {/* wheels peeking under the skirt */}
    {[-1, 1].map((s) => (
      <mesh key={s} position={[0, 0.06, s * 0.3]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.06, 0.06, 0.05, 20]} />
        <meshStandardMaterial color="#111" roughness={0.9} />
      </mesh>
    ))}
    {/* downward camera beam (for the floor-code explainer) */}
    {camBeam > 0 && (
      <mesh position={[0, -0.0, 0]} rotation={[Math.PI, 0, 0]}>
        <coneGeometry args={[0.16, 0.08, 32, 1, true]} />
        <meshBasicMaterial color="#58d0ff" transparent opacity={0.45 * camBeam} toneMapped={false} side={THREE.DoubleSide} depthWrite={false} />
      </mesh>
    )}
  </group>
);

/* ---------------- traffic: deterministic robots on one-way aisles ---------------- */
export type Bot = { x: number; z: number; heading: number; carrying: boolean; id: number };
/** aisle lines: vertical aisles at storage gap columns, horizontal at gap rows; alternate directions */
const VA = Array.from({ length: 13 }, (_, k) => 4 + k * 3 + 2).filter((i) => i < GX - 6);
const HA = Array.from({ length: 6 }, (_, k) => 3 + k * 6 + 5).filter((j) => j < GZ - 3);
export const AISLES = { VA, HA };
export const traffic = (t: number, n = 70): Bot[] => {
  const out: Bot[] = [];
  const Lx = GX * CELL;
  const Lz = GZ * CELL;
  for (let k = 0; k < n; k++) {
    const vertical = k % 2 === 0;
    const sp = 1.3; // m/s ~ walking pace
    if (vertical) {
      const lane = VA[(k >> 1) % VA.length];
      const dir = lane % 2 ? 1 : -1;
      const ph = rand(k * 7 + 1) * Lz;
      const p = ((ph + dir * sp * t) % Lz + Lz) % Lz - Lz / 2;
      out.push({ x: cx(lane), z: p, heading: dir > 0 ? Math.PI / 2 : -Math.PI / 2, carrying: rand(k * 3) > 0.45, id: k });
    } else {
      const lane = HA[(k >> 1) % HA.length];
      const dir = lane % 2 ? 1 : -1;
      const ph = rand(k * 11 + 5) * Lx;
      const p = ((ph + dir * sp * t) % Lx + Lx) % Lx - Lx / 2;
      out.push({ x: p, z: cz(lane), heading: dir > 0 ? 0 : Math.PI, carrying: rand(k * 3) > 0.45, id: k });
    }
  }
  // keep robots off each other at crossings: drop the later one if too close
  return out.filter((b, i) => !out.some((o, j) => j < i && Math.hypot(o.x - b.x, o.z - b.z) < 1.4));
};

/** crowd of robots (instanced, simplified) + the pods they carry */
export const Crowd: React.FC<{ t: number; n?: number; exclude?: number[] }> = ({ t, n = 70, exclude = [] }) => {
  const bots = traffic(t, n).filter((b) => !exclude.includes(b.id));
  const body = useRef<THREE.InstancedMesh>(null);
  const top = useRef<THREE.InstancedMesh>(null);
  const pods = useRef<THREE.InstancedMesh>(null);
  const tex = useMemo(() => podTex(), []);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    let c = 0;
    bots.forEach((b, i) => {
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), -b.heading);
      m.compose(new THREE.Vector3(b.x, 0.17, b.z), q, new THREE.Vector3(1, 1, 1));
      body.current!.setMatrixAt(i, m);
      m.compose(new THREE.Vector3(b.x, 0.33, b.z), q, new THREE.Vector3(1, 1, 1));
      top.current!.setMatrixAt(i, m);
      if (b.carrying) {
        m.compose(new THREE.Vector3(b.x, LEG + 0.05 + POD_H / 2, b.z), new THREE.Quaternion(), new THREE.Vector3(1, 1, 1));
        pods.current!.setMatrixAt(c++, m);
      }
    });
    body.current!.count = bots.length;
    top.current!.count = bots.length;
    pods.current!.count = c;
    body.current!.instanceMatrix.needsUpdate = true;
    top.current!.instanceMatrix.needsUpdate = true;
    pods.current!.instanceMatrix.needsUpdate = true;
  });
  return (
    <>
      <instancedMesh ref={body} args={[undefined, undefined, n]} castShadow receiveShadow>
        <boxGeometry args={[0.8, 0.3, 0.8]} />
        <meshStandardMaterial color={ROBOT_ORANGE} roughness={0.45} />
      </instancedMesh>
      <instancedMesh ref={top} args={[undefined, undefined, n]}>
        <cylinderGeometry args={[0.27, 0.27, 0.04, 24]} />
        <meshStandardMaterial color="#2c2f33" roughness={0.4} metalness={0.5} />
      </instancedMesh>
      <instancedMesh ref={pods} args={[undefined, undefined, n]} castShadow receiveShadow>
        <boxGeometry args={[POD_W, POD_H, POD_W]} />
        <meshStandardMaterial map={tex} roughness={0.85} />
      </instancedMesh>
    </>
  );
};

/* ---------------- reserved route cells (central computer) ---------------- */
export const Reservations: React.FC<{ t: number; k: number; n?: number; ahead?: number }> = ({ t, k, n = 70, ahead = 6 }) => {
  const bots = traffic(t, n);
  const cols = ["#33d1ff", "#ff5fd2", "#9dff4a", "#ffd23f", "#ff7a3a", "#7c8cff"];
  if (k <= 0) return null;
  const tiles: React.ReactNode[] = [];
  bots.forEach((b, bi) => {
    const dx = Math.round(Math.cos(b.heading));
    const dz = Math.round(Math.sin(b.heading));
    // snap to the next cell centres ahead of the robot
    for (let s = 1; s <= ahead; s++) {
      const x = Math.round((b.x + dx * s * CELL) / CELL - 0.5) * CELL + CELL / 2;
      const z = Math.round((b.z + dz * s * CELL) / CELL - 0.5) * CELL + CELL / 2;
      const fade = (1 - (s - 1) / ahead) * k;
      tiles.push(
        <mesh key={`${bi}-${s}`} position={[x, 0.02, z]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[CELL * 0.86, CELL * 0.86]} />
          <meshBasicMaterial color={cols[b.id % cols.length]} transparent opacity={0.55 * fade} toneMapped={false} depthWrite={false} />
        </mesh>,
      );
    }
  });
  return <group>{tiles}</group>;
};

/* ---------------- building: steel columns, roof trusses, LED panels, sprinkler pipes ---------------- */
export const Building: React.FC<{ roof?: boolean }> = ({ roof = true }) => {
  const W = (GX + 24) * CELL;
  const D = (GZ + 24) * CELL;
  const H = 20;
  return (
    <group>
      {/* walls (dark, so nothing glares) */}
      {[
        [0, H / 2, -D / 2, W, H, 0.3],
        [0, H / 2, D / 2, W, H, 0.3],
        [-W / 2, H / 2, 0, 0.3, H, D],
        [W / 2, H / 2, 0, 0.3, H, D],
      ].map(([x, y, z, w, h, d], i) => (
        <mesh key={i} position={[x, y, z]} receiveShadow>
          <boxGeometry args={[w, h, d]} />
          <meshStandardMaterial color="#5d646b" roughness={0.9} />
        </mesh>
      ))}
      {roof && <mesh position={[0, H, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <planeGeometry args={[W, D]} />
        <meshStandardMaterial color="#3a3f45" roughness={0.9} side={THREE.DoubleSide} />
      </mesh>}
      {/* columns */}
      {Array.from({ length: 6 }).map((_, i) =>
        Array.from({ length: 4 }).map((__, j) => (
          <mesh key={`${i}-${j}`} position={[-W / 2 + (i + 1) * (W / 7), H / 2, -D / 2 + (j + 1) * (D / 5)]} castShadow>
            <boxGeometry args={[0.45, H, 0.45]} />
            <meshStandardMaterial color="#2f5e8c" roughness={0.6} metalness={0.3} />
          </mesh>
        )),
      )}
      {roof && <>
      {/* roof beams */}
      {Array.from({ length: 12 }).map((_, i) => (
        <mesh key={i} position={[-W / 2 + (i + 0.5) * (W / 12), H - 0.5, 0]}>
          <boxGeometry args={[0.35, 0.8, D]} />
          <meshStandardMaterial color="#454b52" roughness={0.7} metalness={0.4} />
        </mesh>
      ))}
      {/* long LED light bars (soft, not blinding) */}
      {Array.from({ length: 10 }).map((_, i) => (
        <mesh key={i} position={[0, H - 1.1, -D / 2 + (i + 0.5) * (D / 10)]}>
          <boxGeometry args={[W * 0.9, 0.1, 0.35]} />
          <meshBasicMaterial color="#e8eef2" toneMapped={false} />
        </mesh>
      ))}
      {/* red sprinkler mains */}
      {Array.from({ length: 5 }).map((_, i) => (
        <mesh key={i} position={[0, H - 1.6, -D / 2 + (i + 0.5) * (D / 5)]} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[0.09, 0.09, W, 12]} />
          <meshStandardMaterial color="#b3302a" roughness={0.5} />
        </mesh>
      ))}
      </>}
    </group>
  );
};

/* ---------------- picking station (goods-to-person) ---------------- */
export const STATION = { x: (GX / 2) * CELL + 3.2, z: 0 };
export const Station: React.FC<{ t: number; light?: number }> = ({ t, light = 0 }) => {
  const screen = useMemo(
    () =>
      canvasTex("pickScreen", 256, (ctx, n) => {
        ctx.fillStyle = "#0f1b26";
        ctx.fillRect(0, 0, n, n);
        ctx.fillStyle = "#2a7fff";
        ctx.fillRect(0, 0, n, 40);
        ctx.fillStyle = "#e9f1f7";
        ctx.font = "bold 26px sans-serif";
        ctx.fillText("PICK  x1", 16, 30);
        ctx.fillStyle = "#23384a";
        ctx.fillRect(16, 60, n - 32, 120);
        ctx.fillStyle = "#ffd23f";
        ctx.fillRect(40, 84, 80, 70);
        ctx.fillStyle = "#cfe3ee";
        ctx.font = "20px sans-serif";
        ctx.fillText("Bin C-4", 140, 120);
        ctx.fillStyle = "#2fd16b";
        ctx.fillRect(16, 200, n - 32, 36);
      }),
    [],
  );
  return (
    <group position={[STATION.x, 0, STATION.z]}>
      {/* operator platform */}
      <mesh position={[1.6, 0.1, 0]} receiveShadow castShadow>
        <boxGeometry args={[2.4, 0.2, 4.2]} />
        <meshStandardMaterial color="#4a5058" roughness={0.8} />
      </mesh>
      {/* light-curtain frame facing the arriving pod */}
      {[-1.1, 1.1].map((z) => (
        <mesh key={z} position={[0.3, 1.4, z]} castShadow>
          <boxGeometry args={[0.12, 2.8, 0.12]} />
          <meshStandardMaterial color="#e0b21f" roughness={0.5} />
        </mesh>
      ))}
      <mesh position={[0.3, 2.8, 0]} castShadow>
        <boxGeometry args={[0.12, 0.12, 2.32]} />
        <meshStandardMaterial color="#e0b21f" roughness={0.5} />
      </mesh>
      {/* pick-to-light spot on the pod */}
      {light > 0 && (
        <mesh position={[-0.2, 1.55, 0.1]} rotation={[0, Math.PI / 2, 0]}>
          <planeGeometry args={[0.32, 0.3]} />
          <meshBasicMaterial color="#57c2ff" transparent opacity={0.5 * light * (0.7 + 0.3 * Math.sin(t * 8))} toneMapped={false} depthWrite={false} />
        </mesh>
      )}
      {/* workstation screen */}
      <group position={[1.0, 1.55, -1.35]} rotation={[0, -0.6, 0]}>
        <mesh castShadow>
          <boxGeometry args={[0.06, 0.5, 0.7]} />
          <meshStandardMaterial color="#1e2226" roughness={0.6} />
        </mesh>
        <mesh position={[-0.035, 0, 0]} rotation={[0, -Math.PI / 2, 0]}>
          <planeGeometry args={[0.64, 0.44]} />
          <meshBasicMaterial map={screen} toneMapped={false} />
        </mesh>
      </group>
      {/* tote rack + conveyor */}
      <mesh position={[2.2, 0.9, 1.6]} castShadow receiveShadow>
        <boxGeometry args={[0.9, 1.4, 1.0]} />
        <meshStandardMaterial color="#3d4247" roughness={0.6} metalness={0.4} />
      </mesh>
      {[0, 1, 2].map((k) => (
        <mesh key={k} position={[2.2, 1.0 + k * 0.38, 1.6]} castShadow>
          <boxGeometry args={[0.6, 0.28, 0.42]} />
          <meshStandardMaterial color="#2a5fa8" roughness={0.6} />
        </mesh>
      ))}
      <mesh position={[3.3, 0.85, 0]} castShadow receiveShadow>
        <boxGeometry args={[0.8, 0.1, 6]} />
        <meshStandardMaterial color="#2b2d2f" roughness={0.8} />
      </mesh>
      {[0, 1, 2, 3].map((k) => (
        <mesh key={k} position={[3.3, 1.08, -2.4 + ((t * 0.5 + k * 1.4) % 5.6)]} castShadow>
          <boxGeometry args={[0.5, 0.36, 0.6]} />
          <meshStandardMaterial color="#c79a5f" roughness={0.9} />
        </mesh>
      ))}
    </group>
  );
};

/* ---------------- charging dock ---------------- */
export const CHARGE = { x: -(GX / 2) * CELL + 1.2, z: cz(GZ - 2) };
export const Charger: React.FC<{ t: number; active?: number }> = ({ t, active = 0 }) => (
  <group position={[CHARGE.x - 0.9, 0, CHARGE.z]}>
    <mesh position={[0, 0.5, 0]} castShadow receiveShadow>
      <boxGeometry args={[0.35, 1.0, 0.9]} />
      <meshStandardMaterial color="#2c3035" roughness={0.6} metalness={0.3} />
    </mesh>
    <mesh position={[0.19, 0.85, 0]}>
      <boxGeometry args={[0.02, 0.18, 0.5]} />
      <meshBasicMaterial color={active > 0.5 ? "#2fd16b" : "#3a4a3f"} toneMapped={false} />
    </mesh>
    {/* contact plates on the floor */}
    {[-0.18, 0.18].map((z) => (
      <mesh key={z} position={[0.6, 0.012, z]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[0.5, 0.08]} />
        <meshStandardMaterial color="#c9a14a" metalness={0.9} roughness={0.25} emissive="#ffcf4a" emissiveIntensity={active * (0.4 + 0.4 * Math.sin(t * 6))} />
      </mesh>
    ))}
  </group>
);

/* ---------------- Proteus (autonomous, works around people) ---------------- */
export const Proteus: React.FC<{ position: [number, number, number]; heading?: number; t: number }> = ({ position, heading = 0, t }) => (
  <group position={position} rotation={[0, -heading, 0]}>
    <mesh position={[0, 0.17, 0]} castShadow receiveShadow>
      <boxGeometry args={[1.25, 0.28, 0.85]} />
      <meshStandardMaterial color="#d8dcdf" roughness={0.4} />
    </mesh>
    <mesh position={[0, 0.05, 0]}>
      <boxGeometry args={[1.3, 0.06, 0.9]} />
      <meshStandardMaterial color="#1f2124" roughness={0.8} />
    </mesh>
    {/* green light band (signals people) */}
    <mesh position={[0, 0.26, 0]}>
      <boxGeometry args={[1.27, 0.035, 0.87]} />
      <meshBasicMaterial color="#38e07a" toneMapped={false} transparent opacity={0.75 + 0.25 * Math.sin(t * 3)} />
    </mesh>
    {/* green floor halo */}
    <mesh position={[0, 0.01, 0]} rotation={[-Math.PI / 2, 0, 0]}>
      <ringGeometry args={[0.9, 1.15, 48]} />
      <meshBasicMaterial color="#38e07a" transparent opacity={0.35} toneMapped={false} depthWrite={false} />
    </mesh>
    {/* GoCart on top */}
    <group position={[0, 0.32, 0]}>
      <mesh position={[0, 0.65, 0]} castShadow>
        <boxGeometry args={[1.1, 1.2, 0.75]} />
        <meshStandardMaterial color="#5f6870" roughness={0.6} metalness={0.4} transparent opacity={0.0} />
      </mesh>
      {[0, 1, 2].map((k) => (
        <mesh key={k} position={[0, 0.15 + k * 0.45, 0]} castShadow receiveShadow>
          <boxGeometry args={[1.1, 0.04, 0.75]} />
          <meshStandardMaterial color="#5f6870" roughness={0.6} metalness={0.4} />
        </mesh>
      ))}
      {[-1, 1].map((sx) =>
        [-1, 1].map((sz) => (
          <mesh key={`${sx}${sz}`} position={[sx * 0.53, 0.55, sz * 0.35]} castShadow>
            <boxGeometry args={[0.04, 1.1, 0.04]} />
            <meshStandardMaterial color="#5f6870" roughness={0.6} metalness={0.4} />
          </mesh>
        )),
      )}
      {[0, 1].map((k) => (
        <mesh key={k} position={[(k - 0.5) * 0.5, 0.36, 0]} castShadow>
          <boxGeometry args={[0.45, 0.38, 0.6]} />
          <meshStandardMaterial color="#c79a5f" roughness={0.9} />
        </mesh>
      ))}
    </group>
  </group>
);

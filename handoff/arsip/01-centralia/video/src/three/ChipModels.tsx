import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { Realism } from "./Factory";
import { rand } from "../theme";

const rbox = (w: number, h: number, d: number, r = 0.02, s = 4) => new RoundedBoxGeometry(w, h, d, s, r);
const tex = (w: number, h: number, draw: (ctx: CanvasRenderingContext2D) => void, repeat = 1) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  if (repeat !== 1) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat, repeat);
  }
  return t;
};
const cache: Record<string, THREE.Texture> = {};
const once = (k: string, f: () => THREE.Texture) => (cache[k] ??= f());

/* ---------- textures ---------- */
/** die shot: colourful functional blocks */
export const dieTex = () =>
  once("die", () =>
    tex(1024, 1024, (ctx) => {
      ctx.fillStyle = "#151a24";
      ctx.fillRect(0, 0, 1024, 1024);
      const blocks: [number, number, number, number, string][] = [
        [40, 40, 440, 300, "#3a2f6b"],
        [500, 40, 480, 300, "#264d6e"],
        [40, 360, 300, 620, "#4b3a1d"],
        [360, 360, 300, 300, "#1d4a3a"],
        [680, 360, 300, 300, "#5a2440"],
        [360, 680, 620, 300, "#2c3550"],
      ];
      blocks.forEach(([x, y, w, h, col], bi) => {
        ctx.fillStyle = col;
        ctx.fillRect(x, y, w, h);
        for (let i = 0; i < 700; i++) {
          const cx = x + rand(i + bi * 999) * w;
          const cy = y + rand(i * 3 + bi * 77) * h;
          ctx.fillStyle = `rgba(255,255,255,${0.04 + rand(i + bi) * 0.1})`;
          ctx.fillRect(cx, cy, 2 + rand(i * 7) * 8, 2 + rand(i * 11) * 3);
        }
        // regular cache arrays
        if (bi % 2 === 0) {
          ctx.strokeStyle = "rgba(255,255,255,0.12)";
          for (let gx = x + 8; gx < x + w; gx += 16) {
            ctx.beginPath();
            ctx.moveTo(gx, y);
            ctx.lineTo(gx, y + h);
            ctx.stroke();
          }
        }
      });
      ctx.strokeStyle = "rgba(255,210,120,0.5)";
      ctx.lineWidth = 3;
      blocks.forEach(([x, y, w, h]) => ctx.strokeRect(x, y, w, h));
    }),
  );

const pcbTex = () =>
  once("pcb", () =>
    tex(
      1024,
      1024,
      (ctx) => {
        ctx.fillStyle = "#0f2a1f";
        ctx.fillRect(0, 0, 1024, 1024);
        ctx.strokeStyle = "#c9a24a";
        ctx.lineCap = "round";
        for (let i = 0; i < 160; i++) {
          ctx.lineWidth = 2 + rand(i) * 4;
          let x = rand(i * 3) * 1024;
          let y = rand(i * 5) * 1024;
          ctx.beginPath();
          ctx.moveTo(x, y);
          for (let k = 0; k < 4; k++) {
            const d = 40 + rand(i * 7 + k) * 160;
            if (rand(i + k * 13) > 0.5) x += d;
            else y += d;
            ctx.lineTo(x, y);
          }
          ctx.stroke();
          ctx.fillStyle = "#d8b25a";
          ctx.beginPath();
          ctx.arc(x, y, 5, 0, Math.PI * 2);
          ctx.fill();
        }
      },
      3,
    ),
  );

const sandTex = () =>
  once("sand", () =>
    tex(512, 512, (ctx) => {
      ctx.fillStyle = "#d8c39a";
      ctx.fillRect(0, 0, 512, 512);
      for (let i = 0; i < 20000; i++) {
        const v = 170 + rand(i) * 70;
        ctx.fillStyle = `rgb(${v},${v * 0.9},${v * 0.7})`;
        ctx.fillRect(rand(i * 3) * 512, rand(i * 7) * 512, 2, 2);
      }
    }),
  );

/** wafer: circular grid of dies with iridescent tint; `progress` = fraction of dies patterned */
const waferTexCache: Record<number, THREE.Texture> = {};
export const waferTex = (progress = 1) => {
  const key = Math.round(progress * 20);
  return (waferTexCache[key] ??= tex(1024, 1024, (ctx) => {
    ctx.fillStyle = "#00000000";
    ctx.clearRect(0, 0, 1024, 1024);
    const g = ctx.createLinearGradient(0, 0, 1024, 1024);
    g.addColorStop(0, "#8fa3c0");
    g.addColorStop(0.35, "#b9a6d8");
    g.addColorStop(0.6, "#7fc4c9");
    g.addColorStop(1, "#c7b07a");
    ctx.fillStyle = "#9aa3ad";
    ctx.beginPath();
    ctx.arc(512, 512, 510, 0, Math.PI * 2);
    ctx.fill();
    const n = 22;
    const s = 1024 / n;
    let idx = 0;
    const total = n * n;
    for (let i = 0; i < n; i++)
      for (let j = 0; j < n; j++) {
        const cx = i * s + s / 2;
        const cy = j * s + s / 2;
        if (Math.hypot(cx - 512, cy - 512) > 480) continue;
        idx++;
        const on = idx / (total * 0.78) <= key / 20;
        ctx.fillStyle = on ? g : "#a4adb7";
        ctx.fillRect(i * s + 2, j * s + 2, s - 4, s - 4);
        if (on) {
          ctx.fillStyle = "rgba(20,20,40,0.25)";
          ctx.fillRect(i * s + 8, j * s + 8, s * 0.4, s * 0.3);
        }
      }
  }));
};

/* ---------- environments ---------- */
export const DarkStudio: React.FC<{ accent?: string }> = ({ accent = "#ffc21a" }) => (
  <>
    <Realism bg="#07090e" exposure={1.0} envIntensity={0.55} fogNear={8} fogFar={40} />
    <hemisphereLight args={["#5a6f99", "#05060a", 0.35]} />
    <directionalLight position={[3, 6, 4]} intensity={2.2} castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048} />
    <spotLight position={[-4, 3, -2]} angle={0.6} penumbra={1} intensity={40} color={accent} />
    <spotLight position={[4, 2, -3]} angle={0.6} penumbra={1} intensity={30} color="#38bdf8" />
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[80, 80]} />
      <meshStandardMaterial color="#0c0f15" metalness={0.6} roughness={0.32} />
    </mesh>
  </>
);

export const LightStudio: React.FC<{ tint?: string; bg?: string }> = ({ tint = "#ffffff", bg = "#dfe4ea" }) => (
  <>
    <Realism bg={bg} exposure={0.9} envIntensity={0.7} fogNear={18} fogFar={70} />
    <hemisphereLight args={[tint, "#9aa1ab", 0.5]} />
    <directionalLight position={[4, 8, 5]} intensity={2.2} color={tint} castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-6} shadow-camera-right={6} shadow-camera-top={6} shadow-camera-bottom={-6} />
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[80, 80]} />
      <meshStandardMaterial color="#cfd5dd" roughness={0.45} metalness={0.05} />
    </mesh>
  </>
);

/** Cleanroom: white panels, ceiling filter grid, raised perforated floor */
export const CleanRoom: React.FC<{ yellow?: boolean }> = ({ yellow }) => {
  const tint = yellow ? "#ffd36a" : "#ffffff";
  const floor = useMemo(
    () =>
      tex(
        256,
        256,
        (ctx) => {
          ctx.fillStyle = "#aab1ba";
          ctx.fillRect(0, 0, 256, 256);
          ctx.fillStyle = "#b9bfc7";
          for (let x = 8; x < 256; x += 16) for (let y = 8; y < 256; y += 16) ctx.fillRect(x - 2, y - 2, 4, 4);
          ctx.strokeStyle = "#a5acb5";
          ctx.lineWidth = 3;
          ctx.strokeRect(0, 0, 256, 256);
        },
        30,
      ),
    [],
  );
  return (
    <>
      <Realism bg={yellow ? "#b9a35e" : "#b8c0ca"} exposure={0.9} envIntensity={0.7} fogNear={25} fogFar={110} />
      <hemisphereLight args={[tint, "#a09a8a", 0.45]} />
      <directionalLight position={[3, 9, 4]} intensity={1.8} color={tint} castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[60, 60]} />
        <meshStandardMaterial map={floor} roughness={0.5} metalness={0.2} />
      </mesh>
      {/* ceiling filters */}
      {new Array(10).fill(0).map((_, i) =>
        new Array(6).fill(0).map((__, j) => (
          <mesh key={`${i}${j}`} position={[-11 + i * 2.4, 4.2, -6 + j * 2.4]} rotation={[Math.PI / 2, 0, 0]}>
            <planeGeometry args={[2.2, 2.2]} />
            <meshStandardMaterial color={tint} emissive={tint} emissiveIntensity={yellow ? 0.5 : 0.3} side={THREE.DoubleSide} />
          </mesh>
        )),
      )}
      {/* wall panels */}
      {[-1].map((s) => (
        <mesh key={s} position={[0, 2.1, s * 7.5]}>
          <boxGeometry args={[30, 4.2, 0.1]} />
          <meshStandardMaterial color={yellow ? "#c9b77e" : "#c3c9d1"} roughness={0.6} />
        </mesh>
      ))}
    </>
  );
};

/* ---------- objects ---------- */
const gold = new THREE.MeshStandardMaterial({ color: "#d4a73a", metalness: 1, roughness: 0.25 });
const ihsMat = new THREE.MeshStandardMaterial({ color: "#c9ced6", metalness: 0.95, roughness: 0.28 });
const substrateMat = new THREE.MeshStandardMaterial({ color: "#14362a", roughness: 0.55, metalness: 0.1 });

/** Modern chip package (size ~ 1 unit). lid: 0 closed .. 1 lifted away */
export const ChipPackage: React.FC<{
  position?: [number, number, number];
  rotation?: [number, number, number];
  scale?: number;
  lid?: number;
  glow?: number;
}> = ({ position = [0, 0, 0], rotation = [0, 0, 0], scale = 1, lid = 0, glow = 0 }) => {
  const label = useMemo(
    () =>
      once("ihs", () =>
        tex(512, 512, (ctx) => {
          ctx.fillStyle = "#c9ced6";
          ctx.fillRect(0, 0, 512, 512);
          ctx.fillStyle = "rgba(40,44,52,0.75)";
          ctx.font = "bold 64px monospace";
          ctx.fillText("SoC-X3", 60, 200);
          ctx.font = "32px monospace";
          ctx.fillText("3NM · 2024", 60, 260);
          ctx.fillText("TW-58A1-88", 60, 310);
          ctx.beginPath();
          ctx.arc(420, 420, 24, 0, Math.PI * 2);
          ctx.fill();
        }),
      ),
    [],
  );
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh geometry={useMemo(() => rbox(1.2, 0.08, 1.2, 0.02), [])} material={substrateMat} castShadow receiveShadow />
      {/* gold pads bottom edge & small caps */}
      {new Array(14).fill(0).map((_, i) =>
        [-1, 1].map((s) => (
          <mesh key={`${i}${s}`} material={gold} position={[-0.52 + i * 0.08, 0.042, s * 0.57]}>
            <boxGeometry args={[0.04, 0.005, 0.04]} />
          </mesh>
        )),
      )}
      {new Array(8).fill(0).map((_, i) => (
        <mesh key={`c${i}`} position={[-0.42 + (i % 4) * 0.28, 0.06, i < 4 ? -0.5 : 0.5]} castShadow>
          <boxGeometry args={[0.06, 0.03, 0.03]} />
          <meshStandardMaterial color="#8a6b3c" roughness={0.5} />
        </mesh>
      ))}
      {/* die */}
      <mesh position={[0, 0.05, 0]}>
        <boxGeometry args={[0.62, 0.02, 0.62]} />
        <meshStandardMaterial map={dieTex()} emissiveMap={dieTex()} emissive="#ffffff" emissiveIntensity={glow} metalness={0.7} roughness={0.15} />
      </mesh>
      {/* heat spreader lid */}
      <group position={[lid * 0.4, 0.1 + lid * 0.9, -lid * 0.2]} rotation={[lid * 0.6, 0, lid * 0.35]}>
        <mesh geometry={useMemo(() => rbox(0.96, 0.07, 0.96, 0.03), [])} material={ihsMat} castShadow />
        <mesh position={[0, 0.036, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[0.9, 0.9]} />
          <meshStandardMaterial map={label} metalness={0.9} roughness={0.3} />
        </mesh>
      </group>
    </group>
  );
};

/** Grid of transistor cells on a die; on/off flicker driven by t */
export const TransistorGrid: React.FC<{ n?: number; size?: number; t: number; rate?: number; position?: [number, number, number] }> = ({
  n = 28,
  size = 2.6,
  t,
  rate = 6,
  position = [0, 0, 0],
}) => {
  const ref = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  const c = useMemo(() => new THREE.Color(), []);
  useLayoutEffect(() => {
    const m = ref.current;
    if (!m) return;
    const s = size / n;
    let k = 0;
    for (let i = 0; i < n; i++)
      for (let j = 0; j < n; j++) {
        const on = rand(i * 131 + j * 17 + Math.floor(t * rate + rand(i + j * 7) * 3)) > 0.5;
        tmp.position.set(-size / 2 + (i + 0.5) * s, on ? 0.04 : 0.02, -size / 2 + (j + 0.5) * s);
        tmp.scale.set(s * 0.8, on ? 0.08 : 0.04, s * 0.8);
        tmp.updateMatrix();
        m.setMatrixAt(k, tmp.matrix);
        c.set(on ? "#ffc21a" : "#2a3446");
        m.setColorAt(k, c);
        k++;
      }
    m.instanceMatrix.needsUpdate = true;
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
  });
  return (
    <group position={position}>
      <mesh position={[0, -0.02, 0]} receiveShadow>
        <boxGeometry args={[size + 0.1, 0.04, size + 0.1]} />
        <meshStandardMaterial color="#1a2130" metalness={0.6} roughness={0.3} />
      </mesh>
      <instancedMesh ref={ref} args={[undefined, undefined, n * n]} castShadow>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial roughness={0.35} metalness={0.3} emissive="#000000" />
      </instancedMesh>
    </group>
  );
};

/** Stylised MOSFET: source / gate / drain. on: 0..1, t for electron flow */
export const Transistor: React.FC<{ on: number; t: number }> = ({ on, t }) => (
  <group>
    {/* substrate */}
    <mesh position={[0, -0.4, 0]} castShadow receiveShadow geometry={useMemo(() => rbox(3.2, 0.8, 1.4, 0.06), [])}>
      <meshStandardMaterial color="#7d8fa8" roughness={0.6} />
    </mesh>
    {/* source / drain wells */}
    {[-1, 1].map((s) => (
      <group key={s} position={[s * 1.05, 0, 0]}>
        <mesh position={[0, -0.15, 0]}>
          <boxGeometry args={[0.8, 0.32, 1.41]} />
          <meshStandardMaterial color="#14b8a6" roughness={0.5} />
        </mesh>
        <mesh position={[0, 0.35, 0]} castShadow>
          <boxGeometry args={[0.3, 0.7, 0.4]} />
          <meshStandardMaterial color="#b7bec8" metalness={0.9} roughness={0.25} />
        </mesh>
      </group>
    ))}
    {/* gate oxide + gate */}
    <mesh position={[0, 0.03, 0]}>
      <boxGeometry args={[1.0, 0.06, 1.41]} />
      <meshStandardMaterial color="#e5e7eb" roughness={0.3} transparent opacity={0.8} />
    </mesh>
    <mesh position={[0, 0.3, 0]} castShadow>
      <boxGeometry args={[0.9, 0.45, 1.2]} />
      <meshStandardMaterial color="#ffc21a" emissive="#ff9a00" emissiveIntensity={on * 0.8} metalness={0.4} roughness={0.35} />
    </mesh>
    {/* channel glow */}
    <mesh position={[0, -0.05, 0]}>
      <boxGeometry args={[1.3, 0.06, 1.2]} />
      <meshBasicMaterial color="#38bdf8" transparent opacity={on * 0.7} toneMapped={false} />
    </mesh>
    {/* electrons */}
    {on > 0.05 &&
      new Array(18).fill(0).map((_, i) => {
        const u = (t * 0.8 + i / 18) % 1;
        return (
          <mesh key={i} position={[-1.3 + u * 2.6, -0.06, -0.5 + rand(i) * 1.0]}>
            <sphereGeometry args={[0.045, 10, 10]} />
            <meshBasicMaterial color="#bde9ff" toneMapped={false} transparent opacity={on} />
          </mesh>
        );
      })}
  </group>
);

export const PCB: React.FC<{ size?: number; position?: [number, number, number] }> = ({ size = 12, position = [0, 0, 0] }) => (
  <mesh position={position} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
    <planeGeometry args={[size, size]} />
    <meshStandardMaterial map={pcbTex()} roughness={0.45} metalness={0.3} />
  </mesh>
);

export const SandPile: React.FC<{ position?: [number, number, number]; scale?: number }> = ({ position = [0, 0, 0], scale = 1 }) => (
  <mesh position={position} scale={[scale, scale * 0.5, scale]} castShadow receiveShadow>
    <sphereGeometry args={[0.7, 40, 20, 0, Math.PI * 2, 0, Math.PI / 2]} />
    <meshStandardMaterial map={sandTex()} roughness={1} />
  </mesh>
);

/** silicon ingot along X */
export const Ingot: React.FC<{ position?: [number, number, number]; length?: number }> = ({ position = [0, 0, 0], length = 2 }) => (
  <group position={position}>
    <mesh rotation={[0, 0, Math.PI / 2]} castShadow>
      <cylinderGeometry args={[0.45, 0.45, length, 64]} />
      <meshStandardMaterial color="#5b6270" metalness={0.95} roughness={0.18} />
    </mesh>
    <mesh position={[length / 2 + 0.2, 0, 0]} rotation={[0, 0, -Math.PI / 2]} castShadow>
      <coneGeometry args={[0.45, 0.4, 64]} />
      <meshStandardMaterial color="#5b6270" metalness={0.95} roughness={0.18} />
    </mesh>
  </group>
);

export const Wafer: React.FC<{ position?: [number, number, number]; rotation?: [number, number, number]; r?: number; progress?: number }> = ({
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  r = 0.9,
  progress = 1,
}) => (
  <group position={position} rotation={rotation}>
    <mesh castShadow receiveShadow>
      <cylinderGeometry args={[r, r, 0.015, 96]} />
      <meshStandardMaterial color="#8d96a1" metalness={0.95} roughness={0.12} />
    </mesh>
    <mesh position={[0, 0.009, 0]} rotation={[-Math.PI / 2, 0, 0]}>
      <circleGeometry args={[r * 0.995, 96]} />
      <meshStandardMaterial map={waferTex(progress)} transparent metalness={0.8} roughness={0.15} />
    </mesh>
  </group>
);

const white = new THREE.MeshPhysicalMaterial({ color: "#dfe3e8", roughness: 0.38, clearcoat: 0.4 });
const grey = new THREE.MeshStandardMaterial({ color: "#8f97a3", metalness: 0.6, roughness: 0.35 });
const darkM = new THREE.MeshStandardMaterial({ color: "#2a2e35", metalness: 0.5, roughness: 0.45 });

/** Large lithography machine (bus-sized). Origin at floor center. */
export const EUVMachine: React.FC<{ glow?: number; open?: number }> = ({ glow = 0.6, open = 0 }) => {
  const g1 = useMemo(() => rbox(6.5, 2.6, 2.6, 0.12), []);
  const g2 = useMemo(() => rbox(2.2, 1.4, 2.4, 0.1), []);
  const g3 = useMemo(() => rbox(1.8, 3.4, 2.2, 0.12), []);
  return (
    <group>
      <mesh geometry={g1} material={white} position={[0, 1.3, 0]} castShadow receiveShadow />
      <mesh geometry={g3} material={white} position={[-3.6, 1.7, 0]} castShadow />
      <mesh geometry={g2} material={white} position={[1.2, 3.3, 0]} castShadow />
      {/* dark accent band */}
      <mesh position={[0, 2.2, 1.31]}>
        <boxGeometry args={[6.4, 0.35, 0.01]} />
        <meshStandardMaterial color="#3b4250" roughness={0.4} />
      </mesh>
      {/* panel seams & vents */}
      {new Array(7).fill(0).map((_, i) => (
        <mesh key={i} material={grey} position={[-3 + i, 1.3, 1.305]}>
          <boxGeometry args={[0.02, 2.3, 0.01]} />
        </mesh>
      ))}
      {new Array(10).fill(0).map((_, i) => (
        <mesh key={`v${i}`} material={darkM} position={[2.2, 0.5 + i * 0.08, 1.31]}>
          <boxGeometry args={[1.2, 0.025, 0.01]} />
        </mesh>
      ))}
      {/* window into the optics */}
      <mesh position={[-0.8, 1.6, 1.31 + open * 0.01]}>
        <planeGeometry args={[1.8, 1.1]} />
        <meshStandardMaterial color="#0b1020" emissive="#7c3aed" emissiveIntensity={glow} roughness={0.1} metalness={0.5} />
      </mesh>
      {/* yellow-light beam inside */}
      <mesh position={[-0.8, 1.6, 0.9]} rotation={[0, 0, 0.6]}>
        <cylinderGeometry args={[0.04, 0.12, 1.8, 16]} />
        <meshBasicMaterial color="#c084fc" toneMapped={false} transparent opacity={glow} />
      </mesh>
      {/* pipes */}
      {[0.6, 0.9, 1.2].map((y, i) => (
        <mesh key={y} position={[0, 2.75 + i * 0.12, -1.0 + i * 0.3]} rotation={[0, 0, Math.PI / 2]} material={i === 1 ? darkM : grey}>
          <cylinderGeometry args={[0.07, 0.07, 6.2, 16]} />
        </mesh>
      ))}
      {/* status screen */}
      <mesh position={[-3.6, 2.2, 1.11]}>
        <planeGeometry args={[0.9, 0.6]} />
        <meshBasicMaterial color="#0ea5e9" toneMapped={false} />
      </mesh>
      {/* warning stripe */}
      <mesh position={[0, 0.05, 1.32]}>
        <boxGeometry args={[6.5, 0.1, 0.01]} />
        <meshStandardMaterial color="#ffc21a" />
      </mesh>
    </group>
  );
};

/** Cleanroom technician in white bunny suit */
export const BunnySuit: React.FC<{ position?: [number, number, number]; yaw?: number }> = ({ position = [0, 0, 0], yaw = 0 }) => (
  <group position={position} rotation={[0, yaw, 0]}>
    {[-1, 1].map((s) => (
      <mesh key={s} position={[0, 0.45, s * 0.11]} material={white} castShadow>
        <capsuleGeometry args={[0.08, 0.75, 6, 16]} />
      </mesh>
    ))}
    <mesh position={[0, 1.25, 0]} material={white} castShadow>
      <capsuleGeometry args={[0.21, 0.45, 8, 20]} />
    </mesh>
    <mesh position={[0, 1.72, 0]} material={white} castShadow>
      <sphereGeometry args={[0.16, 24, 24]} />
    </mesh>
    <mesh position={[0.11, 1.73, 0]}>
      <boxGeometry args={[0.08, 0.08, 0.2]} />
      <meshPhysicalMaterial color="#0f172a" roughness={0.1} clearcoat={1} />
    </mesh>
    {[-1, 1].map((s) => (
      <mesh key={`a${s}`} position={[0.1, 1.2, s * 0.27]} rotation={[0, 0, 0.5]} material={white} castShadow>
        <capsuleGeometry args={[0.06, 0.5, 6, 12]} />
      </mesh>
    ))}
  </group>
);

/** Semiconductor fab building; build 0..1 grows it from the ground */
export const FabBuilding: React.FC<{ position: [number, number, number]; build?: number; color?: string }> = ({
  position,
  build = 1,
  color = "#e6e9ee",
}) => {
  const h = 2.2 * build;
  return (
    <group position={position}>
      {build > 0.01 && (
        <>
          <mesh position={[0, h / 2, 0]} castShadow receiveShadow>
            <boxGeometry args={[4, h, 2.6]} />
            <meshStandardMaterial color={color} roughness={0.6} />
          </mesh>
          <mesh position={[0, h * 0.62, 1.31]}>
            <boxGeometry args={[3.6, 0.12, 0.01]} />
            <meshStandardMaterial color="#2f7bff" />
          </mesh>
        </>
      )}
      {build > 0.95 &&
        [-1.2, 0, 1.2].map((x) => (
          <group key={x} position={[x, h, 0]}>
            <mesh position={[0, 0.2, 0]} castShadow>
              <boxGeometry args={[0.7, 0.4, 0.8]} />
              <meshStandardMaterial color="#9aa3ad" metalness={0.5} roughness={0.4} />
            </mesh>
            <mesh position={[0, 0.42, 0]} rotation={[Math.PI / 2, 0, 0]}>
              <cylinderGeometry args={[0.25, 0.25, 0.04, 20]} />
              <meshStandardMaterial color="#3b4250" />
            </mesh>
          </group>
        ))}
      {build < 0.99 && (
        <group position={[2.6, 0, 0]}>
          <mesh position={[0, 2, 0]}>
            <boxGeometry args={[0.15, 4, 0.15]} />
            <meshStandardMaterial color="#ffc21a" metalness={0.4} />
          </mesh>
          <mesh position={[-1.2, 4, 0]}>
            <boxGeometry args={[3, 0.12, 0.12]} />
            <meshStandardMaterial color="#ffc21a" metalness={0.4} />
          </mesh>
          <mesh position={[-2.4, 3.2, 0]}>
            <cylinderGeometry args={[0.01, 0.01, 1.6, 6]} />
            <meshStandardMaterial color="#222" />
          </mesh>
        </group>
      )}
    </group>
  );
};

/* ---------- consumer devices ---------- */
export const Phone: React.FC<{ position?: [number, number, number]; rotation?: [number, number, number] }> = ({ position = [0, 0, 0], rotation = [0, 0, 0] }) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={useMemo(() => rbox(0.75, 1.55, 0.08, 0.035), [])} castShadow>
      <meshPhysicalMaterial color="#1f2329" metalness={0.6} roughness={0.25} clearcoat={1} />
    </mesh>
    <mesh position={[0, 0, 0.041]}>
      <planeGeometry args={[0.68, 1.46]} />
      <meshStandardMaterial color="#0b1730" emissive="#2f7bff" emissiveIntensity={0.35} roughness={0.1} />
    </mesh>
  </group>
);

export const Laptop: React.FC<{ position?: [number, number, number]; rotY?: number }> = ({ position = [0, 0, 0], rotY = 0 }) => (
  <group position={position} rotation={[0, rotY, 0]}>
    <mesh geometry={useMemo(() => rbox(1.6, 0.06, 1.1, 0.02), [])} position={[0, 0.03, 0]} castShadow>
      <meshStandardMaterial color="#b7bec8" metalness={0.85} roughness={0.3} />
    </mesh>
    <group position={[0, 0.06, -0.55]} rotation={[-0.25, 0, 0]}>
      <mesh geometry={useMemo(() => rbox(1.6, 1.0, 0.04, 0.02), [])} position={[0, 0.5, 0]} castShadow>
        <meshStandardMaterial color="#b7bec8" metalness={0.85} roughness={0.3} />
      </mesh>
      <mesh position={[0, 0.5, 0.022]}>
        <planeGeometry args={[1.48, 0.88]} />
        <meshStandardMaterial color="#0b1730" emissive="#14b8a6" emissiveIntensity={0.35} />
      </mesh>
    </group>
  </group>
);

export const Washer: React.FC<{ position?: [number, number, number]; rotY?: number }> = ({ position = [0, 0, 0], rotY = 0 }) => (
  <group position={position} rotation={[0, rotY, 0]}>
    <mesh geometry={useMemo(() => rbox(1.2, 1.5, 1.1, 0.06), [])} position={[0, 0.75, 0]} castShadow receiveShadow>
      <meshStandardMaterial color="#f4f5f7" roughness={0.4} />
    </mesh>
    <mesh position={[0, 0.7, 0.56]} rotation={[Math.PI / 2, 0, 0]}>
      <cylinderGeometry args={[0.38, 0.38, 0.04, 40]} />
      <meshPhysicalMaterial color="#1e293b" roughness={0.05} clearcoat={1} transparent opacity={0.85} />
    </mesh>
    <mesh position={[0, 0.7, 0.56]} rotation={[Math.PI / 2, 0, 0]}>
      <torusGeometry args={[0.39, 0.04, 12, 40]} />
      <meshStandardMaterial color="#9aa3ad" metalness={0.8} roughness={0.3} />
    </mesh>
    <mesh position={[0.3, 1.36, 0.555]}>
      <planeGeometry args={[0.4, 0.12]} />
      <meshBasicMaterial color="#22d3ee" toneMapped={false} />
    </mesh>
  </group>
);

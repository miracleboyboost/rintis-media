import React, { useMemo } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { Realism } from "./Factory";
import { rand } from "../theme";

const rbox = (w: number, h: number, d: number, r = 0.02) => new RoundedBoxGeometry(w, h, d, 4, r);
const canvasTex = (w: number, h: number, draw: (c: CanvasRenderingContext2D) => void) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
};
const cache: Record<string, THREE.Texture> = {};
const once = (k: string, f: () => THREE.Texture) => (cache[k] ??= f());

/* ---------------- lighting: soft, controlled (no blown highlights) ---------------- */
export const SoftDark: React.FC<{ accent?: string }> = ({ accent = "#7c9cff" }) => (
  <>
    <Realism bg="#0b1020" exposure={0.95} envIntensity={0.45} fogNear={14} fogFar={45} />
    <hemisphereLight args={["#8fa6d8", "#0a0c12", 0.45]} />
    <directionalLight
      position={[3, 7, 5]}
      intensity={1.5}
      castShadow
      shadow-mapSize-width={2048}
      shadow-mapSize-height={2048}
      shadow-camera-left={-6}
      shadow-camera-right={6}
      shadow-camera-top={6}
      shadow-camera-bottom={-6}
      shadow-radius={6}
    />
    <spotLight position={[-5, 4, -4]} angle={0.7} penumbra={1} intensity={14} color={accent} />
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[80, 80]} />
      <meshStandardMaterial color="#121827" roughness={0.75} metalness={0.15} />
    </mesh>
  </>
);

export const SoftLight: React.FC<{ bg?: string; floor?: string }> = ({ bg = "#cfd6df", floor = "#c4cbd5" }) => (
  <>
    <Realism bg={bg} exposure={0.88} envIntensity={0.6} fogNear={16} fogFar={60} />
    <hemisphereLight args={["#ffffff", "#8d939c", 0.5]} />
    <directionalLight
      position={[4, 8, 5]}
      intensity={1.8}
      castShadow
      shadow-mapSize-width={2048}
      shadow-mapSize-height={2048}
      shadow-camera-left={-7}
      shadow-camera-right={7}
      shadow-camera-top={7}
      shadow-camera-bottom={-7}
    />
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[80, 80]} />
      <meshStandardMaterial color={floor} roughness={0.7} />
    </mesh>
  </>
);

/* ---------------- dilution refrigerator ("golden chandelier") ---------------- */
const goldMat = new THREE.MeshStandardMaterial({ color: "#c8952e", metalness: 1, roughness: 0.32 });
const copperMat = new THREE.MeshStandardMaterial({ color: "#b8693a", metalness: 1, roughness: 0.35 });
const steelMat = new THREE.MeshStandardMaterial({ color: "#aab2bd", metalness: 0.9, roughness: 0.3 });
const cableMats = ["#3b82f6", "#9aa3ad", "#c8952e"].map((c) => new THREE.MeshStandardMaterial({ color: c, metalness: 0.7, roughness: 0.35 }));

/** Origin at the bottom (chip). Total height ~3.2 */
export const Chandelier: React.FC<{ glow?: number; spin?: number; shell?: number }> = ({ glow = 0.5, spin = 0, shell = 0 }) => {
  const stages = [
    { y: 3.0, r: 0.75 },
    { y: 2.35, r: 0.66 },
    { y: 1.75, r: 0.56 },
    { y: 1.2, r: 0.46 },
    { y: 0.7, r: 0.36 },
  ];
  const cables = useMemo(() => {
    const arr: THREE.TubeGeometry[] = [];
    for (let k = 0; k < 14; k++) {
      const a0 = (k / 14) * Math.PI * 2;
      const pts: THREE.Vector3[] = [];
      for (let i = 0; i <= 24; i++) {
        const u = i / 24;
        const y = 3.0 - u * 2.55;
        const r = 0.7 - u * 0.42 + Math.sin(u * 9 + k) * 0.015;
        const a = a0 + u * 1.2;
        pts.push(new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r));
      }
      arr.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 64, 0.012, 6, false));
    }
    return arr;
  }, []);
  return (
    <group rotation={[0, spin, 0]}>
      {stages.map((s, i) => (
        <group key={i} position={[0, s.y, 0]}>
          <mesh material={i % 2 ? copperMat : goldMat} castShadow receiveShadow>
            <cylinderGeometry args={[s.r, s.r, 0.07, 64]} />
          </mesh>
          {new Array(8).fill(0).map((_, j) => {
            const a = (j / 8) * Math.PI * 2;
            return (
              <mesh key={j} material={goldMat} position={[Math.cos(a) * s.r * 0.97, 0.045, Math.sin(a) * s.r * 0.97]}>
                <cylinderGeometry args={[0.018, 0.018, 0.03, 8]} />
              </mesh>
            );
          })}
          {/* support rods to next stage */}
          {i < stages.length - 1 &&
            [0, 1, 2, 3].map((j) => {
              const a = (j / 4) * Math.PI * 2 + 0.4;
              const rr = stages[i + 1].r * 0.8;
              const h = s.y - stages[i + 1].y;
              return (
                <mesh key={`r${j}`} material={steelMat} position={[Math.cos(a) * rr, -h / 2, Math.sin(a) * rr]} castShadow>
                  <cylinderGeometry args={[0.02, 0.02, h, 10]} />
                </mesh>
              );
            })}
          {/* heat-exchanger coil */}
          {i === 2 && (
            <mesh material={copperMat} position={[0, -0.25, 0]} rotation={[Math.PI / 2, 0, 0]}>
              <torusGeometry args={[0.22, 0.03, 12, 40]} />
            </mesh>
          )}
        </group>
      ))}
      {cables.map((g, k) => (
        <mesh key={k} geometry={g} material={cableMats[k % 3]} castShadow />
      ))}
      {/* cold finger + chip at the bottom */}
      <mesh material={goldMat} position={[0, 0.42, 0]} castShadow>
        <cylinderGeometry args={[0.12, 0.16, 0.5, 32]} />
      </mesh>
      <mesh material={goldMat} position={[0, 0.14, 0]} castShadow>
        <boxGeometry args={[0.36, 0.08, 0.36]} />
      </mesh>
      <mesh position={[0, 0.095, 0]}>
        <boxGeometry args={[0.2, 0.02, 0.2]} />
        <meshStandardMaterial color="#1b2340" emissive="#60a5fa" emissiveIntensity={glow} roughness={0.3} />
      </mesh>
      {/* outer vacuum can (optional) */}
      {shell > 0.01 && (
        <mesh position={[0, 1.6, 0]}>
          <cylinderGeometry args={[0.95, 0.95, 3.4, 64, 1, true]} />
          <meshPhysicalMaterial color="#d7dde5" metalness={0.9} roughness={0.25} transparent opacity={shell} side={THREE.DoubleSide} depthWrite={false} />
        </mesh>
      )}
    </group>
  );
};

/* ---------------- coin (bit) ---------------- */
const coinFace = (txt: string, sub: string) =>
  canvasTex(512, 512, (ctx) => {
    const g = ctx.createRadialGradient(256, 220, 40, 256, 256, 256);
    g.addColorStop(0, "#f3d27a");
    g.addColorStop(1, "#b9892e");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(256, 256, 256, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "rgba(90,60,10,0.6)";
    ctx.lineWidth = 14;
    ctx.beginPath();
    ctx.arc(256, 256, 220, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = "#6b4a10";
    ctx.font = "bold 260px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(txt, 256, 240);
    ctx.font = "bold 44px sans-serif";
    ctx.fillText(sub, 256, 420);
  });

export const Coin: React.FC<{ position?: [number, number, number]; rotation?: [number, number, number]; r?: number }> = ({
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  r = 0.5,
}) => {
  const a = useMemo(() => once("c1", () => coinFace("1", "ANGKA")), []);
  const b = useMemo(() => once("c0", () => coinFace("0", "GAMBAR")), []);
  return (
    <group position={position} rotation={rotation}>
      <mesh castShadow>
        <cylinderGeometry args={[r, r, r * 0.12, 64]} />
        <meshStandardMaterial color="#c99a3a" metalness={0.9} roughness={0.35} />
      </mesh>
      <mesh position={[0, r * 0.061, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[r * 0.98, 64]} />
        <meshStandardMaterial map={a} metalness={0.7} roughness={0.35} />
      </mesh>
      <mesh position={[0, -r * 0.061, 0]} rotation={[Math.PI / 2, 0, Math.PI]}>
        <circleGeometry args={[r * 0.98, 64]} />
        <meshStandardMaterial map={b} metalness={0.7} roughness={0.35} />
      </mesh>
    </group>
  );
};

/* ---------------- Bloch sphere ---------------- */
export const Bloch: React.FC<{ position?: [number, number, number]; theta: number; phi: number; r?: number; color?: string; glow?: number }> = ({
  position = [0, 0, 0],
  theta,
  phi,
  r = 0.8,
  color = "#ffc21a",
  glow = 1,
}) => {
  const dir = new THREE.Vector3(Math.sin(theta) * Math.cos(phi), Math.cos(theta), Math.sin(theta) * Math.sin(phi));
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
  return (
    <group position={position}>
      <mesh>
        <sphereGeometry args={[r, 48, 32]} />
        <meshPhysicalMaterial color="#9fb6ff" transparent opacity={0.16} roughness={0.1} depthWrite={false} />
      </mesh>
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[r, 0.006, 8, 96]} />
        <meshBasicMaterial color="#c7d2fe" transparent opacity={0.7} />
      </mesh>
      <mesh>
        <torusGeometry args={[r, 0.004, 8, 96]} />
        <meshBasicMaterial color="#c7d2fe" transparent opacity={0.35} />
      </mesh>
      <mesh>
        <cylinderGeometry args={[0.006, 0.006, r * 2.3, 8]} />
        <meshBasicMaterial color="#e5e7eb" transparent opacity={0.6} />
      </mesh>
      <group quaternion={q}>
        <mesh position={[0, r * 0.45, 0]}>
          <cylinderGeometry args={[0.025, 0.025, r * 0.9, 16]} />
          <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.4 * glow} />
        </mesh>
        <mesh position={[0, r * 0.95, 0]}>
          <coneGeometry args={[0.065, 0.15, 20]} />
          <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.4 * glow} />
        </mesh>
      </group>
      {[1, -1].map((s) => (
        <mesh key={s} position={[0, s * r, 0]}>
          <sphereGeometry args={[0.03, 12, 12]} />
          <meshBasicMaterial color="#ffffff" />
        </mesh>
      ))}
    </group>
  );
};

/* ---------------- quantum processor chip ---------------- */
export const QChip: React.FC<{ position?: [number, number, number]; rotation?: [number, number, number]; n?: number; active?: number; t?: number; scale?: number }> = ({
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  n = 7,
  active = 1,
  t = 0,
  scale = 1,
}) => {
  const tex = useMemo(
    () =>
      once("qchip", () =>
        canvasTex(1024, 1024, (ctx) => {
          ctx.fillStyle = "#c9ced6";
          ctx.fillRect(0, 0, 1024, 1024);
          ctx.strokeStyle = "#8a6a2a";
          ctx.lineWidth = 6;
          for (let i = 0; i < 40; i++) {
            const y = 40 + i * 24;
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.bezierCurveTo(200, y + 30, 300, y - 30, 512, 512);
            ctx.stroke();
          }
          ctx.fillStyle = "#e8ebef";
          ctx.fillRect(212, 212, 600, 600);
        }),
      ),
    [],
  );
  const cell = 1.0 / n;
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh castShadow receiveShadow geometry={useMemo(() => rbox(1.8, 0.06, 1.8, 0.02), [])}>
        <meshStandardMaterial color="#b98a3a" metalness={0.9} roughness={0.3} />
      </mesh>
      <mesh position={[0, 0.032, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.7, 1.7]} />
        <meshStandardMaterial map={tex} metalness={0.6} roughness={0.35} />
      </mesh>
      {new Array(n).fill(0).map((_, i) =>
        new Array(n).fill(0).map((__, j) => {
          const on = active > 0 && rand(i * 31 + j * 7 + Math.floor(t * 4)) > 0.4;
          return (
            <group key={`${i}${j}`} position={[-0.5 + (i + 0.5) * cell, 0.04, -0.5 + (j + 0.5) * cell]}>
              <mesh>
                <boxGeometry args={[cell * 0.55, 0.012, cell * 0.14]} />
                <meshStandardMaterial color={on ? "#60a5fa" : "#5b6270"} emissive="#3b82f6" emissiveIntensity={on ? 0.6 * active : 0} metalness={0.6} roughness={0.3} />
              </mesh>
              <mesh>
                <boxGeometry args={[cell * 0.14, 0.012, cell * 0.55]} />
                <meshStandardMaterial color={on ? "#60a5fa" : "#5b6270"} emissive="#3b82f6" emissiveIntensity={on ? 0.6 * active : 0} metalness={0.6} roughness={0.3} />
              </mesh>
            </group>
          );
        }),
      )}
    </group>
  );
};

/* ---------------- supercomputer server row ---------------- */
export const ServerRow: React.FC<{ position?: [number, number, number]; count?: number; t?: number; rotY?: number }> = ({
  position = [0, 0, 0],
  count = 6,
  t = 0,
  rotY = 0,
}) => (
  <group position={position} rotation={[0, rotY, 0]}>
    {new Array(count).fill(0).map((_, i) => (
      <group key={i} position={[(i - (count - 1) / 2) * 0.72, 0, 0]}>
        <mesh position={[0, 1.0, 0]} castShadow receiveShadow geometry={useMemo(() => rbox(0.68, 2.0, 1.0, 0.03), [])}>
          <meshStandardMaterial color="#1d222b" metalness={0.5} roughness={0.45} />
        </mesh>
        {new Array(14).fill(0).map((__, k) => (
          <mesh key={k} position={[-0.2 + (k % 2) * 0.4, 0.25 + Math.floor(k / 2) * 0.24, 0.505]}>
            <boxGeometry args={[0.06, 0.03, 0.01]} />
            <meshBasicMaterial color={rand(i * 20 + k + Math.floor(t * 6)) > 0.45 ? "#22c55e" : "#0f3d22"} toneMapped={false} />
          </mesh>
        ))}
        <mesh position={[0, 1.0, 0.506]}>
          <planeGeometry args={[0.6, 1.9]} />
          <meshStandardMaterial color="#2b313b" metalness={0.6} roughness={0.35} transparent opacity={0.35} />
        </mesh>
      </group>
    ))}
  </group>
);

/* ---------------- molecule / battery / padlock ---------------- */
export const Molecule: React.FC<{ position?: [number, number, number]; spin?: number; scale?: number }> = ({ position = [0, 0, 0], spin = 0, scale = 1 }) => {
  const atoms = useMemo(
    () =>
      new Array(9).fill(0).map((_, i) => {
        const a = (i / 6) * Math.PI * 2;
        return i < 6
          ? { p: new THREE.Vector3(Math.cos(a) * 0.5, Math.sin(a) * 0.5, 0), c: "#4b5563", r: 0.12 }
          : { p: new THREE.Vector3(Math.cos(i) * 0.9, Math.sin(i * 1.7) * 0.6, (i - 7) * 0.4), c: i === 7 ? "#ef4444" : "#60a5fa", r: 0.14 };
      }),
    [],
  );
  return (
    <group position={position} rotation={[0.4, spin, 0.2]} scale={scale}>
      {atoms.map((a, i) => (
        <mesh key={i} position={a.p} castShadow>
          <sphereGeometry args={[a.r, 32, 32]} />
          <meshStandardMaterial color={a.c} roughness={0.35} metalness={0.1} />
        </mesh>
      ))}
      {atoms.map((a, i) => {
        const b = i < 6 ? atoms[(i + 1) % 6].p : atoms[i - 6].p;
        const mid = a.p.clone().add(b).multiplyScalar(0.5);
        const d = b.clone().sub(a.p);
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
        return (
          <mesh key={`b${i}`} position={mid} quaternion={q}>
            <cylinderGeometry args={[0.035, 0.035, d.length(), 10]} />
            <meshStandardMaterial color="#d1d5db" roughness={0.4} />
          </mesh>
        );
      })}
    </group>
  );
};

export const Battery: React.FC<{ position?: [number, number, number]; level?: number; scale?: number }> = ({ position = [0, 0, 0], level = 0.7, scale = 1 }) => (
  <group position={position} scale={scale}>
    <mesh castShadow geometry={useMemo(() => rbox(0.6, 1.1, 0.6, 0.08), [])}>
      <meshPhysicalMaterial color="#e5e7eb" transparent opacity={0.35} roughness={0.15} />
    </mesh>
    <mesh position={[0, -0.5 + (1.0 * level) / 2, 0]}>
      <boxGeometry args={[0.5, 1.0 * level, 0.5]} />
      <meshStandardMaterial color="#22c55e" emissive="#16a34a" emissiveIntensity={0.35} />
    </mesh>
    <mesh position={[0, 0.62, 0]}>
      <cylinderGeometry args={[0.1, 0.1, 0.12, 20]} />
      <meshStandardMaterial color="#9aa3ad" metalness={0.9} roughness={0.3} />
    </mesh>
  </group>
);

export const Padlock: React.FC<{ position?: [number, number, number]; open?: number; crack?: number; scale?: number }> = ({
  position = [0, 0, 0],
  open = 0,
  crack = 0,
  scale = 1,
}) => (
  <group position={position} scale={scale}>
    <mesh castShadow geometry={useMemo(() => rbox(1.0, 0.8, 0.35, 0.08), [])}>
      <meshStandardMaterial color={crack > 0.5 ? "#9ca3af" : "#c8952e"} metalness={0.9} roughness={0.3} />
    </mesh>
    <mesh position={[0, -0.05, 0.18]}>
      <cylinderGeometry args={[0.07, 0.07, 0.02, 20]} />
      <meshStandardMaterial color="#1f2937" />
    </mesh>
    <group position={[0.25, 0.4 + open * 0.25, 0]} rotation={[0, open * 0.9, 0]}>
      <mesh position={[-0.25, 0.25, 0]} castShadow>
        <torusGeometry args={[0.25, 0.06, 16, 40, Math.PI]} />
        <meshStandardMaterial color="#aab2bd" metalness={0.95} roughness={0.25} />
      </mesh>
      <mesh position={[0, 0.1, 0]}>
        <cylinderGeometry args={[0.06, 0.06, 0.3, 16]} />
        <meshStandardMaterial color="#aab2bd" metalness={0.95} roughness={0.25} />
      </mesh>
    </group>
    <mesh position={[-0.5, 0.1, 0]}>
      <cylinderGeometry args={[0.06, 0.06, 0.6, 16]} />
      <meshStandardMaterial color="#aab2bd" metalness={0.95} roughness={0.25} />
    </mesh>
    {crack > 0.01 &&
      new Array(6).fill(0).map((_, i) => (
        <mesh key={i} position={[(rand(i) - 0.5) * 0.8, (rand(i + 3) - 0.5) * 0.6, 0.18]} rotation={[0, 0, rand(i + 5) * 3]}>
          <boxGeometry args={[0.35 * crack, 0.015, 0.01]} />
          <meshBasicMaterial color="#111827" />
        </mesh>
      ))}
  </group>
);

import React, { useMemo } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { rand } from "../theme";

const steel = new THREE.MeshStandardMaterial({ color: "#5d6673", metalness: 0.7, roughness: 0.45 });
const rackBlue = new THREE.MeshStandardMaterial({ color: "#1f4e8c", metalness: 0.5, roughness: 0.45 });
const rackOrange = new THREE.MeshStandardMaterial({ color: "#e8701a", metalness: 0.4, roughness: 0.5 });
const wood = new THREE.MeshStandardMaterial({ color: "#a7825a", roughness: 0.9 });
const cardboard = new THREE.MeshStandardMaterial({ color: "#b98a55", roughness: 0.92 });
const wrap = new THREE.MeshPhysicalMaterial({ color: "#d9e2ea", roughness: 0.25, transparent: true, opacity: 0.55, clearcoat: 1 });
const greyPaint = new THREE.MeshStandardMaterial({ color: "#c7cbd1", metalness: 0.3, roughness: 0.5 });
const darkPaint = new THREE.MeshStandardMaterial({ color: "#2a2e35", metalness: 0.4, roughness: 0.5 });
const tire = new THREE.MeshStandardMaterial({ color: "#121316", roughness: 0.85 });

export const Pallet: React.FC<{ position: [number, number, number]; rotY?: number; load?: number; seed?: number }> = ({
  position,
  rotY = 0,
  load = 1,
  seed = 1,
}) => (
  <group position={position} rotation={[0, rotY, 0]}>
    {[-0.45, 0, 0.45].map((z) => (
      <mesh key={z} material={wood} position={[0, 0.05, z]} castShadow receiveShadow>
        <boxGeometry args={[1.2, 0.1, 0.12]} />
      </mesh>
    ))}
    {[-0.5, -0.25, 0, 0.25, 0.5].map((x) => (
      <mesh key={x} material={wood} position={[x, 0.12, 0]} castShadow receiveShadow>
        <boxGeometry args={[0.14, 0.03, 1.0]} />
      </mesh>
    ))}
    {load > 0 &&
      new Array(load * 2).fill(0).map((_, i) => {
        const lx = (i % 2) * 0.55 - 0.27;
        const ly = 0.14 + Math.floor(i / 2) * 0.36 + 0.18;
        return (
          <mesh key={i} material={cardboard} position={[lx, ly, 0]} rotation={[0, rand(seed + i) * 0.06, 0]} castShadow receiveShadow>
            <boxGeometry args={[0.52, 0.34, 0.95]} />
          </mesh>
        );
      })}
    {load > 1 && (
      <mesh material={wrap} position={[0, 0.14 + load * 0.18, 0]}>
        <boxGeometry args={[1.14, load * 0.37, 1.0]} />
      </mesh>
    )}
  </group>
);

export const Rack: React.FC<{ position: [number, number, number]; rotY?: number; bays?: number; levels?: number; seed?: number }> = ({
  position,
  rotY = 0,
  bays = 3,
  levels = 3,
  seed = 3,
}) => {
  const bw = 2.7;
  const lh = 1.6;
  return (
    <group position={position} rotation={[0, rotY, 0]}>
      {new Array(bays + 1).fill(0).map((_, i) =>
        [-0.5, 0.5].map((z) => (
          <mesh key={`${i}${z}`} material={rackBlue} position={[i * bw - (bays * bw) / 2, (levels * lh) / 2 + 0.2, z]} castShadow>
            <boxGeometry args={[0.09, levels * lh + 0.4, 0.09]} />
          </mesh>
        )),
      )}
      {new Array(levels).fill(0).map((_, l) =>
        [-0.5, 0.5].map((z) => (
          <mesh key={`b${l}${z}`} material={rackOrange} position={[0, 0.25 + l * lh, z]} castShadow>
            <boxGeometry args={[bays * bw, 0.12, 0.06]} />
          </mesh>
        )),
      )}
      {new Array(levels).fill(0).map((_, l) =>
        new Array(bays).fill(0).map((__, b) =>
          rand(seed + l * 7 + b) > 0.2 ? (
            <Pallet
              key={`p${l}${b}`}
              position={[b * bw - ((bays - 1) * bw) / 2 + (rand(seed + b) - 0.5) * 0.3, 0.31 + l * lh, 0]}
              rotY={Math.PI / 2}
              load={1 + Math.floor(rand(seed + l + b * 3) * 2)}
              seed={seed + l * 3 + b}
            />
          ) : null,
        ),
      )}
    </group>
  );
};

export const Forklift: React.FC<{ position: [number, number, number]; rotY?: number; fork?: number }> = ({ position, rotY = 0, fork = 0.15 }) => {
  const body = useMemo(() => new RoundedBoxGeometry(1.5, 0.7, 1.05, 4, 0.12), []);
  return (
    <group position={position} rotation={[0, rotY, 0]}>
      <mesh geometry={body} position={[0, 0.6, 0]} castShadow receiveShadow>
        <meshPhysicalMaterial color="#f2a900" roughness={0.35} clearcoat={0.6} />
      </mesh>
      <mesh material={darkPaint} position={[-0.55, 0.75, 0]} castShadow>
        <boxGeometry args={[0.45, 0.6, 1.0]} />
      </mesh>
      {/* overhead guard */}
      {[-1, 1].map((s) =>
        [-0.15, 0.45].map((x) => (
          <mesh key={`${s}${x}`} material={darkPaint} position={[x, 1.55, s * 0.45]} castShadow>
            <boxGeometry args={[0.05, 1.2, 0.05]} />
          </mesh>
        )),
      )}
      <mesh material={darkPaint} position={[0.15, 2.15, 0]} castShadow>
        <boxGeometry args={[0.75, 0.05, 0.95]} />
      </mesh>
      <mesh material={darkPaint} position={[0.05, 1.05, 0]}>
        <boxGeometry args={[0.4, 0.12, 0.5]} />
      </mesh>
      {/* mast + forks */}
      {[-0.3, 0.3].map((z) => (
        <mesh key={z} material={steel} position={[0.82, 1.15, z]} castShadow>
          <boxGeometry args={[0.08, 2.1, 0.08]} />
        </mesh>
      ))}
      {[-0.22, 0.22].map((z) => (
        <mesh key={`f${z}`} material={steel} position={[1.25, fork, z]} castShadow>
          <boxGeometry args={[0.9, 0.04, 0.1]} />
        </mesh>
      ))}
      {[
        [0.5, 0.48],
        [-0.5, 0.48],
        [0.5, -0.48],
        [-0.5, -0.48],
      ].map(([x, z]) => (
        <mesh key={`${x}${z}`} material={tire} position={[x, 0.24, z]} rotation={[Math.PI / 2, 0, 0]} castShadow>
          <cylinderGeometry args={[0.24, 0.24, 0.18, 24]} />
        </mesh>
      ))}
      <mesh position={[0.15, 2.22, 0]}>
        <cylinderGeometry args={[0.05, 0.05, 0.08, 12]} />
        <meshBasicMaterial color="#ff8a00" toneMapped={false} />
      </mesh>
    </group>
  );
};

const screenTex = (() => {
  let t: THREE.Texture | null = null;
  return () => {
    if (t) return t;
    const c = document.createElement("canvas");
    c.width = 256;
    c.height = 160;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#0b1a2e";
    ctx.fillRect(0, 0, 256, 160);
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 4;
    ctx.beginPath();
    for (let x = 0; x <= 256; x += 8) ctx.lineTo(x, 100 - Math.sin(x / 20) * 30 - rand(x) * 10);
    ctx.stroke();
    ctx.fillStyle = "#22c55e";
    ctx.fillRect(14, 14, 70, 16);
    ctx.fillStyle = "#e5e7eb";
    ctx.fillRect(100, 14, 140, 8);
    ctx.fillRect(100, 28, 90, 8);
    t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };
})();

/** Control cabinet with HMI screen + stack light */
export const Cabinet: React.FC<{ position: [number, number, number]; rotY?: number; status?: "green" | "yellow" | "red" }> = ({
  position,
  rotY = 0,
  status = "green",
}) => (
  <group position={position} rotation={[0, rotY, 0]}>
    <mesh material={greyPaint} position={[0, 1, 0]} castShadow receiveShadow>
      <boxGeometry args={[0.9, 2, 0.5]} />
    </mesh>
    <mesh material={darkPaint} position={[0, 1.02, 0.252]}>
      <boxGeometry args={[0.02, 1.9, 0.005]} />
    </mesh>
    <mesh position={[0, 1.35, 0.256]}>
      <planeGeometry args={[0.5, 0.32]} />
      <meshBasicMaterial map={screenTex()} toneMapped={false} />
    </mesh>
    {[-0.2, 0, 0.2].map((x, i) => (
      <mesh key={x} position={[x, 1.0, 0.262]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.035, 0.035, 0.03, 16]} />
        <meshStandardMaterial color={["#16a34a", "#dc2626", "#facc15"][i]} roughness={0.4} />
      </mesh>
    ))}
    {(["red", "yellow", "green"] as const).map((c, i) => (
      <mesh key={c} position={[0.32, 2.12 + (2 - i) * 0.09, 0]}>
        <cylinderGeometry args={[0.045, 0.045, 0.08, 16]} />
        {c === status ? (
          <meshBasicMaterial color={{ red: "#ff3b3b", yellow: "#ffcc00", green: "#22ff66" }[c]} toneMapped={false} />
        ) : (
          <meshStandardMaterial color={{ red: "#5a1a1a", yellow: "#5a4a10", green: "#174a26" }[c]} roughness={0.4} transparent opacity={0.9} />
        )}
      </mesh>
    ))}
    <mesh material={darkPaint} position={[0.32, 2.03, 0]}>
      <cylinderGeometry args={[0.02, 0.02, 0.06, 8]} />
    </mesh>
  </group>
);

/** Hanging high-bay lamp */
export const HighBay: React.FC<{ position: [number, number, number]; on?: number }> = ({ position, on = 1 }) => (
  <group position={position}>
    <mesh material={steel} position={[0, 0.6, 0]}>
      <cylinderGeometry args={[0.01, 0.01, 1.2, 6]} />
    </mesh>
    <mesh material={greyPaint}>
      <cylinderGeometry args={[0.12, 0.38, 0.28, 24, 1, true]} />
    </mesh>
    <mesh position={[0, -0.13, 0]} rotation={[Math.PI / 2, 0, 0]}>
      <circleGeometry args={[0.36, 24]} />
      <meshBasicMaterial color={on > 0.1 ? "#fff8e8" : "#1d2028"} toneMapped={on > 0.1 ? false : true} side={THREE.DoubleSide} />
    </mesh>
  </group>
);

const signTexCache: Record<string, THREE.Texture> = {};
const signTex = (text: string, bg: string, fg: string) =>
  (signTexCache[text + bg] ??= (() => {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 192;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 512, 192);
    ctx.strokeStyle = fg;
    ctx.lineWidth = 12;
    ctx.strokeRect(10, 10, 492, 172);
    ctx.fillStyle = fg;
    ctx.font = "bold 64px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, 256, 98);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  })());

export const Sign: React.FC<{ position: [number, number, number]; rotY?: number; text: string; bg?: string; fg?: string; w?: number }> = ({
  position,
  rotY = 0,
  text,
  bg = "#ffd21a",
  fg = "#111111",
  w = 1.2,
}) => (
  <mesh position={position} rotation={[0, rotY, 0]}>
    <planeGeometry args={[w, w * 0.375]} />
    <meshStandardMaterial map={signTex(text, bg, fg)} roughness={0.6} side={THREE.DoubleSide} />
  </mesh>
);

/** Green painted walkway with arrows */
export const Walkway: React.FC<{ x: number; z: number; length: number; width?: number; rotY?: number }> = ({ x, z, length, width = 1.6, rotY = 0 }) => (
  <group position={[x, 0.003, z]} rotation={[0, rotY, 0]}>
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[length, width]} />
      <meshStandardMaterial color="#3f8f5a" roughness={0.7} />
    </mesh>
    {[-1, 1].map((s) => (
      <mesh key={s} position={[0, 0.001, (s * width) / 2]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[length, 0.08]} />
        <meshStandardMaterial color="#f5f5f0" roughness={0.6} />
      </mesh>
    ))}
  </group>
);

/** cable tray running along X at height */
export const CableTray: React.FC<{ z: number; y?: number; length?: number }> = ({ z, y = 6.5, length = 60 }) => (
  <group position={[0, y, z]}>
    <mesh material={steel}>
      <boxGeometry args={[length, 0.04, 0.5]} />
    </mesh>
    {[-0.25, 0.25].map((dz) => (
      <mesh key={dz} material={steel} position={[0, 0.08, dz]}>
        <boxGeometry args={[length, 0.16, 0.02]} />
      </mesh>
    ))}
    {[-0.1, 0, 0.1].map((dz) => (
      <mesh key={`c${dz}`} position={[0, 0.06, dz]} rotation={[0, 0, Math.PI / 2]}>
        <cylinderGeometry args={[0.035, 0.035, length, 8]} />
        <meshStandardMaterial color={dz === 0 ? "#111" : "#f97316"} roughness={0.7} />
      </mesh>
    ))}
  </group>
);

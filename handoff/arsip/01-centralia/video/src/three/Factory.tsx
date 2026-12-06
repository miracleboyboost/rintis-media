import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { rand } from "../theme";

/** Realistic image-based lighting from a procedural room + renderer settings */
export const Realism: React.FC<{ exposure?: number; envIntensity?: number; bg: string; fogNear?: number; fogFar?: number }> = ({
  exposure = 1,
  envIntensity = 0.8,
  bg,
  fogNear = 18,
  fogFar = 70,
}) => {
  const { gl, scene } = useThree();
  useLayoutEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = exposure;
    gl.shadowMap.enabled = true;
    gl.shadowMap.type = THREE.PCFSoftShadowMap;
    const pmrem = new THREE.PMREMGenerator(gl);
    const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environment = env;
    scene.environmentIntensity = envIntensity;
    scene.background = new THREE.Color(bg);
    scene.fog = new THREE.Fog(bg, fogNear, fogFar);
    return () => {
      env.dispose();
      pmrem.dispose();
    };
  }, [gl, scene, exposure, envIntensity, bg, fogNear, fogFar]);
  return null;
};

export const Sun: React.FC<{ position?: [number, number, number]; intensity?: number; color?: string; size?: number }> = ({
  position = [8, 14, 6],
  intensity = 2.6,
  color = "#fff3e0",
  size = 14,
}) => (
  <directionalLight
    position={position}
    intensity={intensity}
    color={color}
    castShadow
    shadow-mapSize-width={2048}
    shadow-mapSize-height={2048}
    shadow-camera-left={-size}
    shadow-camera-right={size}
    shadow-camera-top={size}
    shadow-camera-bottom={-size}
    shadow-camera-near={0.5}
    shadow-camera-far={60}
    shadow-bias={-0.0004}
    shadow-normalBias={0.02}
  />
);

const concreteTex = (() => {
  let t: THREE.CanvasTexture | null = null;
  return () => {
    if (t) return t;
    const c = document.createElement("canvas");
    c.width = 1024;
    c.height = 1024;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#9a9a96";
    ctx.fillRect(0, 0, 1024, 1024);
    // mottled concrete
    for (let i = 0; i < 2600; i++) {
      const x = rand(i) * 1024;
      const y = rand(i + 7777) * 1024;
      const r = 4 + rand(i + 3) * 40;
      const g = ctx.createRadialGradient(x, y, 0, x, y, r);
      const v = rand(i + 11) > 0.5 ? 255 : 0;
      g.addColorStop(0, `rgba(${v},${v},${v},${0.025 + rand(i + 5) * 0.04})`);
      g.addColorStop(1, `rgba(${v},${v},${v},0)`);
      ctx.fillStyle = g;
      ctx.fillRect(x - r, y - r, r * 2, r * 2);
    }
    // slab seams
    ctx.strokeStyle = "rgba(40,40,40,0.35)";
    ctx.lineWidth = 3;
    for (let k = 0; k <= 1024; k += 256) {
      ctx.beginPath();
      ctx.moveTo(k, 0);
      ctx.lineTo(k, 1024);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(0, k);
      ctx.lineTo(1024, k);
      ctx.stroke();
    }
    t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(12, 12);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    return t;
  };
})();

const stripeTex = (() => {
  let t: THREE.CanvasTexture | null = null;
  return () => {
    if (t) return t;
    const c = document.createElement("canvas");
    c.width = 128;
    c.height = 32;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#f5b80f";
    ctx.fillRect(0, 0, 128, 32);
    ctx.fillStyle = "#1a1a1a";
    for (let x = -32; x < 160; x += 32) {
      ctx.beginPath();
      ctx.moveTo(x, 32);
      ctx.lineTo(x + 16, 32);
      ctx.lineTo(x + 32, 0);
      ctx.lineTo(x + 16, 0);
      ctx.fill();
    }
    t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };
})();

export const Floor: React.FC<{ dark?: boolean }> = ({ dark }) => {
  const tex = useMemo(() => concreteTex(), []);
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[160, 160]} />
      <meshStandardMaterial
        map={tex}
        color={dark ? "#4a4c52" : "#d8d6d0"}
        roughness={0.55}
        metalness={0.05}
        envMapIntensity={0.6}
      />
    </mesh>
  );
};

/** Yellow safety-line rectangle on the floor around a work cell */
export const SafetyLines: React.FC<{ x: number; z: number; w: number; d: number; hazard?: boolean }> = ({
  x,
  z,
  w,
  d,
  hazard,
}) => {
  const tex = useMemo(() => {
    const t = stripeTex().clone();
    t.needsUpdate = true;
    return t;
  }, []);
  const lw = hazard ? 0.16 : 0.09;
  const seg = (px: number, pz: number, sx: number, sz: number, key: string) => (
    <mesh key={key} position={[px, 0.004, pz]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[sx, sz]} />
      {hazard ? (
        <meshStandardMaterial map={tex} roughness={0.7} />
      ) : (
        <meshStandardMaterial color="#f2b705" roughness={0.6} />
      )}
    </mesh>
  );
  return (
    <group position={[x, 0, z]}>
      {seg(0, -d / 2, w, lw, "a")}
      {seg(0, d / 2, w, lw, "b")}
      {seg(-w / 2, 0, lw, d, "c")}
      {seg(w / 2, 0, lw, d, "d")}
    </group>
  );
};

const steel = new THREE.MeshStandardMaterial({ color: "#5d6673", metalness: 0.7, roughness: 0.45 });
const wallMat = new THREE.MeshStandardMaterial({ color: "#c9ccd1", roughness: 0.9 });
const blueSteel = new THREE.MeshStandardMaterial({ color: "#2f5d8a", metalness: 0.6, roughness: 0.4 });

/** Hall shell: columns, trusses, skylights, windowed back wall */
export const Hall: React.FC<{ dark?: boolean; length?: number; width?: number }> = ({
  dark,
  length = 60,
  width = 30,
}) => {
  const winColor = dark ? "#0b1226" : "#eaf4ff";
  const winIntensity = dark ? 0.2 : 1.0;
  const cols: number[] = [];
  for (let x = -length / 2; x <= length / 2; x += 8) cols.push(x);
  return (
    <group>
      {/* back wall with window band */}
      <mesh position={[0, 5, -width / 2]} material={wallMat} receiveShadow>
        <boxGeometry args={[length, 10, 0.3]} />
      </mesh>
      <mesh position={[0, 7, -width / 2 + 0.16]}>
        <planeGeometry args={[length, 2.6]} />
        <meshStandardMaterial color={winColor} emissive={winColor} emissiveIntensity={winIntensity} />
      </mesh>
      {cols.map((x) => (
        <mesh key={`m${x}`} position={[x, 7, -width / 2 + 0.2]} material={steel}>
          <boxGeometry args={[0.12, 2.6, 0.1]} />
        </mesh>
      ))}
      {/* columns */}
      {cols.map((x) =>
        [-width / 2 + 0.6, width / 2 - 0.6].map((z) => (
          <group key={`${x}${z}`} position={[x, 0, z]}>
            <mesh position={[0, 5, 0]} material={blueSteel} castShadow>
              <boxGeometry args={[0.45, 10, 0.45]} />
            </mesh>
            <mesh position={[0, 0.5, 0]} material={stripeMat()}>
              <boxGeometry args={[0.5, 1, 0.5]} />
            </mesh>
          </group>
        )),
      )}
      {/* roof trusses */}
      {cols.map((x) => (
        <group key={`t${x}`} position={[x, 10, 0]}>
          <mesh material={steel}>
            <boxGeometry args={[0.25, 0.25, width]} />
          </mesh>
          <mesh material={steel} position={[0, 0.9, 0]}>
            <boxGeometry args={[0.18, 0.18, width]} />
          </mesh>
          {new Array(8).fill(0).map((_, i) => (
            <mesh key={i} material={steel} position={[0, 0.45, -width / 2 + (i + 0.5) * (width / 8)]} rotation={[i % 2 ? 0.5 : -0.5, 0, 0]}>
              <boxGeometry args={[0.08, 1.1, 0.08]} />
            </mesh>
          ))}
        </group>
      ))}
      {/* skylights */}
      {cols.slice(0, -1).map((x) => (
        <mesh key={`s${x}`} position={[x + 4, 11, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <planeGeometry args={[3, width * 0.8]} />
          <meshStandardMaterial color={winColor} emissive={winColor} emissiveIntensity={dark ? 0.05 : 0.9} side={THREE.DoubleSide} />
        </mesh>
      ))}
      {/* roof */}
      <mesh position={[0, 11.05, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <planeGeometry args={[length, width]} />
        <meshStandardMaterial color={dark ? "#06080d" : "#8d939c"} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
};

let _stripeMat: THREE.MeshStandardMaterial | null = null;
const stripeMat = () => {
  if (!_stripeMat) {
    const t = stripeTex().clone();
    t.repeat.set(2, 2);
    t.needsUpdate = true;
    _stripeMat = new THREE.MeshStandardMaterial({ map: t, roughness: 0.6 });
  }
  return _stripeMat;
};

/** Conveyor belt along X with moving rollers/belt (driven by `t`) */
export const Conveyor: React.FC<{ position: [number, number, number]; length: number; t: number; speed?: number; yaw?: number }> = ({
  position,
  length,
  t,
  speed = 0.4,
  yaw = 0,
}) => {
  const tex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 64;
    c.height = 16;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#1d1f23";
    ctx.fillRect(0, 0, 64, 16);
    ctx.fillStyle = "#2c2f35";
    for (let x = 0; x < 64; x += 8) ctx.fillRect(x, 0, 3, 16);
    const tx = new THREE.CanvasTexture(c);
    tx.wrapS = tx.wrapT = THREE.RepeatWrapping;
    tx.repeat.set(length * 2, 1);
    return tx;
  }, [length]);
  tex.offset.x = -t * speed * 2;
  return (
    <group position={position} rotation={[0, yaw, 0]}>
      <mesh position={[0, 0.78, 0]} receiveShadow>
        <boxGeometry args={[length, 0.06, 0.8]} />
        <meshStandardMaterial map={tex} roughness={0.8} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[0, 0.8, s * 0.44]} material={steel} castShadow>
          <boxGeometry args={[length, 0.14, 0.06]} />
        </mesh>
      ))}
      {new Array(Math.floor(length / 1.5) + 1).fill(0).map((_, i) => (
        <group key={i} position={[-length / 2 + i * 1.5, 0, 0]}>
          {[-1, 1].map((s) => (
            <mesh key={s} position={[0, 0.38, s * 0.38]} material={steel} castShadow>
              <boxGeometry args={[0.08, 0.76, 0.08]} />
            </mesh>
          ))}
        </group>
      ))}
    </group>
  );
};

export const Crate: React.FC<{ position: [number, number, number]; size?: number; color?: string; rotY?: number }> = ({
  position,
  size = 0.4,
  color = "#b98a55",
  rotY = 0,
}) => (
  <mesh position={position} rotation={[0, rotY, 0]} castShadow receiveShadow>
    <boxGeometry args={[size, size * 0.75, size]} />
    <meshStandardMaterial color={color} roughness={0.8} />
  </mesh>
);

/** Industrial safety fence segment */
export const Fence: React.FC<{ from: [number, number]; to: [number, number] }> = ({ from, to }) => {
  const dx = to[0] - from[0];
  const dz = to[1] - from[1];
  const len = Math.hypot(dx, dz);
  const ang = Math.atan2(-dz, dx);
  return (
    <group position={[(from[0] + to[0]) / 2, 0, (from[1] + to[1]) / 2]} rotation={[0, ang, 0]}>
      <mesh position={[0, 1, 0]}>
        <boxGeometry args={[len, 1.8, 0.02]} />
        <meshStandardMaterial color="#d9a400" transparent opacity={0.25} metalness={0.5} roughness={0.5} />
      </mesh>
      {new Array(Math.ceil(len / 1.5) + 1).fill(0).map((_, i) => (
        <mesh key={i} position={[-len / 2 + Math.min(i * 1.5, len), 1, 0]} castShadow>
          <boxGeometry args={[0.06, 2, 0.06]} />
          <meshStandardMaterial color="#e0a800" metalness={0.4} roughness={0.5} />
        </mesh>
      ))}
      <mesh position={[0, 1.95, 0]}>
        <boxGeometry args={[len, 0.05, 0.05]} />
        <meshStandardMaterial color="#e0a800" metalness={0.4} roughness={0.5} />
      </mesh>
    </group>
  );
};

/** Welding / grinding sparks burst at a point, driven by t */
export const Sparks: React.FC<{ at: [number, number, number]; t: number; on?: number; count?: number }> = ({
  at,
  t,
  on = 1,
  count = 34,
}) => {
  if (on <= 0.01) return null;
  return (
    <group position={at}>
      <pointLight color="#ffb35c" intensity={3 * on * (0.7 + 0.3 * Math.sin(t * 50))} distance={3.5} />
      {new Array(count).fill(0).map((_, i) => {
        const life = 0.45;
        const ph = ((t + rand(i) * life) % life) / life;
        const a = rand(i + 3) * Math.PI * 2;
        const sp = 0.6 + rand(i + 7) * 1.4;
        const x = Math.cos(a) * sp * ph;
        const z = Math.sin(a) * sp * ph;
        const y = (0.4 + rand(i + 9)) * ph - 2.2 * ph * ph;
        return (
          <mesh key={i} position={[x, y, z]}>
            <sphereGeometry args={[0.012, 5, 5]} />
            <meshBasicMaterial color={rand(i) > 0.4 ? "#ffd27a" : "#fff4c4"} toneMapped={false} transparent opacity={on * (1 - ph)} />
          </mesh>
        );
      })}
    </group>
  );
};

import React, { useMemo } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

const white = new THREE.MeshPhysicalMaterial({ color: "#e9ecf0", metalness: 0.2, roughness: 0.3, clearcoat: 0.8 });
const dark = new THREE.MeshStandardMaterial({ color: "#23262d", metalness: 0.5, roughness: 0.45 });
const visor = new THREE.MeshPhysicalMaterial({ color: "#0b0d12", metalness: 0.6, roughness: 0.1, clearcoat: 1 });
const rbox = (w: number, h: number, d: number, r = 0.04) => new RoundedBoxGeometry(w, h, d, 4, r);

const Limb: React.FC<{ len: number; r: number; mat: THREE.Material }> = ({ len, r, mat }) => (
  <mesh position={[0, -len / 2, 0]} material={mat} castShadow>
    <capsuleGeometry args={[r, len - 2 * r, 6, 16]} />
  </mesh>
);

/** Humanoid robot. walk: phase (radians), carry: holds a box in front. */
export const Humanoid: React.FC<{
  position?: [number, number, number];
  yaw?: number;
  walk?: number;
  stride?: number;
  carry?: boolean;
  eye?: string;
}> = ({ position = [0, 0, 0], yaw = 0, walk = 0, stride = 1, carry = true, eye = "#38bdf8" }) => {
  const sw = Math.sin(walk) * 0.45 * stride;
  const bob = Math.abs(Math.cos(walk)) * 0.03 * stride;
  const leg = (side: number) => {
    const ph = side > 0 ? sw : -sw;
    const knee = Math.max(0, -Math.sin(walk + (side > 0 ? 0 : Math.PI))) * 0.6 * stride;
    return (
      <group position={[0, 0.95, side * 0.13]} rotation={[0, 0, ph]}>
        <Limb len={0.46} r={0.075} mat={white} />
        <mesh position={[0, -0.47, 0]} material={dark}>
          <sphereGeometry args={[0.07, 16, 16]} />
        </mesh>
        <group position={[0, -0.47, 0]} rotation={[0, 0, -knee]}>
          <Limb len={0.44} r={0.065} mat={dark} />
          <mesh position={[0.06, -0.46, 0]} material={dark} castShadow>
            <boxGeometry args={[0.24, 0.06, 0.12]} />
          </mesh>
        </group>
      </group>
    );
  };
  const arm = (side: number) => (
    <group position={[0, 1.5, side * 0.27]} rotation={carry ? [0, 0, 0.9] : [side * 0.1, 0, -sw * 0.8 * side]}>
      <mesh material={dark}>
        <sphereGeometry args={[0.08, 16, 16]} />
      </mesh>
      <Limb len={0.34} r={0.06} mat={white} />
      <group position={[0, -0.34, 0]} rotation={carry ? [0, 0, 0.75] : [0, 0, 0.2]}>
        <Limb len={0.32} r={0.05} mat={dark} />
      </group>
    </group>
  );
  return (
    <group position={[position[0], position[1] + bob, position[2]]} rotation={[0, yaw, 0]}>
      {leg(1)}
      {leg(-1)}
      <mesh position={[0, 1.0, 0]} geometry={rbox(0.24, 0.16, 0.34)} material={dark} castShadow />
      <mesh position={[0, 1.3, 0]} geometry={rbox(0.26, 0.48, 0.44, 0.08)} material={white} castShadow />
      <mesh position={[0.135, 1.33, 0]} geometry={rbox(0.02, 0.2, 0.2, 0.01)}>
        <meshBasicMaterial color={eye} toneMapped={false} />
      </mesh>
      <mesh position={[0, 1.6, 0]} material={dark}>
        <cylinderGeometry args={[0.05, 0.06, 0.08, 16]} />
      </mesh>
      <group position={[0, 1.74, 0]}>
        <mesh geometry={rbox(0.24, 0.24, 0.22, 0.09)} material={white} castShadow />
        <mesh position={[0.08, 0.01, 0]} geometry={rbox(0.1, 0.12, 0.2, 0.04)} material={visor} />
        <mesh position={[0.135, 0.02, 0]}>
          <boxGeometry args={[0.005, 0.025, 0.14]} />
          <meshBasicMaterial color={eye} toneMapped={false} />
        </mesh>
      </group>
      {arm(1)}
      {arm(-1)}
      {carry && (
        <mesh position={[0.42, 1.12, 0]} castShadow>
          <boxGeometry args={[0.36, 0.28, 0.46]} />
          <meshStandardMaterial color="#b98a55" roughness={0.85} />
        </mesh>
      )}
    </group>
  );
};

const skin = new THREE.MeshStandardMaterial({ color: "#c98d63", roughness: 0.7 });
const vest = new THREE.MeshStandardMaterial({ color: "#ff8a1f", roughness: 0.7 });
const navy = new THREE.MeshStandardMaterial({ color: "#26324a", roughness: 0.85 });
const helmet = new THREE.MeshPhysicalMaterial({ color: "#ffffff", roughness: 0.3, clearcoat: 1 });
const reflect = new THREE.MeshStandardMaterial({ color: "#e8eef5", emissive: "#9aa4b0", emissiveIntensity: 0.3, metalness: 0.6, roughness: 0.25 });

/** Stylized factory technician holding a tablet */
export const Worker: React.FC<{ position?: [number, number, number]; yaw?: number; look?: number; tablet?: number; armUp?: number }> = ({
  position = [0, 0, 0],
  yaw = 0,
  look = 0,
  tablet = 1,
  armUp = 0,
}) => (
  <group position={position} rotation={[0, yaw, 0]}>
    {[-1, 1].map((s) => (
      <group key={s} position={[0, 0.9, s * 0.11]}>
        <Limb len={0.88} r={0.075} mat={navy} />
        <mesh position={[0.05, -0.88, 0]} material={dark} castShadow>
          <boxGeometry args={[0.26, 0.08, 0.12]} />
        </mesh>
      </group>
    ))}
    <mesh position={[0, 1.25, 0]} material={vest} castShadow>
      <capsuleGeometry args={[0.2, 0.36, 8, 20]} />
    </mesh>
    {[1.12, 1.32].map((y) => (
      <mesh key={y} position={[0, y, 0]} material={reflect}>
        <cylinderGeometry args={[0.205, 0.205, 0.035, 24]} />
      </mesh>
    ))}
    <group position={[0, 1.68, 0]} rotation={[0, look, 0]}>
      <mesh material={skin} castShadow>
        <sphereGeometry args={[0.13, 24, 24]} />
      </mesh>
      <mesh position={[0, 0.08, 0]} material={helmet} castShadow>
        <sphereGeometry args={[0.15, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2]} />
      </mesh>
      <mesh position={[0.06, 0.08, 0]} material={helmet}>
        <cylinderGeometry args={[0.16, 0.16, 0.015, 24]} />
      </mesh>
    </group>
    {/* arms */}
    <group position={[0, 1.48, 0.24]} rotation={[0, 0, 0.5 + armUp]}>
      <Limb len={0.32} r={0.06} mat={vest} />
      <group position={[0, -0.32, 0]} rotation={[0, 0, 1.0]}>
        <Limb len={0.28} r={0.05} mat={skin} />
      </group>
    </group>
    <group position={[0, 1.48, -0.24]} rotation={[0, 0, 0.5]}>
      <Limb len={0.32} r={0.06} mat={vest} />
      <group position={[0, -0.32, 0]} rotation={[0, 0, 1.0]}>
        <Limb len={0.28} r={0.05} mat={skin} />
      </group>
    </group>
    {tablet > 0 && (
      <group position={[0.42, 1.2, 0]} rotation={[0, 0, 0.9]}>
        <mesh material={dark}>
          <boxGeometry args={[0.02, 0.24, 0.34]} />
        </mesh>
        <mesh position={[0.012, 0, 0]} rotation={[0, Math.PI / 2, 0]}>
          <planeGeometry args={[0.3, 0.2]} />
          <meshBasicMaterial color="#38bdf8" toneMapped={false} />
        </mesh>
      </group>
    )}
  </group>
);

const defaultBodyMat = new THREE.MeshPhysicalMaterial({ color: "#b8bec7", metalness: 0.85, roughness: 0.32, clearcoat: 0.3 });

/** Body-in-white car shell (unpainted), length along X */
export const CarBody: React.FC<{ position?: [number, number, number]; welds?: [number, number, number][]; weldGlow?: number[]; color?: string; fixture?: boolean }> = ({
  position = [0, 0, 0],
  welds = [],
  weldGlow = [],
  color,
  fixture = true,
}) => {
  const bodyMat = useMemo(
    () => (color ? new THREE.MeshPhysicalMaterial({ color, metalness: 0.6, roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.05 }) : defaultBodyMat),
    [color],
  );
  return (
  <group position={position}>
    <mesh position={[0, 0.55, 0]} geometry={rbox(4.2, 0.6, 1.75, 0.18)} material={bodyMat} castShadow receiveShadow />
    <mesh position={[-0.2, 1.08, 0]} geometry={rbox(2.3, 0.55, 1.55, 0.2)} material={bodyMat} castShadow />
    {/* window openings */}
    {[-1, 1].map((s) =>
      [-0.75, 0.35].map((x) => (
        <mesh key={`${s}${x}`} position={[x, 1.1, s * 0.78]}>
          <boxGeometry args={[0.85, 0.36, 0.02]} />
          <meshStandardMaterial color="#1a1d22" roughness={0.6} />
        </mesh>
      )),
    )}
    {/* wheel arches */}
    {[-1.35, 1.35].map((x) =>
      [-1, 1].map((s) => (
        <mesh key={`${x}${s}`} position={[x, 0.3, s * 0.86]} rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.38, 0.38, 0.06, 28, 1, false, 0, Math.PI]} />
          <meshStandardMaterial color="#16181c" side={THREE.DoubleSide} />
        </mesh>
      )),
    )}
    {/* fixture */}
    {fixture && [-1.6, 1.6].map((x) => (
      <mesh key={x} position={[x, 0.12, 0]} material={dark} castShadow>
        <boxGeometry args={[0.3, 0.24, 2.0]} />
      </mesh>
    ))}
    {welds.map((w, i) => (
      <mesh key={i} position={w}>
        <sphereGeometry args={[0.025, 8, 8]} />
        <meshBasicMaterial color={weldGlow[i] > 0.5 ? "#ffd27a" : "#5b4a3a"} toneMapped={false} />
      </mesh>
    ))}
  </group>
  );
};

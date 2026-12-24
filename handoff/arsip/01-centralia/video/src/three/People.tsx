import React, { useMemo } from "react";
import * as THREE from "three";

/*
  Simple but properly proportioned civilian figure (≈ 8 heads tall adult; child scale via `scale`).
  Local frame: faces +z, feet at y = 0. Joint angles in radians.
*/
export type Pose = {
  hipL?: number; // forward swing (+ = leg forward)
  hipR?: number;
  kneeL?: number; // bend (+)
  kneeR?: number;
  shL?: number; // shoulder forward raise (+ = arm forward/up)
  shR?: number;
  shLout?: number; // sideways raise
  shRout?: number;
  elL?: number;
  elR?: number;
  spine?: number; // forward lean
  head?: number; // head pitch (+ = look down)
};

const torsoGeo = (() => {
  const pts: [number, number][] = [
    [0.001, -0.02],
    [0.15, 0.0],
    [0.165, 0.12],
    [0.175, 0.3],
    [0.19, 0.42],
    [0.2, 0.5],
    [0.15, 0.56],
    [0.07, 0.6],
    [0.001, 0.61],
  ];
  const g = new THREE.LatheGeometry(pts.map(([a, b]) => new THREE.Vector2(a, b)), 24);
  g.scale(1, 1, 0.62);
  return g;
})();
const cap = (r: number, len: number) => {
  const g = new THREE.CapsuleGeometry(r, Math.max(0.001, len - 2 * r), 6, 14);
  g.translate(0, -len / 2, 0);
  return g;
};

export const Person: React.FC<{
  position?: [number, number, number];
  yaw?: number;
  pitch?: number;
  roll?: number;
  scale?: number;
  pose?: Pose;
  coat?: string;
  pants?: string;
  hair?: string;
  hat?: string | null;
  skin?: string;
  walk?: number; // gait phase (adds to pose)
}> = ({ position = [0, 0, 0], yaw = 0, pitch = 0, roll = 0, scale = 1, pose = {}, coat = "#7a2f2a", pants = "#2f3a52", hair = "#3a2a1e", hat = null, skin = "#d8a888", walk }) => {
  const M = useMemo(
    () => ({
      coat: new THREE.MeshStandardMaterial({ color: coat, roughness: 0.85 }),
      pants: new THREE.MeshStandardMaterial({ color: pants, roughness: 0.9 }),
      skin: new THREE.MeshStandardMaterial({ color: skin, roughness: 0.65 }),
      hair: new THREE.MeshStandardMaterial({ color: hair, roughness: 0.9 }),
      shoe: new THREE.MeshStandardMaterial({ color: "#1e1a17", roughness: 0.7 }),
      hat: new THREE.MeshStandardMaterial({ color: hat ?? "#333", roughness: 0.9 }),
    }),
    [coat, pants, skin, hair, hat],
  );
  const G = useMemo(() => ({ thigh: cap(0.085, 0.47), shin: cap(0.07, 0.46), upper: cap(0.068, 0.31), fore: cap(0.058, 0.29) }), []);
  const w = walk ?? null;
  const sw = w === null ? 0 : Math.sin(w) * 0.42;
  const p = {
    hipL: (pose.hipL ?? 0) + sw,
    hipR: (pose.hipR ?? 0) - sw,
    kneeL: (pose.kneeL ?? 0) + (w === null ? 0 : Math.max(0, Math.sin(w + 1.6)) * 0.6),
    kneeR: (pose.kneeR ?? 0) + (w === null ? 0 : Math.max(0, Math.sin(w + 1.6 + Math.PI)) * 0.6),
    shL: (pose.shL ?? 0) - sw * 0.8,
    shR: (pose.shR ?? 0) + sw * 0.8,
    shLout: pose.shLout ?? 0.08,
    shRout: pose.shRout ?? 0.08,
    elL: pose.elL ?? 0.15,
    elR: pose.elR ?? 0.15,
    spine: pose.spine ?? 0,
    head: pose.head ?? 0,
  };
  const bob = w === null ? 0 : Math.abs(Math.cos(w)) * 0.025;
  const leg = (side: number, hip: number, knee: number) => (
    <group position={[side * 0.1, 0.94, 0]} rotation={[-hip, 0, 0]}>
      <mesh geometry={G.thigh} material={M.pants} castShadow />
      <group position={[0, -0.47, 0]} rotation={[knee, 0, 0]}>
        <mesh geometry={G.shin} material={M.pants} castShadow />
        <mesh position={[0, -0.45, 0.05]} rotation={[Math.PI / 2, 0, 0]} scale={[0.55, 1, 0.42]} material={M.shoe} castShadow>
          <capsuleGeometry args={[0.09, 0.1, 6, 12]} />
        </mesh>
      </group>
    </group>
  );
  const arm = (side: number, sh: number, out: number, el: number) => (
    <group position={[side * 0.2, 0.5, 0]} rotation={[-sh, 0, side * out]}>
      <mesh geometry={G.upper} material={M.coat} castShadow />
      <group position={[0, -0.31, 0]} rotation={[-el, 0, 0]}>
        <mesh geometry={G.fore} material={M.coat} castShadow />
        <mesh position={[0, -0.34, 0.01]} scale={[0.75, 1.25, 0.5]} material={M.skin} castShadow>
          <sphereGeometry args={[0.06, 14, 10]} />
        </mesh>
      </group>
    </group>
  );
  return (
    <group position={position} rotation={[pitch, yaw, roll, "YXZ"]} scale={scale}>
      <group position={[0, bob, 0]}>
        {leg(1, p.hipL, p.kneeL)}
        {leg(-1, p.hipR, p.kneeR)}
        {/* pelvis */}
        <mesh position={[0, 0.97, 0]} material={M.pants} castShadow>
          <capsuleGeometry args={[0.15, 0.08, 6, 14]} />
        </mesh>
        <group position={[0, 1.0, 0]} rotation={[p.spine, 0, 0]}>
          {/* torso (jacket) */}
          <mesh geometry={torsoGeo} position={[0, -0.02, 0]} material={M.coat} castShadow />
          {/* collar */}
          <mesh position={[0, 0.57, 0]} material={M.coat}>
            <torusGeometry args={[0.065, 0.03, 8, 20]} />
          </mesh>
          {/* jacket zip line */}
          <mesh position={[0, 0.28, 0.118]} material={M.shoe}>
            <boxGeometry args={[0.012, 0.5, 0.01]} />
          </mesh>
          {arm(1, p.shL, p.shLout, p.elL)}
          {arm(-1, p.shR, p.shRout, p.elR)}
          <mesh position={[0, 0.6, 0]} material={M.skin}>
            <cylinderGeometry args={[0.05, 0.06, 0.1, 12]} />
          </mesh>
          <group position={[0, 0.74, 0]} rotation={[p.head, 0, 0]}>
            <mesh scale={[0.9, 1.05, 0.98]} material={M.skin} castShadow>
              <sphereGeometry args={[0.105, 24, 18]} />
            </mesh>
            <mesh position={[0, 0.018, -0.012]} scale={[0.97, 1.0, 1.04]} material={M.hair} castShadow>
              <sphereGeometry args={[0.108, 24, 18, 0, Math.PI * 2, 0, Math.PI * 0.58]} />
            </mesh>
            <mesh position={[0, -0.005, 0.1]} rotation={[0.3, 0, 0]} material={M.skin}>
              <coneGeometry args={[0.018, 0.045, 8]} />
            </mesh>
            {[1, -1].map((e) => (
              <mesh key={e} position={[e * 0.095, -0.005, 0]} scale={[0.4, 1, 0.7]} material={M.skin}>
                <sphereGeometry args={[0.03, 10, 8]} />
              </mesh>
            ))}
            {[1, -1].map((e) => (
              <mesh key={`eye${e}`} position={[e * 0.035, 0.012, 0.092]} material={M.shoe}>
                <sphereGeometry args={[0.011, 8, 6]} />
              </mesh>
            ))}
            {hat && (
              <mesh position={[0, 0.05, 0]} material={M.hat} castShadow>
                <sphereGeometry args={[0.112, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.5]} />
              </mesh>
            )}
          </group>
        </group>
      </group>
    </group>
  );
};

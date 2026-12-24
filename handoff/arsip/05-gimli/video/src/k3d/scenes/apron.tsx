import React, { useMemo } from "react";
import * as THREE from "three";
import { Cam, V3, lerp, smooth, sunDir, useT, rnd } from "../core";
import { GROUND_Y, Plane } from "../plane";
import { canvasTex } from "../util";
import { FuelTruck, GroundStage, TreeLine, asphaltTex, concreteTex, grassTex } from "./airport";

/* Montreal-Dorval apron, 23 July 1983, afternoon. World y = 0 is the ground; the jet's frame is lifted by -GROUND_Y, nose toward +x. */
const LIFT = -GROUND_Y;
export const W = (p: V3): V3 => [p[0], p[1] + LIFT, p[2]]; // plane frame -> world
export const SUN_MTL = sunDir(38, 250);

const Terminal: React.FC = () => {
  const m = useMemo(() => {
    const wall = canvasTex(1024, 256, (g) => {
      g.fillStyle = "#b9b3a6";
      g.fillRect(0, 0, 1024, 256);
      g.fillStyle = "#2c3540";
      for (let i = 0; i < 32; i++) g.fillRect(i * 32 + 4, 70, 26, 70);
      g.fillStyle = "#8a8478";
      g.fillRect(0, 160, 1024, 8);
    }, [4, 1]);
    return new THREE.MeshStandardMaterial({ map: wall, roughness: 0.8 });
  }, []);
  return (
    <group position={[-40, 0, -230]}>
      <mesh position={[0, 7, 0]} material={m} receiveShadow>
        <boxGeometry args={[260, 14, 30]} />
      </mesh>
      <mesh position={[70, 20, 0]} material={m}>
        <boxGeometry args={[14, 40, 14]} />
      </mesh>
      <mesh position={[70, 41, 0]}>
        <boxGeometry args={[20, 4, 20]} />
        <meshStandardMaterial color="#2f3a44" roughness={0.3} metalness={0.4} />
      </mesh>
    </group>
  );
};

const Apronground: React.FC = () => {
  const conc = useMemo(() => concreteTex(45), []);
  const grass = useMemo(() => grassTex(120), []);
  const asph = useMemo(() => asphaltTex([60, 2]), []);
  return (
    <>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -40]} receiveShadow>
        <planeGeometry args={[900, 600]} />
        <meshStandardMaterial map={conc} roughness={0.92} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.03, 0]} receiveShadow>
        <planeGeometry args={[6000, 6000]} />
        <meshStandardMaterial map={grass} roughness={1} />
      </mesh>
      {/* taxiway beyond */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 260]} receiveShadow>
        <planeGeometry args={[1800, 46]} />
        <meshStandardMaterial map={asph} roughness={0.95} />
      </mesh>
      {/* yellow lead-in line under the nose gear */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[-10, 0.015, 0]}>
        <planeGeometry args={[120, 0.22]} />
        <meshStandardMaterial color="#d9a51f" roughness={0.8} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[24, 0.015, 0]}>
        <planeGeometry args={[0.22, 14]} />
        <meshStandardMaterial color="#d9a51f" roughness={0.8} />
      </mesh>
      <TreeLine radius={1600} height={22} seed={4} />
      <Terminal />
    </>
  );
};

/** dripstick: graduated rod lowered from a flush port under the left wing */
export const DRIP: V3 = [-3.6, -1.72, -6.0]; // port position in the plane frame
const dripTex = () =>
  canvasTex(64, 1024, (g) => {
    g.fillStyle = "#e9e3cf";
    g.fillRect(0, 0, 64, 1024);
    g.fillStyle = "#1c1c1c";
    for (let i = 0; i < 60; i++) g.fillRect(0, i * 17, i % 5 === 0 ? 64 : 34, 3);
  });
const Dripstick: React.FC<{ ext: number }> = ({ ext }) => {
  const mat = useMemo(() => new THREE.MeshStandardMaterial({ map: dripTex(), roughness: 0.5 }), []);
  const len = 1.25 * ext;
  return (
    <group position={DRIP}>
      <mesh position={[0, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.03, 0.09, 24]} />
        <meshStandardMaterial color="#6e7378" metalness={0.6} roughness={0.4} side={THREE.DoubleSide} />
      </mesh>
      {len > 0.01 && (
        <mesh position={[0, -len / 2, 0]} material={mat}>
          <cylinderGeometry args={[0.018, 0.018, len, 12]} />
        </mesh>
      )}
      <mesh position={[0, -len - 0.03, 0]}>
        <cylinderGeometry args={[0.035, 0.035, 0.06, 16]} />
        <meshStandardMaterial color="#c9a227" metalness={0.5} roughness={0.4} />
      </mesh>
    </group>
  );
};

const Scene: React.FC<{ cam: Cam; ghost?: boolean; fuel?: number; need?: boolean; drip?: number; truck?: boolean }> = ({ cam, ghost = false, fuel = 0, need = false, drip = 0, truck = true }) => (
  <GroundStage cam={cam} sun={SUN_MTL} shadow={40}>
    {(env) => (
      <>
        <Apronground />
        <group position={[0, LIFT, 0]}>
          <Plane env={env} gear="down" ghost={ghost} fuel={fuel} need={need} />
          {drip > 0 && <Dripstick ext={drip} />}
        </group>
        {truck && (
          <group position={[4, 0, -17]} rotation={[0, 0.05, 0]}>
            <FuelTruck env={env} />
          </group>
        )}
        {/* wheel chocks */}
        {[
          [-1.6, 0, 4.65],
          [-1.6, 0, -4.65],
        ].map((p, i) => (
          <mesh key={i} position={[p[0] + 0.85, 0.12, p[2]]} castShadow>
            <boxGeometry args={[0.25, 0.24, 1.3]} />
            <meshStandardMaterial color="#c79a2a" roughness={0.8} />
          </mesh>
        ))}
        {/* ground power + baggage carts for scale */}
        {[0, 1, 2].map((i) => (
          <mesh key={i} position={[-14 - i * 3.2, 0.7, 12 + rnd(i) * 0.4]} castShadow>
            <boxGeometry args={[2.6, 1.3, 1.6]} />
            <meshStandardMaterial color={i ? "#5f6a72" : "#8a6d2a"} roughness={0.7} />
          </mesh>
        ))}
      </>
    )}
  </GroundStage>
);

/* ------------------------------------------------------------------ shots */
export const apronCam = (t: number): Cam => {
  const k = smooth(t / 5.5);
  return { pos: W([lerp(133.6, 129.3, k), lerp(-1.5, -1.6, k), lerp(-87.4, -101.4, k)]), look: W([lerp(-2.8, -2.6, k), 0.5, lerp(-4.5, -3.5, k)]), fov: 30 };
};
export const Apron: React.FC = () => <Scene cam={apronCam(useT())} />;

export const dripCam = (t: number): Cam => {
  const k = smooth(t / 4.9);
  return { pos: W([lerp(-8.6, -8.1, k), lerp(-3.85, -4.0, k), lerp(-2.4, -2.0, k)]), look: W([DRIP[0], lerp(-2.3, -2.6, k), DRIP[2]]), fov: 44 };
};
export const Drip: React.FC = () => {
  const t = useT();
  return <Scene cam={dripCam(t)} drip={smooth((t - 0.4) / 1.6)} />;
};

/** high oblique over the jet, wings see-through: tank fill */
export const tankCam = (t: number, a = 0): Cam => {
  const k = smooth(t / 8);
  return { pos: W([lerp(72.2, 67.6, k) + a, lerp(98.7, 106.8, k), lerp(-85.5, -78.3, k)]), look: W([-3, -3, 0]), fov: 34 };
};
export const Calc: React.FC = () => {
  const t = useT();
  // the crew believed the tanks held the full load: fill to 100 %
  return <Scene cam={tankCam(t)} ghost fuel={smooth(t / 2.2)} need truck={false} />;
};
export const Quiz: React.FC = () => {
  const t = useT();
  // undecided: level pulses between the options
  const f = 0.68 + 0.2 * Math.sin(t * 2.2);
  return <Scene cam={tankCam(t + 6)} ghost fuel={f} need truck={false} />;
};
export const Answer: React.FC = () => {
  const t = useT();
  const f = lerp(1, 0.45, smooth((t - 0.6) / 1.6));
  return <Scene cam={tankCam(t + 14)} ghost fuel={f} need truck={false} />;
};

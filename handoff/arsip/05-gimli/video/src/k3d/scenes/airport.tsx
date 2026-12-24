import React, { useMemo } from "react";
import * as THREE from "three";
import { Cam, CameraRig, Stage, V3, rnd } from "../core";
import { canvasTex, SkyDome, SkySpec, Sun, useSkyEnv } from "../util";

/* Shared ground-level airport pieces. Units: metres, +y up. The jet uses its own frame (ground at GROUND_Y). */

export const concreteTex = (rep: number) =>
  canvasTex(
    1024,
    1024,
    (g) => {
      g.fillStyle = "#a8a59c";
      g.fillRect(0, 0, 1024, 1024);
      // slabs with slightly different tone (4 x 4 per tile)
      for (let i = 0; i < 4; i++)
        for (let j = 0; j < 4; j++) {
          const v = 0.93 + 0.1 * rnd(i * 7.1 + j * 3.3);
          g.fillStyle = `rgb(${Math.round(168 * v)},${Math.round(165 * v)},${Math.round(156 * v)})`;
          g.fillRect(i * 256, j * 256, 256, 256);
        }
      for (let k = 0; k < 26000; k++) {
        g.fillStyle = rnd(k) > 0.5 ? "rgba(90,88,82,0.18)" : "rgba(210,208,200,0.16)";
        const s = 1 + rnd(k * 3.1) * 3;
        g.fillRect(rnd(k * 1.7) * 1024, rnd(k * 2.9) * 1024, s, s);
      }
      // stains
      for (let k = 0; k < 40; k++) {
        g.fillStyle = `rgba(70,66,58,${0.04 + rnd(k) * 0.06})`;
        g.beginPath();
        g.ellipse(rnd(k * 5.1) * 1024, rnd(k * 6.3) * 1024, 20 + rnd(k) * 60, 10 + rnd(k * 2) * 40, rnd(k * 3) * 3, 0, Math.PI * 2);
        g.fill();
      }
      g.fillStyle = "rgba(60,58,54,0.55)";
      for (let i = 0; i <= 4; i++) {
        g.fillRect(i * 256 - 1, 0, 3, 1024);
        g.fillRect(0, i * 256 - 1, 1024, 3);
      }
    },
    [rep, rep],
  );

export const grassTex = (rep: number, dry = 0) =>
  canvasTex(
    1024,
    1024,
    (g) => {
      const base = dry ? [118, 122, 70] : [92, 116, 60];
      g.fillStyle = `rgb(${base.join(",")})`;
      g.fillRect(0, 0, 1024, 1024);
      for (let k = 0; k < 60000; k++) {
        const v = 0.75 + 0.5 * rnd(k * 1.3);
        g.fillStyle = `rgba(${Math.round(base[0] * v)},${Math.round(base[1] * v)},${Math.round(base[2] * v * 0.9)},0.5)`;
        g.fillRect(rnd(k * 1.7) * 1024, rnd(k * 2.9) * 1024, 1 + rnd(k) * 2, 2 + rnd(k * 4) * 4);
      }
    },
    [rep, rep],
  );

export const asphaltTex = (rep: [number, number]) =>
  canvasTex(
    1024,
    1024,
    (g) => {
      g.fillStyle = "#55565a";
      g.fillRect(0, 0, 1024, 1024);
      for (let k = 0; k < 40000; k++) {
        g.fillStyle = rnd(k) > 0.5 ? "rgba(40,40,42,0.35)" : "rgba(120,120,122,0.3)";
        g.fillRect(rnd(k * 1.7) * 1024, rnd(k * 2.9) * 1024, 1 + rnd(k * 3) * 2, 1 + rnd(k * 5) * 2);
      }
      // patched cracks
      g.strokeStyle = "rgba(30,30,32,0.5)";
      g.lineWidth = 2;
      for (let k = 0; k < 14; k++) {
        g.beginPath();
        let x = rnd(k * 9.1) * 1024, y = rnd(k * 4.7) * 1024;
        g.moveTo(x, y);
        for (let s = 0; s < 8; s++) {
          x += (rnd(k * 10 + s) - 0.5) * 80;
          y += rnd(k * 20 + s) * 60;
          g.lineTo(x, y);
        }
        g.stroke();
      }
    },
    rep,
  );

/** distant tree line ring (alpha-tested canopy silhouettes) */
export const TreeLine: React.FC<{ radius: number; height: number; tone?: [number, number, number]; seed?: number; y?: number; gap?: [number, number] }> = ({ radius, height, tone = [44, 62, 38], seed = 1, y = 0, gap }) => {
  const mat = useMemo(() => {
    const t = canvasTex(
      4096,
      256,
      (g) => {
        g.clearRect(0, 0, 4096, 256);
        for (let i = 0; i < 3000; i++) {
          const x = rnd(seed + i * 1.1) * 4096;
          if (gap) {
            const a = x / 4096;
            if (a > gap[0] && a < gap[1]) continue;
          }
          const top = 256 - (50 + 170 * Math.pow(rnd(seed + i * 2.3), 1.4) * (0.6 + 0.4 * Math.sin(x / 260 + seed)));
          const r = 8 + rnd(seed + i * 3.7) * 26;
          const v = 0.7 + 0.55 * rnd(seed + i * 4.9);
          g.fillStyle = `rgb(${Math.round(tone[0] * v)},${Math.round(tone[1] * v)},${Math.round(tone[2] * v)})`;
          g.beginPath();
          g.arc(x, top + r, r, 0, Math.PI * 2);
          g.fill();
          g.fillRect(x - r, top + r, 2 * r, 256);
        }
      },
      [1, 1],
    );
    t.wrapS = THREE.RepeatWrapping;
    t.repeat.set(3, 1);
    return new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 1 });
  }, [tone, seed, gap]);
  return (
    <mesh position={[0, y + height / 2 - 0.5, 0]} material={mat}>
      <cylinderGeometry args={[radius, radius, height, 256, 1, true]} />
    </mesh>
  );
};

/* ------------------------------------------------------------------ 1980s airport fuel truck (tanker) */
export const FuelTruck: React.FC<{ env: THREE.Texture }> = ({ env }) => {
  const m = useMemo(() => {
    const white = new THREE.MeshStandardMaterial({ color: "#dedbd2", roughness: 0.45, metalness: 0.1, envMap: env, envMapIntensity: 0.6 });
    const red = new THREE.MeshStandardMaterial({ color: "#b5402c", roughness: 0.5, envMap: env, envMapIntensity: 0.4 });
    const grey = new THREE.MeshStandardMaterial({ color: "#4c5054", roughness: 0.7 });
    const glass = new THREE.MeshStandardMaterial({ color: "#1d2630", roughness: 0.15, metalness: 0.6, envMap: env, envMapIntensity: 1 });
    const tyre = new THREE.MeshStandardMaterial({ color: "#1d1e20", roughness: 0.9 });
    const chrome = new THREE.MeshStandardMaterial({ color: "#c9ccd0", metalness: 0.9, roughness: 0.25, envMap: env });
    return { white, red, grey, glass, tyre, chrome };
  }, [env]);
  // length along +x (cab at +x), wheels on the ground at y = 0
  return (
    <group>
      <mesh position={[0, 0.75, 0]} material={m.grey} castShadow>
        <boxGeometry args={[9.6, 0.35, 1.1]} />
      </mesh>
      {/* tank: elliptic cylinder */}
      <mesh position={[-1.0, 2.05, 0]} rotation={[0, 0, Math.PI / 2]} scale={[1.1, 1, 0.92]} material={m.white} castShadow receiveShadow>
        <cylinderGeometry args={[1.12, 1.12, 6.8, 48]} />
      </mesh>
      {[-4.4, 2.4].map((x) => (
        <mesh key={x} position={[x, 2.05, 0]} rotation={[0, 0, Math.PI / 2]} scale={[1.1, 1, 0.92]} material={m.white} castShadow>
          <sphereGeometry args={[1.12, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2]} />
        </mesh>
      ))}
      <mesh position={[-1.0, 2.05, 1.04]} material={m.red}>
        <boxGeometry args={[6.8, 0.28, 0.02]} />
      </mesh>
      <mesh position={[-1.0, 2.05, -1.04]} material={m.red}>
        <boxGeometry args={[6.8, 0.28, 0.02]} />
      </mesh>
      {/* cab */}
      <mesh position={[3.75, 1.75, 0]} material={m.white} castShadow>
        <boxGeometry args={[1.9, 1.9, 2.2]} />
      </mesh>
      <mesh position={[4.71, 2.15, 0]} material={m.glass}>
        <boxGeometry args={[0.02, 0.8, 1.9]} />
      </mesh>
      {[-1.11, 1.11].map((z) => (
        <mesh key={z} position={[3.95, 2.15, z]} material={m.glass}>
          <boxGeometry args={[0.9, 0.7, 0.02]} />
        </mesh>
      ))}
      <mesh position={[4.72, 1.05, 0]} material={m.chrome}>
        <boxGeometry args={[0.06, 0.4, 2.0]} />
      </mesh>
      {/* hose reel cabinet at the rear */}
      <mesh position={[-4.85, 1.55, 0]} material={m.grey} castShadow>
        <boxGeometry args={[0.6, 1.2, 2.0]} />
      </mesh>
      {[3.9, -2.4, -3.6].map((x) =>
        [-0.95, 0.95].map((z) => (
          <mesh key={`${x}${z}`} position={[x, 0.52, z]} rotation={[Math.PI / 2, 0, 0]} material={m.tyre} castShadow>
            <cylinderGeometry args={[0.52, 0.52, 0.4, 28]} />
          </mesh>
        )),
      )}
    </group>
  );
};

/* ------------------------------------------------------------------ ground-level stage */
export const SKY_GROUND: SkySpec = { zen: "#22549c", hor: "#5f8fcb", hpow: 0.6 };

export const GroundStage: React.FC<{ cam: Cam; sun: THREE.Vector3; sky?: SkySpec; sunI?: number; sunColor?: string; shadow?: number; target?: V3; children: (env: THREE.Texture) => React.ReactNode; exposure?: number }> = ({
  cam,
  sun,
  sky = SKY_GROUND,
  sunI = 2.8,
  sunColor = "#fff1dc",
  shadow = 45,
  target = [0, 0, 0],
  children,
  exposure = 1,
}) => (
  <Stage exposure={exposure}>
    <CameraRig cam={cam} near={0.2} far={40000} />
    <Inner sun={sun} sky={sky} sunI={sunI} sunColor={sunColor} shadow={shadow} target={target}>
      {children}
    </Inner>
  </Stage>
);
const Inner: React.FC<{ sun: THREE.Vector3; sky: SkySpec; sunI: number; sunColor: string; shadow: number; target: V3; children: (env: THREE.Texture) => React.ReactNode }> = ({ sun, sky, sunI, sunColor, shadow, target, children }) => {
  const env = useSkyEnv(sky, sun, "#6d6c60");
  return (
    <>
      <SkyDome sky={sky} sun={sun} radius={30000} />
      <hemisphereLight args={["#b9cde6", "#77735f", 0.85]} />
      <Sun dir={sun} intensity={sunI} color={sunColor} size={shadow} target={target} />
      {/* bounce from the sunlit ground onto undersides */}
      <directionalLight position={[-sun.x * 100, -60, -sun.z * 100]} intensity={0.55} color="#c9c2ad" />
      {children(env)}
    </>
  );
};

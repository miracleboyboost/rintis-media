import React, { useMemo } from "react";
import * as THREE from "three";
import { rnd } from "./core";

/* ------------------------------------------------------------------ procedural textures (deterministic canvas) */
const canvasTex = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, srgb = true) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return t;
};

/** solar cells: dark blue cells with thin silver interconnects, slight per-cell tint variation */
const cellsTex = (cols: number, rows: number, hue: [number, number, number] = [22, 34, 78], gap = "#9aa1a8") =>
  canvasTex(2048, 1024, (g) => {
    const cw = 2048 / cols, ch = 1024 / rows;
    g.fillStyle = gap;
    g.fillRect(0, 0, 2048, 1024);
    for (let j = 0; j < rows; j++)
      for (let i = 0; i < cols; i++) {
        const v = 0.85 + 0.3 * rnd(i * 131 + j * 17.3);
        g.fillStyle = `rgb(${Math.round(hue[0] * v)},${Math.round(hue[1] * v)},${Math.round(hue[2] * v)})`;
        g.fillRect(i * cw + 1.5, j * ch + 1.5, cw - 3, ch - 3);
        // fine busbars
        g.fillStyle = "rgba(150,160,175,0.35)";
        g.fillRect(i * cw + 1.5, j * ch + ch * 0.33, cw - 3, 0.8);
        g.fillRect(i * cw + 1.5, j * ch + ch * 0.66, cw - 3, 0.8);
      }
  });

/** gold kapton blanket (MLI) with crinkles: colour + roughness variation */
const mliTex = (seed: number, base: [number, number, number]) =>
  canvasTex(1024, 1024, (g) => {
    g.fillStyle = `rgb(${base.join(",")})`;
    g.fillRect(0, 0, 1024, 1024);
    for (let i = 0; i < 2600; i++) {
      const x = rnd(seed + i) * 1024, y = rnd(seed + i * 1.7) * 1024, l = 20 + rnd(seed + i * 3.1) * 90, a = rnd(seed + i * 5.3) * Math.PI;
      const k = rnd(seed + i * 7.7);
      g.strokeStyle = k > 0.5 ? `rgba(255,236,170,${0.08 + 0.12 * k})` : `rgba(70,40,5,${0.08 + 0.15 * k})`;
      g.lineWidth = 1 + rnd(seed + i * 9.1) * 3;
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l);
      g.stroke();
    }
    // taped seams
    g.fillStyle = `rgba(${base[0] * 0.8},${base[1] * 0.8},${base[2] * 0.7},0.9)`;
    g.fillRect(0, 508, 1024, 8);
    g.fillRect(508, 0, 8, 1024);
  });

/** parabolic dish (concave towards +y), diameter d, depth f */
const dishGeo = (d: number, depth: number, seg = 64) => {
  const pts: THREE.Vector2[] = [];
  for (let i = 0; i <= 24; i++) {
    const r = (i / 24) * (d / 2);
    pts.push(new THREE.Vector2(r, (depth * (r * r)) / ((d / 2) * (d / 2))));
  }
  const g = new THREE.LatheGeometry(pts, seg);
  g.computeVertexNormals();
  return g;
};

/* ------------------------------------------------------------------ Palapa A (Hughes HS-333 family)
   spin-stabilised drum covered with solar cells, despun antenna section on top:
   offset parabolic reflector + feed horn cluster + telemetry mast. Units: metres, drum axis = +y. */
export const PALAPA = { drumR: 0.95, drumH: 1.62, nozzle: 0.42 };

/** HS-333 drum: very dark navy cells, faint interconnects, a few thin horizontal bands (as on the Anik A / Palapa A photos) */
const drumTex = () =>
  canvasTex(4096, 1024, (g) => {
    g.fillStyle = "#14161d";
    g.fillRect(0, 0, 4096, 1024);
    const cols = 256, rows = 40, cw = 4096 / cols, ch = 1024 / rows;
    for (let j = 0; j < rows; j++)
      for (let i = 0; i < cols; i++) {
        const v = 0.85 + 0.3 * rnd(i * 131 + j * 17.3);
        g.fillStyle = `rgb(${Math.round(20 * v)},${Math.round(22 * v)},${Math.round(48 * v)})`;
        g.fillRect(i * cw + 0.8, j * ch + 0.8, cw - 1.6, ch - 1.6);
      }
    // panel seams (vertical, every 16 columns) and the horizontal bands
    g.fillStyle = "rgba(90,96,110,0.35)";
    for (let i = 0; i < cols; i += 32) g.fillRect(i * cw - 1, 0, 2, 1024);
    g.fillStyle = "rgba(120,126,140,0.5)";
    for (const y of [0.33, 0.5, 0.67]) g.fillRect(0, y * 1024 - 3, 4096, 6);
  });

/** reflector: fine gold wire mesh (mostly see-through) carried by radial ribs and rings; u = around, v = radius */
const meshTex = () =>
  canvasTex(2048, 1024, (g) => {
    g.clearRect(0, 0, 2048, 1024);
    g.fillStyle = "rgba(120,86,40,0.22)";
    g.fillRect(0, 0, 2048, 1024);
    g.fillStyle = "rgba(196,128,60,1)";
    for (let i = 0; i < 24; i++) g.fillRect((i / 24) * 2048 - 3, 0, 6, 1024);
    for (const r of [0.2, 0.4, 0.6, 0.8, 0.995]) g.fillRect(0, r * 1024 - 5, 2048, 10);
  });

export const PalapaSat: React.FC<{ spin: number; env?: THREE.Texture | null; antennaYaw?: number }> = ({ spin, env = null, antennaYaw = 0 }) => {
  const m = useMemo(() => {
    const t = drumTex();
    t.repeat.set(1, 1);
    const drum = new THREE.MeshPhysicalMaterial({ map: t, metalness: 0.2, roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.12, envMapIntensity: 1 });
    const alu = new THREE.MeshStandardMaterial({ color: "#b9bdc2", metalness: 0.85, roughness: 0.38 });
    const white = new THREE.MeshStandardMaterial({ color: "#cfccc4", metalness: 0.0, roughness: 0.6 });
    const dark = new THREE.MeshStandardMaterial({ color: "#26272a", metalness: 0.3, roughness: 0.6 });
    const gold = new THREE.MeshStandardMaterial({ map: mliTex(11, [168, 118, 50]), metalness: 0.9, roughness: 0.4 });
    const copper = new THREE.MeshStandardMaterial({ color: "#a8693a", metalness: 0.85, roughness: 0.42 });
    const horn = new THREE.MeshStandardMaterial({ color: "#b49d72", metalness: 0.9, roughness: 0.32 });
    const nozzle = new THREE.MeshStandardMaterial({ color: "#3a3734", metalness: 0.4, roughness: 0.75 });
    const refl = new THREE.MeshStandardMaterial({ map: meshTex(), transparent: true, alphaTest: 0.05, metalness: 0.8, roughness: 0.4, side: THREE.DoubleSide, depthWrite: true });
    return { drum, alu, white, dark, gold, copper, horn, nozzle, refl };
  }, []);
  for (const k of Object.values(m)) (k as THREE.MeshStandardMaterial).envMap = env;
  const { drumR, drumH } = PALAPA;
  const D = 1.52, depth = 0.26, f = (D / 2) ** 2 / (4 * depth);
  const dish = useMemo(() => dishGeo(D, depth, 96), [D, depth]);
  // reflector axis: towards the earth (-z), tilted slightly down
  const tilt = 0.27;
  const dc: [number, number, number] = [0, 1.0, 0.12];
  const ax = new THREE.Vector3(0, -Math.sin(tilt), -Math.cos(tilt));
  const feed: [number, number, number] = [dc[0] + ax.x * f, dc[1] + ax.y * f, dc[2] + ax.z * f];
  return (
    <group>
      {/* spinning section */}
      <group rotation={[0, spin, 0]}>
        <mesh material={m.drum} castShadow receiveShadow>
          <cylinderGeometry args={[drumR, drumR, drumH, 160, 1, true]} />
        </mesh>
        {[-1, 1].map((s) => (
          <mesh key={s} position={[0, (s * drumH) / 2, 0]} rotation={[Math.PI / 2, 0, 0]} material={m.alu}>
            <torusGeometry args={[drumR, 0.014, 8, 160]} />
          </mesh>
        ))}
        {/* aft: copper ring, thermal barrier, apogee motor nozzle */}
        <mesh position={[0, -drumH / 2 - 0.05, 0]} material={m.copper}>
          <cylinderGeometry args={[drumR * 0.99, drumR, 0.1, 128, 1, true]} />
        </mesh>
        <mesh position={[0, -drumH / 2 - 0.1, 0]} rotation={[Math.PI / 2, 0, 0]} material={m.gold}>
          <circleGeometry args={[drumR * 0.99, 96]} />
        </mesh>
        <mesh position={[0, -drumH / 2 - 0.32, 0]} material={m.nozzle}>
          <cylinderGeometry args={[0.09, 0.26, 0.42, 48, 1, true]} />
        </mesh>
        {/* forward sun shield */}
        <mesh position={[0, drumH / 2 + 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]} material={m.gold}>
          <circleGeometry args={[drumR, 96]} />
        </mesh>
      </group>
      {/* despun section: bearing, feed mast, mesh reflector, omni mast */}
      <group position={[0, drumH / 2 + 0.03, 0]} rotation={[0, antennaYaw, 0]}>
        <mesh position={[0, 0.1, 0]} material={m.alu}>
          <cylinderGeometry args={[0.2, 0.28, 0.2, 48]} />
        </mesh>
        <mesh position={[0, 0.24, 0]} material={m.dark}>
          <boxGeometry args={[0.46, 0.1, 0.46]} />
        </mesh>
        {/* feed support from the platform to the focus */}
        <mesh position={[0, (0.28 + feed[1]) / 2, feed[2] * 0.45]} rotation={[Math.atan2(feed[2] * 0.9, feed[1] - 0.28), 0, 0]} material={m.white}>
          <cylinderGeometry args={[0.035, 0.05, Math.hypot(feed[1] - 0.28, feed[2] * 0.9), 16]} />
        </mesh>
        <group position={feed} rotation={[Math.PI / 2 - tilt, 0, 0]}>
          {[-1, 0, 1].map((i) => (
            <mesh key={i} position={[i * 0.07, 0, 0]} material={m.horn}>
              <boxGeometry args={[0.062, 0.16, 0.09]} />
            </mesh>
          ))}
          <mesh position={[0, 0.11, 0]} material={m.dark}>
            <boxGeometry args={[0.24, 0.06, 0.12]} />
          </mesh>
        </group>
        {/* reflector, aperture facing the earth */}
        <group position={dc} rotation={[-Math.PI / 2 - tilt, 0, 0]}>
          <mesh geometry={dish} material={m.refl} castShadow />
          <mesh position={[0, depth, 0]} rotation={[Math.PI / 2, 0, 0]} material={m.copper}>
            <torusGeometry args={[D / 2, 0.01, 6, 128]} />
          </mesh>
          <mesh position={[0, -0.04, 0]} material={m.copper}>
            <cylinderGeometry args={[0.05, 0.05, 0.08, 16]} />
          </mesh>
        </group>
        {/* back struts from platform to reflector hub */}
        {[-1, 1].map((s) => (
          <mesh key={s} position={[s * 0.12, 0.62, 0.22]} rotation={[-0.25, 0, s * 0.3]} material={m.alu}>
            <cylinderGeometry args={[0.01, 0.01, 0.72, 8]} />
          </mesh>
        ))}
        {/* omni / telemetry mast above the reflector */}
        <mesh position={[0, 1.95, 0.16]} material={m.alu}>
          <cylinderGeometry args={[0.01, 0.014, 0.42, 8]} />
        </mesh>
        <mesh position={[0, 2.19, 0.16]} material={m.dark}>
          <coneGeometry args={[0.05, 0.09, 16]} />
        </mesh>
        <mesh position={[0, 2.12, 0.16]} rotation={[Math.PI / 2, 0, 0]} material={m.alu}>
          <torusGeometry args={[0.06, 0.006, 6, 32]} />
        </mesh>
      </group>
    </group>
  );
};

/* ------------------------------------------------------------------ SATRIA-1 (Thales Spacebus NEO style)
   Box bus (long axis towards the earth = -z) wrapped in gold MLI, mirror radiators on the north/south (+-x) faces,
   two solar wings along +-x, deployed reflectors on the east/west (+-y) faces looking at the earth. Units: metres. */
const reflTex = () =>
  canvasTex(1024, 512, (g) => {
    g.fillStyle = "#8e8c86";
    g.fillRect(0, 0, 1024, 512);
    for (let i = 0; i < 900; i++) {
      const v = 120 + rnd(i * 3.3) * 40;
      g.fillStyle = `rgba(${v},${v - 2},${v - 8},0.25)`;
      g.fillRect(rnd(i) * 1024, rnd(i * 1.9) * 512, 3 + rnd(i * 2.7) * 30, 2 + rnd(i * 4.1) * 10);
    }
    g.fillStyle = "rgba(90,88,84,0.6)";
    for (let i = 0; i < 12; i++) g.fillRect((i / 12) * 1024 - 1, 0, 2, 512);
    g.fillRect(0, 508, 1024, 4);
  });

const aim = (a: THREE.Vector3) => new THREE.Euler().setFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), a.clone().normalize()));

export const SatriaSat: React.FC<{ env?: THREE.Texture | null; wing?: number }> = ({ env = null, wing = 1 }) => {
  const m = useMemo(() => {
    const cells = cellsTex(48, 20, [18, 24, 56], "#4a4f57");
    const panel = new THREE.MeshPhysicalMaterial({ map: cells, metalness: 0.3, roughness: 0.4, clearcoat: 0.6, clearcoatRoughness: 0.15 });
    const back = new THREE.MeshStandardMaterial({ color: "#2f3134", metalness: 0.2, roughness: 0.75 });
    const gold = new THREE.MeshStandardMaterial({ map: mliTex(37, [170, 120, 46]), metalness: 0.9, roughness: 0.4 });
    const rad = new THREE.MeshStandardMaterial({ color: "#6f757c", metalness: 1.0, roughness: 0.2 });
    const refl = new THREE.MeshStandardMaterial({ map: reflTex(), metalness: 0.0, roughness: 0.8, side: THREE.DoubleSide });
    const alu = new THREE.MeshStandardMaterial({ color: "#b4b8bd", metalness: 0.8, roughness: 0.4 });
    const dark = new THREE.MeshStandardMaterial({ color: "#232426", metalness: 0.3, roughness: 0.6 });
    return { panel, back, gold, rad, refl, alu, dark };
  }, []);
  for (const k of Object.values(m)) (k as THREE.MeshStandardMaterial).envMap = env;
  const dish = useMemo(() => dishGeo(2.6, 0.38), []);
  const W = 2.3, Hy = 2.1, L = 4.2;
  const wingPanels = (side: number) => (
    <group position={[side * (W / 2), 0, 0.4]}>
      <mesh position={[side * 1.0, 0, 0]} rotation={[0, 0, Math.PI / 2]} material={m.alu}>
        <cylinderGeometry args={[0.035, 0.035, 2.0, 8]} />
      </mesh>
      {Array.from({ length: 5 }, (_, i) => (
        <group key={i} position={[side * (2.0 + 1.3 + i * 2.62 * wing), 0, 0]} rotation={[-0.35, 0, 0]}>
          <mesh material={m.panel} position={[0, 0, 0.012]}>
            <boxGeometry args={[2.55, 3.4, 0.02]} />
          </mesh>
          <mesh position={[0, 0, -0.008]} material={m.back}>
            <boxGeometry args={[2.55, 3.4, 0.015]} />
          </mesh>
        </group>
      ))}
    </group>
  );
  const dishes: [number, number, number][] = [
    [1, -0.9, 0.0],
    [1, 1.1, 0.25],
    [-1, -0.9, 0.0],
    [-1, 1.1, -0.25],
  ];
  return (
    <group>
      <mesh material={m.gold} castShadow receiveShadow>
        <boxGeometry args={[W, Hy, L]} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[s * (W / 2 + 0.012), 0, 0]} material={m.rad}>
          <boxGeometry args={[0.02, Hy * 0.9, L * 0.88]} />
        </mesh>
      ))}
      {wingPanels(1)}
      {wingPanels(-1)}
      {/* reflectors on the east/west faces, looking at the earth, with their arms */}
      {dishes.map(([s, z, x], i) => {
        const a = new THREE.Vector3(0, -s * 0.45, -1);
        const p: [number, number, number] = [x, s * (Hy / 2 + 1.35), z];
        return (
          <group key={i}>
            <group position={p} rotation={aim(a)}>
              <mesh geometry={dish} material={m.refl} castShadow />
            </group>
            <mesh position={[x, s * (Hy / 2 + 0.55), z + 0.4]} rotation={[s * 0.5, 0, 0]} material={m.alu}>
              <cylinderGeometry args={[0.04, 0.04, 1.5, 8]} />
            </mesh>
          </group>
        );
      })}
      {/* earth deck: feed horns aimed at the reflectors */}
      {[-1, 1].map((s) =>
        [-0.5, 0.5].map((x, j) => (
          <mesh key={`${s}${j}`} position={[x, s * 0.55, -L / 2 - 0.25]} rotation={[-Math.PI / 2 + s * 0.6, 0, 0]} material={m.alu}>
            <coneGeometry args={[0.18, 0.5, 24, 1, true]} />
          </mesh>
        )),
      )}
      <mesh position={[0, 0, -L / 2 - 0.05]} material={m.dark}>
        <boxGeometry args={[1.6, 1.6, 0.1]} />
      </mesh>
      {/* launch adapter ring + electric thrusters on the anti-earth face */}
      <mesh position={[0, 0, L / 2 + 0.12]} rotation={[Math.PI / 2, 0, 0]} material={m.alu}>
        <cylinderGeometry args={[0.65, 0.65, 0.24, 48, 1, true]} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[s * 0.85, 0.7, L / 2 + 0.1]} rotation={[Math.PI / 2, 0, 0]} material={m.dark}>
          <cylinderGeometry args={[0.1, 0.12, 0.2, 20]} />
        </mesh>
      ))}
    </group>
  );
};

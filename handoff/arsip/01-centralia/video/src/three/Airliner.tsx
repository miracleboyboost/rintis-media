import React, { useMemo } from "react";
import * as THREE from "three";
import { canvasTex } from "./DamWorld";

/* =========================================================
   Narrow-body airliner modelled to real A320-class proportions.
   Local axes: +x = nose, +y = up, -z = left (port) side. Units = metres.
   Length 37.6, span 35.8, fuselage Ø 3.96, fuselage centre 3.6 m above ground.
   Generic livery only (no real airline branding).
   ========================================================= */
const L0 = -18.8;
const L1 = 18.8;
const PROFILE: [number, number][] = [
  [L0, 0.0], [-18.7, 0.32], [-17.5, 0.78], [-15.5, 1.3], [-13, 1.74], [-10.5, 1.95], [-9, 1.98],
  [13, 1.98], [14.5, 1.93], [15.8, 1.77], [16.9, 1.5], [17.8, 1.1], [18.4, 0.66], [18.7, 0.3], [L1, 0.0],
];
const radiusAt = (x: number) => {
  for (let i = 1; i < PROFILE.length; i++) {
    const [x0, r0] = PROFILE[i - 1];
    const [x1, r1] = PROFILE[i];
    if (x <= x1) return r0 + ((x - x0) / (x1 - x0)) * (r1 - r0);
  }
  return 0;
};
/** centre-line offset: tail sweeps up, nose droops slightly */
const camber = (x: number) => {
  let y = 0;
  if (x < -9) y += ((-9 - x) / 9.8) ** 2 * 1.15;
  if (x > 15) y -= ((x - 15) / 3.8) ** 2 * 0.3;
  return y;
};

const fuselageGeo = () => {
  const N = 160;
  const pts: THREE.Vector2[] = [];
  for (let j = 0; j <= N; j++) {
    const x = L0 + (j / N) * (L1 - L0);
    pts.push(new THREE.Vector2(Math.max(0.001, radiusAt(x)), x));
  }
  const g = new THREE.LatheGeometry(pts, 64);
  g.rotateZ(-Math.PI / 2); // lathe axis y -> x (nose +x)
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, p.getY(i) + camber(p.getX(i)));
  g.computeVertexNormals();
  return g;
};

/** fuselage skin: windows, doors, cockpit, cheat-line. u = angle around, v = along length (uniform). */
const skinTex = (livery: string) =>
  canvasTex(`skin${livery}`, 2048, (ctx, n) => {
    const W = n; // around
    const H = n; // along (v)
    ctx.fillStyle = "#f3f5f7";
    ctx.fillRect(0, 0, W, H);
    // lathe: before rotation vertex = (r sin φ, x, r cos φ); after rotateZ(-90): up = -sin φ
    const uOf = (upFrac: number, side: 1 | -1) => {
      const phi = side > 0 ? Math.asin(-upFrac) : Math.PI + Math.asin(upFrac);
      return (((phi / (Math.PI * 2)) % 1) + 1) % 1;
    };
    const yOf = (x: number) => (1 - (x - L0) / (L1 - L0)) * H; // canvas y (flipY)
    const circ = W / (Math.PI * 2 * 1.98); // px per metre around
    const along = H / (L1 - L0); // px per metre along
    // lower belly in light grey (bottom = u 0.25)
    ctx.fillStyle = "#dde2e6";
    ctx.fillRect(W * 0.13, 0, W * 0.24, H);
    for (const side of [1, -1] as const) {
      const uw = uOf(0.28, side) * W;
      // cheat-line under the windows
      ctx.fillStyle = livery;
      const uc = uOf(0.04, side) * W;
      ctx.fillRect(uc - 0.09 * circ, yOf(15.4), 0.18 * circ, yOf(-15.8) - yOf(15.4));
      // cabin windows
      ctx.fillStyle = "#1c2733";
      for (let x = -12.6; x < 12.8; x += 0.535) {
        if (Math.abs(x - 2.1) < 0.4 || Math.abs(x - 0.6) < 0.4) continue; // over-wing exits drawn below
        const cy = yOf(x);
        ctx.beginPath();
        ctx.roundRect(uw - 0.13 * circ, cy - 0.13 * along, 0.26 * circ, 0.26 * along, 0.1 * along);
        ctx.fill();
      }
      // doors (front L1/R1, rear L4/R4, over-wing exits)
      ctx.strokeStyle = "#9aa3ab";
      ctx.lineWidth = 3;
      const ud = uOf(0.02, side) * W;
      for (const [x, w, h] of [[14.2, 0.82, 1.85], [-15.0, 0.82, 1.85], [2.1, 0.5, 1.0], [0.6, 0.5, 1.0]] as const) {
        const ux = h > 1.5 ? ud : uw;
        ctx.beginPath();
        ctx.roundRect(ux - (h / 2) * circ, yOf(x) - (w / 2) * along, h * circ, w * along, 0.12 * along);
        ctx.stroke();
      }
    }
    // cockpit windows: wrap around the top-front
    ctx.fillStyle = "#16202b";
    const panes = [-0.92, -0.62, -0.3, 0.3, 0.62, 0.92]; // around (fraction of half-arc), symmetric
    for (const k of panes) {
      const phi = 1.5 * Math.PI + k * 0.95; // around the top (up = 270°)
      const u = phi / (Math.PI * 2);
      const x0 = 16.25 + (1 - Math.abs(k)) * 0.75;
      ctx.beginPath();
      ctx.moveTo(u * W - 0.2 * circ, yOf(x0));
      ctx.lineTo(u * W + 0.2 * circ, yOf(x0));
      ctx.lineTo(u * W + 0.17 * circ, yOf(x0 + 0.55));
      ctx.lineTo(u * W - 0.17 * circ, yOf(x0 + 0.55));
      ctx.closePath();
      ctx.fill();
    }
    // nose radome tint
    ctx.fillStyle = "#e6e9ec";
    ctx.fillRect(0, 0, W, yOf(18.2));
  });

const planform = (pts: [number, number][], depth: number, bevel = 0.06) => {
  const s = new THREE.Shape();
  pts.forEach(([x, y], i) => (i ? s.lineTo(x, y) : s.moveTo(x, y)));
  s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 2 });
  g.translate(0, 0, -depth / 2);
  return g;
};

const nacelleGeo = () => {
  const pts = [
    [0.42, -2.3], [0.62, -2.0], [0.88, -1.2], [1.0, -0.2], [1.03, 0.8], [0.99, 1.8], [0.93, 2.2], [0.86, 2.25],
  ].map(([r, y]) => new THREE.Vector2(r, y));
  const g = new THREE.LatheGeometry(pts, 40);
  g.rotateZ(-Math.PI / 2);
  return g;
};

export const Airliner: React.FC<{ position: [number, number, number]; yaw?: number; livery?: string }> = ({ position, yaw = 0, livery = "#1f5fa8" }) => {
  const fus = useMemo(fuselageGeo, []);
  const skin = useMemo(() => skinTex(livery), [livery]);
  const wing = useMemo(() => planform([[3.2, 0], [-5.46, 17], [-7.0, 17], [-4.3, 6], [-3.4, 0]], 0.3, 0.08), []);
  const hstab = useMemo(() => planform([[0, 0], [-3.1, 6.1], [-4.5, 6.1], [-3.9, 0]], 0.18), []);
  const fin = useMemo(() => planform([[0, 0], [-4.7, 6.0], [-6.7, 6.0], [-6.3, 0]], 0.28), []);
  const winglet = useMemo(() => planform([[0, 0], [-0.9, 2.3], [-1.5, 2.3], [-1.6, 0]], 0.1, 0.03), []);
  const nac = useMemo(nacelleGeo, []);
  const white = <meshStandardMaterial color="#eef1f4" roughness={0.38} metalness={0.15} side={THREE.DoubleSide} />;
  const grey = <meshStandardMaterial color="#c9ced3" roughness={0.45} metalness={0.25} side={THREE.DoubleSide} />;
  const dark = <meshStandardMaterial color="#20262d" roughness={0.6} />;
  const tyre = <meshStandardMaterial color="#1b1d20" roughness={0.9} />;
  const yFin = 1.25 + camber(-15);
  return (
    <group position={position} rotation={[0, yaw, 0]}>
      <group position={[0, 3.6, 0]}>
        {/* fuselage */}
        <mesh geometry={fus} castShadow receiveShadow>
          <meshStandardMaterial map={skin} roughness={0.35} metalness={0.12} />
        </mesh>
        {/* wing-to-body fairing */}
        <mesh position={[-0.6, -1.45, 0]} scale={[5.2, 0.7, 1.75]} castShadow>
          <sphereGeometry args={[1, 32, 16]} />
          <meshStandardMaterial color="#e3e7ea" roughness={0.4} />
        </mesh>
        {/* wings + engines + main gear (mirrored) */}
        {[1, -1].map((s) => (
          <group key={s} scale={[1, 1, s]}>
            <group position={[0, -1.15, 1.4]} rotation={[-0.09, 0, 0]}>
              <mesh geometry={wing} rotation={[Math.PI / 2, 0, 0]} castShadow receiveShadow>
                {grey}
              </mesh>
              {/* sharklet */}
              <mesh geometry={winglet} position={[-5.5, 0.1, 17]} castShadow>
                {grey}
              </mesh>
              {/* pylon */}
              <mesh position={[1.6, -0.55, 4.3]} castShadow>
                <boxGeometry args={[3.6, 0.9, 0.32]} />
                {white}
              </mesh>
              {/* engine nacelle */}
              <group position={[1.9, -1.35, 4.3]}>
                <mesh geometry={nac} castShadow>
                  <meshStandardMaterial color="#e9ecef" roughness={0.35} metalness={0.2} side={THREE.DoubleSide} />
                </mesh>
                <mesh position={[1.95, 0, 0]} rotation={[0, Math.PI / 2, 0]}>
                  <circleGeometry args={[0.84, 32]} />
                  {dark}
                </mesh>
                <mesh position={[2.15, 0, 0]} rotation={[0, 0, -Math.PI / 2]}>
                  <coneGeometry args={[0.28, 0.6, 20]} />
                  <meshStandardMaterial color="#d7dbe0" roughness={0.3} metalness={0.5} />
                </mesh>
                <mesh position={[-2.35, 0, 0]} rotation={[0, 0, Math.PI / 2]}>
                  <coneGeometry args={[0.4, 0.8, 20]} />
                  <meshStandardMaterial color="#7d848b" roughness={0.5} metalness={0.4} />
                </mesh>
              </group>
            </group>
            {/* main gear */}
            <group position={[-1.6, 0, 3.8]}>
              <mesh position={[0, -2.4, 0]}>
                <cylinderGeometry args={[0.13, 0.13, 2.2, 10]} />
                <meshStandardMaterial color="#9aa1a8" roughness={0.4} metalness={0.5} />
              </mesh>
              {[-0.42, 0.42].map((dz) => (
                <mesh key={dz} position={[0, -3.02, dz]} rotation={[Math.PI / 2, 0, 0]} castShadow>
                  <cylinderGeometry args={[0.58, 0.58, 0.36, 24]} />
                  {tyre}
                </mesh>
              ))}
            </group>
            {/* horizontal stabiliser */}
            <group position={[-14.4, 0.55 + camber(-15.5), 0.25]} rotation={[-0.1, 0, 0]}>
              <mesh geometry={hstab} rotation={[Math.PI / 2, 0, 0]} castShadow>
                {grey}
              </mesh>
            </group>
          </group>
        ))}
        {/* vertical fin in livery colour */}
        <mesh geometry={fin} position={[-12.6, yFin, 0]} castShadow>
          <meshStandardMaterial color={livery} roughness={0.4} metalness={0.1} />
        </mesh>
        {/* nose gear */}
        <group position={[14.3, 0, 0]}>
          <mesh position={[0, -2.55, 0]}>
            <cylinderGeometry args={[0.1, 0.1, 1.7, 10]} />
            <meshStandardMaterial color="#9aa1a8" roughness={0.4} metalness={0.5} />
          </mesh>
          {[-0.24, 0.24].map((dz) => (
            <mesh key={dz} position={[0, -3.22, dz]} rotation={[Math.PI / 2, 0, 0]} castShadow>
              <cylinderGeometry args={[0.38, 0.38, 0.24, 20]} />
              {tyre}
            </mesh>
          ))}
        </group>
      </group>
    </group>
  );
};

/** where the front-left (L1) door ends up in world space for a nose-in aircraft at (x, z) with yaw -90° */
export const doorWorld = (x: number, z: number): [number, number, number] => [x + 2.0, 3.7, z + 14.2];

/** apron-drive jet bridge from a rotunda at the pier face to the aircraft L1 door */
export const JetBridge: React.FC<{ rotunda: [number, number, number]; door: [number, number, number] }> = ({ rotunda, door }) => {
  const cab: [number, number, number] = [door[0] + 1.9, door[1] + 0.2, door[2]];
  const R = new THREE.Vector3(rotunda[0], rotunda[1] + 5, rotunda[2]);
  const C = new THREE.Vector3(cab[0] + 1.4, cab[1] + 0.2, cab[2]);
  const d = R.clone().sub(C);
  const len = d.length();
  const mid = R.clone().add(C).multiplyScalar(0.5);
  const yaw = Math.atan2(d.x, d.z);
  const pitch = -Math.asin(d.y / len);
  const glass = <meshStandardMaterial color="#26394b" roughness={0.15} metalness={0.5} />;
  return (
    <group>
      {/* rotunda */}
      <mesh position={[rotunda[0], rotunda[1] + 5, rotunda[2]]} castShadow>
        <cylinderGeometry args={[2.2, 2.2, 3.4, 28]} />
        <meshStandardMaterial color="#e9ecee" roughness={0.45} />
      </mesh>
      <mesh position={[rotunda[0], rotunda[1] + 1.65, rotunda[2]]} castShadow>
        <cylinderGeometry args={[0.6, 0.6, 3.3, 16]} />
        <meshStandardMaterial color="#a9afb5" roughness={0.5} />
      </mesh>
      {/* telescopic tunnel: two sections */}
      <group position={mid.toArray()} rotation={new THREE.Euler(pitch, yaw, 0, "YXZ")}>
        <mesh castShadow receiveShadow position={[0, 0, len * 0.22]}>
          <boxGeometry args={[2.9, 3.0, len * 0.56]} />
          <meshStandardMaterial color="#eceff1" roughness={0.4} metalness={0.2} />
        </mesh>
        <mesh castShadow receiveShadow position={[0, -0.05, -len * 0.25]}>
          <boxGeometry args={[2.7, 2.8, len * 0.52]} />
          <meshStandardMaterial color="#e2e6e9" roughness={0.4} metalness={0.2} />
        </mesh>
        {/* window band */}
        <mesh position={[0, 0.35, len * 0.22]}>
          <boxGeometry args={[3.1, 0.75, len * 0.5]} />
          {glass}
        </mesh>
        <mesh position={[0, 0.3, -len * 0.25]}>
          <boxGeometry args={[2.9, 0.7, len * 0.46]} />
          {glass}
        </mesh>
      </group>
      {/* cab + bellows against the fuselage */}
      <mesh position={[cab[0] + 0.6, cab[1] + 0.2, cab[2]]} castShadow>
        <boxGeometry args={[2.4, 3.1, 3.3]} />
        <meshStandardMaterial color="#e6e9ec" roughness={0.45} />
      </mesh>
      <mesh position={[cab[0] - 0.85, cab[1] + 0.2, cab[2]]} castShadow>
        <boxGeometry args={[0.7, 2.7, 2.6]} />
        <meshStandardMaterial color="#2c3238" roughness={0.8} />
      </mesh>
      {/* drive column + bogie */}
      <mesh position={[C.x + 2.5 * Math.sin(yaw), (C.y - 1.4) / 2, C.z + 2.5 * Math.cos(yaw)]}>
        <boxGeometry args={[0.5, C.y - 1.4, 0.5]} />
        <meshStandardMaterial color="#8d949a" roughness={0.5} />
      </mesh>
      <mesh position={[C.x + 2.5 * Math.sin(yaw), 0.55, C.z + 2.5 * Math.cos(yaw)]} castShadow>
        <boxGeometry args={[3.2, 0.7, 1.3]} />
        <meshStandardMaterial color="#3b4148" roughness={0.6} />
      </mesh>
    </group>
  );
};

/* ---------------- ground support equipment (clean, simple) ---------------- */
const Wheel: React.FC<{ p: [number, number, number]; r?: number }> = ({ p, r = 0.3 }) => (
  <mesh position={p} rotation={[Math.PI / 2, 0, 0]} castShadow>
    <cylinderGeometry args={[r, r, 0.22, 16]} />
    <meshStandardMaterial color="#1b1d20" roughness={0.9} />
  </mesh>
);
export const Tug: React.FC<{ position: [number, number, number]; yaw?: number }> = ({ position, yaw = 0 }) => (
  <group position={position} rotation={[0, yaw, 0]}>
    <mesh position={[0, 0.65, 0]} castShadow>
      <boxGeometry args={[2.6, 0.7, 1.5]} />
      <meshStandardMaterial color="#f2b705" roughness={0.5} />
    </mesh>
    <mesh position={[-0.5, 1.45, 0]} castShadow>
      <boxGeometry args={[1.0, 0.9, 1.3]} />
      <meshStandardMaterial color="#2a3540" roughness={0.3} metalness={0.3} />
    </mesh>
    {[[0.85, 0.32, 0.72], [0.85, 0.32, -0.72], [-0.85, 0.32, 0.72], [-0.85, 0.32, -0.72]].map((p, i) => (
      <Wheel key={i} p={p as [number, number, number]} r={0.32} />
    ))}
  </group>
);
export const BaggageCart: React.FC<{ position: [number, number, number]; yaw?: number; color?: string }> = ({ position, yaw = 0, color = "#2f6fb0" }) => (
  <group position={position} rotation={[0, yaw, 0]}>
    <mesh position={[0, 0.5, 0]} castShadow>
      <boxGeometry args={[2.8, 0.15, 1.5]} />
      <meshStandardMaterial color="#5b6269" roughness={0.6} />
    </mesh>
    <mesh position={[0, 1.25, 0]} castShadow>
      <boxGeometry args={[2.7, 1.35, 1.45]} />
      <meshStandardMaterial color={color} roughness={0.7} />
    </mesh>
    <mesh position={[0, 1.98, 0]} castShadow>
      <boxGeometry args={[2.85, 0.12, 1.6]} />
      <meshStandardMaterial color="#d9dde1" roughness={0.5} />
    </mesh>
    {[[0.9, 0.25, 0.65], [0.9, 0.25, -0.65], [-0.9, 0.25, 0.65], [-0.9, 0.25, -0.65]].map((p, i) => (
      <Wheel key={i} p={p as [number, number, number]} r={0.25} />
    ))}
  </group>
);
export const BeltLoader: React.FC<{ position: [number, number, number]; yaw?: number }> = ({ position, yaw = 0 }) => (
  <group position={position} rotation={[0, yaw, 0]}>
    <mesh position={[0, 0.6, 0]} castShadow>
      <boxGeometry args={[4.5, 0.6, 1.7]} />
      <meshStandardMaterial color="#f2b705" roughness={0.5} />
    </mesh>
    <mesh position={[0.4, 1.55, 0]} rotation={[0, 0, 0.32]} castShadow>
      <boxGeometry args={[6.4, 0.25, 1.0]} />
      <meshStandardMaterial color="#2b2f34" roughness={0.8} />
    </mesh>
    {[[1.6, 0.35, 0.8], [1.6, 0.35, -0.8], [-1.6, 0.35, 0.8], [-1.6, 0.35, -0.8]].map((p, i) => (
      <Wheel key={i} p={p as [number, number, number]} r={0.35} />
    ))}
  </group>
);
export const Cone: React.FC<{ position: [number, number, number] }> = ({ position }) => (
  <group position={position}>
    <mesh position={[0, 0.38, 0]} castShadow>
      <coneGeometry args={[0.2, 0.75, 16]} />
      <meshStandardMaterial color="#ff6a13" roughness={0.6} />
    </mesh>
    <mesh position={[0, 0.03, 0]}>
      <boxGeometry args={[0.45, 0.06, 0.45]} />
      <meshStandardMaterial color="#ff6a13" roughness={0.6} />
    </mesh>
  </group>
);

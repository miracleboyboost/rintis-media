import React, { useMemo } from "react";
import * as THREE from "three";

/**
 * Procedural maglev train inspired by long-nose Japanese maglev designs.
 * Train runs along +X. Ground (guideway floor) is at y=0.
 * Body width ~1.0 (z), height ~1.0 (y).
 */

const PROFILE_SEGMENTS = 40;

// cross-section profile: superellipse with flatter bottom, y in [-0.5, 0.5]
const profilePoint = (t: number) => {
  const n = 2.8;
  const c = Math.cos(t);
  const s = Math.sin(t);
  const x = Math.sign(c) * Math.pow(Math.abs(c), 2 / n) * 0.5;
  let y = Math.sign(s) * Math.pow(Math.abs(s), 2 / n) * 0.5;
  if (y < -0.42) y = -0.42 - (y + 0.42) * 0.25; // flatten underside
  return [x, y] as const;
};

type Station = { x: number; w: number; h: number };

const buildLoft = (stations: Station[], kind: "lead" | "mid") => {
  const positions: number[] = [];
  const colors: number[] = [];
  const indices: number[] = [];
  const white = new THREE.Color("#eef2f8");
  const blue = new THREE.Color("#1d4fd8");
  const glass = new THREE.Color("#0b1220");
  const grey = new THREE.Color("#9aa6b8");
  const total = stations[stations.length - 1].x;

  stations.forEach((st) => {
    const yOff = 0.5 * st.h - 0.5; // keep bottom flat at -0.5
    for (let i = 0; i <= PROFILE_SEGMENTS; i++) {
      const t = (i / PROFILE_SEGMENTS) * Math.PI * 2;
      const [pz, py] = profilePoint(t);
      positions.push(st.x, py * st.h + yOff + 0.5, pz * st.w);
      // livery
      let col = white;
      const yn = py; // normalized profile height
      if (yn > -0.12 && yn < -0.02) col = blue; // blue band
      if (yn < -0.36) col = grey; // underbody skirt
      if (kind === "lead") {
        const u = st.x / total;
        // cockpit window on the nose top
        if (u > 0.5 && u < 0.62 && yn > 0.12 && Math.abs(pz) < 0.44) col = glass;
      }
      colors.push(col.r, col.g, col.b);
    }
  });
  const ring = PROFILE_SEGMENTS + 1;
  for (let s = 0; s < stations.length - 1; s++) {
    for (let i = 0; i < PROFILE_SEGMENTS; i++) {
      const a = s * ring + i;
      const b = (s + 1) * ring + i;
      indices.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  // end caps (triangle fans)
  [0, stations.length - 1].forEach((si, k) => {
    const st = stations[si];
    const base = si * ring;
    const c = positions.length / 3;
    positions.push(st.x, 0.5 * st.h - 0.5 + 0.5, 0);
    colors.push(grey.r, grey.g, grey.b);
    for (let i = 0; i < PROFILE_SEGMENTS; i++) {
      if (k === 0) indices.push(c, base + i + 1, base + i);
      else indices.push(c, base + i, base + i + 1);
    }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  g.setIndex(indices);
  g.computeVertexNormals();
  return g;
};

const leadStations = (len: number, noseLen: number): Station[] => {
  const st: Station[] = [{ x: 0, w: 0.92, h: 0.95 }];
  const bodyLen = len - noseLen;
  st.push({ x: 0.15, w: 1, h: 1 });
  st.push({ x: bodyLen, w: 1, h: 1 });
  const steps = 36;
  for (let i = 1; i <= steps; i++) {
    const u = i / steps;
    const w = Math.max(0.05, Math.pow(1 - Math.pow(u, 2.2), 0.55));
    const h = Math.max(0.12, Math.pow(1 - Math.pow(u, 1.4), 0.9) * 0.95 + 0.05 * (1 - u));
    st.push({ x: bodyLen + u * noseLen, w, h });
  }
  return st;
};

const midStations = (len: number): Station[] => [
  { x: 0, w: 0.9, h: 0.94 },
  { x: 0.15, w: 1, h: 1 },
  { x: len - 0.15, w: 1, h: 1 },
  { x: len, w: 0.9, h: 0.94 },
];

const WindowStrip: React.FC<{ from: number; to: number; glow: number }> = ({
  from,
  to,
  glow,
}) => {
  const count = Math.floor((to - from) / 0.42);
  return (
    <>
      {[-1, 1].map((side) =>
        new Array(count).fill(0).map((_, i) => (
          <mesh
            key={`${side}-${i}`}
            position={[from + 0.2 + i * 0.42, 0.62, side * 0.5]}
          >
            <boxGeometry args={[0.26, 0.16, 0.02]} />
            <meshStandardMaterial
              color="#0a1424"
              emissive="#9fe8ff"
              emissiveIntensity={glow}
              toneMapped={false}
            />
          </mesh>
        )),
      )}
    </>
  );
};

export type TrainProps = {
  cars?: number;
  /** hover height above floor (in units; 0.1 ~ 10 cm-ish exaggerated) */
  hover?: number;
  /** 0..1 – show wheels */
  wheels?: number;
  /** wheel rotation angle */
  wheelSpin?: number;
  /** 0..1 – underbody magnet glow */
  magnetGlow?: number;
  windowGlow?: number;
  /** show superconducting magnet boxes on sides */
  showMagnets?: number;
  /** 0..1 – make body see-through (x-ray) */
  xray?: number;
  /** render a single middle car centered at origin */
  only?: "mid";
};

export const CAR_LEN = 6;
export const LEAD_LEN = 9;

export const Train: React.FC<TrainProps> = ({
  cars = 3,
  hover = 0.12,
  wheels = 0,
  wheelSpin = 0,
  magnetGlow = 0.6,
  windowGlow = 1.6,
  showMagnets = 0,
  xray = 0,
  only,
}) => {
  const leadGeo = useMemo(() => buildLoft(leadStations(LEAD_LEN, 5), "lead"), []);
  const midGeo = useMemo(() => buildLoft(midStations(CAR_LEN), "mid"), []);
  const bodyMat = useMemo(
    () =>
      new THREE.MeshPhysicalMaterial({
        vertexColors: true,
        metalness: 0.35,
        roughness: 0.22,
        clearcoat: 1,
        clearcoatRoughness: 0.08,
        transparent: true,
        side: THREE.DoubleSide,
      }),
    [],
  );
  bodyMat.opacity = 1 - xray * 0.82;
  bodyMat.depthWrite = xray < 0.5;

  const gap = 0.12;
  // car layout: lead (front, nose +X) at origin, mids behind, tail car mirrored
  const segments: { x: number; type: "lead" | "mid" | "tail" }[] = [];
  if (only === "mid") {
    segments.push({ x: -CAR_LEN / 2, type: "mid" });
  } else {
    segments.push({ x: 0, type: "lead" });
    let cursor = -gap;
    for (let i = 0; i < cars - 2; i++) {
      cursor -= CAR_LEN;
      segments.push({ x: cursor, type: "mid" });
      cursor -= gap;
    }
    if (cars >= 2) {
      segments.push({ x: cursor, type: "tail" });
    }
  }

  return (
    <group position={[0, hover, 0]}>
      {segments.map((s, i) => {
        const len = s.type === "mid" ? CAR_LEN : LEAD_LEN;
        const bodyStart = s.type === "tail" ? -LEAD_LEN + 0.2 : 0;
        return (
          <group key={i} position={[s.x, 0, 0]}>
            {s.type === "tail" ? (
              <mesh geometry={leadGeo} material={bodyMat} scale={[-1, 1, 1]} castShadow />
            ) : (
              <mesh geometry={s.type === "mid" ? midGeo : leadGeo} material={bodyMat} castShadow />
            )}
            {s.type === "tail" ? (
              <WindowStrip from={-3.9} to={-0.3} glow={windowGlow} />
            ) : (
              <WindowStrip from={0.2} to={s.type === "mid" ? CAR_LEN - 0.3 : 3.9} glow={windowGlow} />
            )}
            {/* underbody magnet glow strip */}
            <mesh
              position={[
                s.type === "tail" ? -len / 2 + 0.5 : len / 2 - (s.type === "lead" ? 1.2 : 0),
                0.02,
                0,
              ]}
              rotation={[-Math.PI / 2, 0, 0]}
            >
              <planeGeometry args={[s.type === "mid" ? CAR_LEN - 0.6 : 5.5, 0.8]} />
              <meshBasicMaterial
                color="#22e4ff"
                transparent
                opacity={magnetGlow}
                toneMapped={false}
                side={THREE.DoubleSide}
              />
            </mesh>
            {/* side superconducting magnets */}
            {showMagnets > 0.01 &&
              [-1, 1].map((side) =>
                [0.8, 2.6].map((bx) => (
                  <mesh
                    key={`${side}-${bx}`}
                    position={[
                      s.type === "tail" ? -bx - 0.6 : bx + 0.2,
                      0.22,
                      side * (0.5 + 0.06 * showMagnets),
                    ]}
                  >
                    <boxGeometry args={[1.2, 0.26, 0.1]} />
                    <meshStandardMaterial
                      color="#a8f4ff"
                      emissive="#3fd8ff"
                      emissiveIntensity={2.5 * showMagnets}
                      toneMapped={false}
                    />
                  </mesh>
                )),
              )}
            {/* wheels */}
            {wheels > 0.01 &&
              [0.9, len - 1.3].map((wx) =>
                [-1, 1].map((side) => (
                  <group
                    key={`${wx}-${side}`}
                    position={[
                      s.type === "tail" ? -wx : wx,
                      -0.1 * wheels + 0.02,
                      side * 0.32,
                    ]}
                    scale={wheels}
                  >
                    <mesh rotation={[Math.PI / 2, 0, -wheelSpin]}>
                      <cylinderGeometry args={[0.16, 0.16, 0.1, 24]} />
                      <meshStandardMaterial color="#1a1d24" roughness={0.9} />
                    </mesh>
                    <mesh rotation={[Math.PI / 2, 0, -wheelSpin]} position={[0, 0, side * 0.055]}>
                      <cylinderGeometry args={[0.07, 0.07, 0.02, 6]} />
                      <meshStandardMaterial color="#c9d2e0" metalness={0.8} roughness={0.3} />
                    </mesh>
                  </group>
                )),
              )}
            {/* tail lights / head lights */}
            {s.type !== "mid" && (
              <mesh position={[s.type === "tail" ? -LEAD_LEN + 0.05 : LEAD_LEN - 0.05, 0.12, 0]}>
                <sphereGeometry args={[0.05, 12, 12]} />
                <meshBasicMaterial
                  color={s.type === "tail" ? "#ff3355" : "#ffffff"}
                  toneMapped={false}
                />
              </mesh>
            )}
            {bodyStart === 0 ? null : null}
          </group>
        );
      })}
      <pointLight position={[2, -0.05, 0]} color="#22e4ff" intensity={6 * magnetGlow} distance={4} />
    </group>
  );
};

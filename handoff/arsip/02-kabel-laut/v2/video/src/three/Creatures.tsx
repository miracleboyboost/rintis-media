import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { rand } from "../theme";

/* ======================= rising bubbles (metres) ======================= */
export const Bubbles: React.FC<{ t: number; center: [number, number, number]; n?: number; box?: [number, number, number]; size?: number; speed?: number }> = ({ t, center, n = 140, box = [6, 10, 6], size = 0.05, speed = 1.2 }) => {
  const { mesh } = useMemo(() => {
    const geo = new THREE.SphereGeometry(1, 16, 12);
    const mat = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: {},
      vertexShader: `varying vec3 vN; varying vec3 vV; void main(){ vec4 mv = modelViewMatrix * instanceMatrix * vec4(position,1.0); vN = normalize(normalMatrix * mat3(instanceMatrix) * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `varying vec3 vN; varying vec3 vV; void main(){ float f = 1.0 - abs(dot(normalize(vN), normalize(vV))); float rim = pow(f, 2.2);
        float spec = pow(max(0.0, dot(normalize(vN), normalize(vec3(-0.3, 0.8, 0.5)))), 40.0);
        gl_FragColor = vec4(vec3(0.85, 0.97, 1.0), clamp(rim * 0.85 + spec * 0.9 + 0.04, 0.0, 1.0)); }`,
    });
    const mesh = new THREE.InstancedMesh(geo, mat, n);
    mesh.frustumCulled = false;
    return { mesh };
  }, [n]);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    for (let i = 0; i < n; i++) {
      const s = size * (0.35 + rand(i + 7) ** 2 * 1.6);
      const y = (((rand(i + 3) * box[1] + t * speed * (0.7 + rand(i + 9) * 0.6)) % box[1]) + box[1]) % box[1];
      const x = (rand(i) - 0.5) * box[0] + Math.sin(t * 3 + i) * 0.04;
      const z = (rand(i + 5) - 0.5) * box[2] + Math.cos(t * 2.6 + i) * 0.04;
      m.makeScale(s, s * 0.85, s);
      m.setPosition(center[0] + x, center[1] - box[1] / 2 + y, center[2] + z);
      mesh.setMatrixAt(i, m);
    }
    mesh.instanceMatrix.needsUpdate = true;
  });
  return <primitive object={mesh} />;
};

/* ======================= shark (metres, nose at +x) ======================= */
const NU = 64;
const NA = 28;
const sharkProfile = (u: number) => {
  const base = Math.sin(Math.PI * Math.min(1, u / 0.985) ** 0.62);
  return { h: 0.27 * base * (1 - 0.55 * u), w: 0.205 * base * (1 - 0.62 * u) };
};
export const Shark: React.FC<{ t: number; position: [number, number, number]; yaw?: number; length?: number; swim?: number }> = ({ t, position, yaw = 0, length = 2.6, swim = 1 }) => {
  const L = length;
  const bend = (u: number) => 0.2 * Math.sin(u * 5.2 - t * 6.5 * swim) * u ** 1.7 * (L / 2.6);
  const { geo, colors } = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array((NU + 1) * (NA + 1) * 3);
    const col: number[] = [];
    const idx: number[] = [];
    const top = new THREE.Color("#66747c");
    const belly = new THREE.Color("#e7e9e6");
    for (let i = 0; i <= NU; i++)
      for (let j = 0; j <= NA; j++) {
        const a = (j / NA) * Math.PI * 2;
        const s = Math.sin(a);
        const k = THREE.MathUtils.smoothstep(s, -0.35, 0.15);
        const c = belly.clone().lerp(top, k);
        col.push(c.r, c.g, c.b);
      }
    for (let i = 0; i < NU; i++)
      for (let j = 0; j < NA; j++) {
        const a = i * (NA + 1) + j;
        const b = a + NA + 1;
        idx.push(a, a + 1, b, b, a + 1, b + 1);
      }
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
    g.setIndex(idx);
    return { geo: g, colors: col };
  }, []);
  useLayoutEffect(() => {
    const p = geo.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i <= NU; i++) {
      const u = i / NU;
      const { h, w } = sharkProfile(u);
      const x = (0.5 - u) * L;
      const nose = Math.max(0, 0.12 - u) * 0.6;
      for (let j = 0; j <= NA; j++) {
        const a = (j / NA) * Math.PI * 2;
        const s = Math.sin(a);
        const y = s * h * (s < 0 ? 0.78 : 1) * (L / 2.6) - nose * 0.4;
        const z = Math.cos(a) * w * (L / 2.6) + bend(u);
        p.setXYZ(i * (NA + 1) + j, x, y, z);
      }
    }
    p.needsUpdate = true;
    geo.computeVertexNormals();
    geo.computeBoundingSphere();
  });
  const mat = useMemo(() => new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.05 }), []);
  const finMat = useMemo(() => new THREE.MeshStandardMaterial({ color: "#5f6d75", roughness: 0.6, side: THREE.DoubleSide }), []);
  const fin = (pts: [number, number][], depth = 0.02) => {
    const s = new THREE.Shape();
    s.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) s.lineTo(pts[i][0], pts[i][1]);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelThickness: 0.008, bevelSize: 0.008, bevelSegments: 1 });
    g.translate(0, 0, -depth / 2);
    return g;
  };
  const fins = useMemo(
    () => ({
      dorsal: fin([
        [0.18, 0],
        [-0.1, 0.36],
        [-0.2, 0.34],
        [-0.16, 0.06],
        [-0.26, 0],
      ]),
      second: fin([
        [0.05, 0],
        [-0.06, 0.1],
        [-0.12, 0.09],
        [-0.1, 0],
      ]),
      caudal: fin([
        [0.06, 0.02],
        [-0.24, 0.5],
        [-0.33, 0.48],
        [-0.16, 0.05],
        [-0.22, -0.24],
        [-0.15, -0.25],
        [0.04, -0.03],
      ]),
      pect: fin([
        [0.1, 0],
        [-0.2, -0.38],
        [-0.28, -0.36],
        [-0.12, 0],
      ]),
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );
  const at = (u: number, yy: number, zz = 0): [number, number, number] => [(0.5 - u) * L, yy, zz + bend(u)];
  const slope = (u: number) => Math.atan2(bend(Math.min(1, u + 0.02)) - bend(Math.max(0, u - 0.02)), 0.04 * L);
  const sc = L / 2.6;
  return (
    <group position={position} rotation={[0, yaw, 0]}>
      <mesh geometry={geo} material={mat} castShadow />
      <mesh geometry={fins.dorsal} material={finMat} position={at(0.4, sharkProfile(0.4).h * sc * 0.92)} scale={sc} rotation={[0, slope(0.4), 0]} />
      <mesh geometry={fins.second} material={finMat} position={at(0.76, sharkProfile(0.76).h * sc * 0.9)} scale={sc} rotation={[0, slope(0.76), 0]} />
      <mesh geometry={fins.second} material={finMat} position={at(0.78, -sharkProfile(0.78).h * sc * 0.7)} scale={[sc, -sc, sc]} rotation={[0, slope(0.78), 0]} />
      <mesh geometry={fins.caudal} material={finMat} position={at(0.985, 0)} scale={sc} rotation={[0, slope(0.98) * 1.4, 0]} />
      {[-1, 1].map((s) => (
        <mesh key={s} geometry={fins.pect} material={finMat} position={at(0.3, -sharkProfile(0.3).h * sc * 0.55, s * sharkProfile(0.3).w * sc * 0.85)} scale={sc} rotation={[s * 0.55, slope(0.3), 0]} />
      ))}
      {[-1, 1].map((s) => (
        <mesh key={`e${s}`} position={at(0.085, 0.045 * sc, s * sharkProfile(0.085).w * sc * 0.92)}>
          <sphereGeometry args={[0.018 * sc, 10, 8]} />
          <meshStandardMaterial color="#050505" roughness={0.1} />
        </mesh>
      ))}
      {colors.length < 0 ? null : null}
    </group>
  );
};

/* ======================= low-poly people ======================= */
const Limb: React.FC<{ from: THREE.Vector3; to: THREE.Vector3; r: number; mat: THREE.Material }> = ({ from, to, r, mat }) => {
  const d = to.clone().sub(from);
  const len = d.length();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
  const mid = from.clone().add(to).multiplyScalar(0.5);
  return (
    <mesh position={mid} quaternion={q} material={mat} castShadow>
      <capsuleGeometry args={[r, Math.max(0.01, len - r), 6, 12]} />
    </mesh>
  );
};

/** simple humanoid: pelvis at origin, +y up, facing +z. Pose angles in radians. */
export const Person: React.FC<{
  position: [number, number, number];
  rotation?: [number, number, number];
  scale?: number;
  suit?: string;
  skin?: string;
  helmet?: string | null;
  vest?: boolean;
  diver?: boolean;
  legSwing?: number;
  armSwing?: number;
  armReach?: number;
  kneeBend?: number;
}> = ({ position, rotation = [0, 0, 0], scale = 1, suit = "#e8742a", skin = "#c98d64", helmet = "#f4f4f0", vest = false, diver = false, legSwing = 0, armSwing = 0, armReach = 0, kneeBend = 0.1 }) => {
  const m = useMemo(
    () => ({
      suit: new THREE.MeshStandardMaterial({ color: suit, roughness: diver ? 0.45 : 0.8 }),
      skin: new THREE.MeshStandardMaterial({ color: skin, roughness: 0.7 }),
      helm: new THREE.MeshStandardMaterial({ color: helmet ?? "#fff", roughness: 0.35 }),
      vest: new THREE.MeshStandardMaterial({ color: "#d7f24a", roughness: 0.6, emissive: "#3a4a00", emissiveIntensity: 0.2 }),
      boot: new THREE.MeshStandardMaterial({ color: "#2a2623", roughness: 0.8 }),
      tank: new THREE.MeshStandardMaterial({ color: "#f2c21b", metalness: 0.3, roughness: 0.35 }),
      fin: new THREE.MeshStandardMaterial({ color: "#1a1c1f", roughness: 0.4 }),
      glass: new THREE.MeshPhysicalMaterial({ color: "#88b8d0", roughness: 0.05, metalness: 0.2, transparent: true, opacity: 0.7 }),
    }),
    [suit, skin, helmet, diver],
  );
  const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  const hipL = V(-0.1, 0, 0);
  const hipR = V(0.1, 0, 0);
  const leg = (hip: THREE.Vector3, sw: number) => {
    const knee = hip.clone().add(V(0, -0.44 * Math.cos(sw), 0.44 * Math.sin(sw)));
    const ka = sw - kneeBend;
    const ankle = knee.clone().add(V(0, -0.42 * Math.cos(ka), 0.42 * Math.sin(ka) - 0.0));
    return { knee, ankle };
  };
  const lL = leg(hipL, legSwing);
  const lR = leg(hipR, -legSwing);
  const shL = V(-0.21, 0.55, 0);
  const shR = V(0.21, 0.55, 0);
  const arm = (sh: THREE.Vector3, sw: number, side: number) => {
    const elbow = sh.clone().add(V(side * 0.05, -0.3 * Math.cos(sw + armReach), 0.3 * Math.sin(sw + armReach)));
    const hand = elbow.clone().add(V(0, -0.28 * Math.cos(sw + armReach * 1.4 + 0.3), 0.28 * Math.sin(sw + armReach * 1.4 + 0.3)));
    return { elbow, hand };
  };
  const aL = arm(shL, armSwing, -1);
  const aR = arm(shR, -armSwing, 1);
  return (
    <group position={position} rotation={rotation} scale={scale}>
      {/* torso */}
      <mesh position={[0, 0.3, 0]} material={m.suit} castShadow>
        <capsuleGeometry args={[0.17, 0.42, 6, 14]} />
      </mesh>
      {vest ? (
        <mesh position={[0, 0.34, 0]} material={m.vest}>
          <capsuleGeometry args={[0.18, 0.3, 6, 14]} />
        </mesh>
      ) : null}
      {/* head */}
      <mesh position={[0, 0.83, 0]} material={m.skin} castShadow>
        <sphereGeometry args={[0.115, 20, 16]} />
      </mesh>
      {helmet && !diver ? (
        <mesh position={[0, 0.88, 0]} material={m.helm} castShadow>
          <sphereGeometry args={[0.13, 20, 12, 0, Math.PI * 2, 0, Math.PI * 0.55]} />
        </mesh>
      ) : null}
      {diver ? (
        <>
          <mesh position={[0, 0.85, 0]} material={m.suit}>
            <sphereGeometry args={[0.123, 20, 16]} />
          </mesh>
          <mesh position={[0, 0.84, 0.1]} material={m.glass}>
            <boxGeometry args={[0.17, 0.08, 0.05]} />
          </mesh>
          <mesh position={[0, 0.42, -0.21]} rotation={[0.05, 0, 0]} material={m.tank} castShadow>
            <capsuleGeometry args={[0.09, 0.5, 6, 14]} />
          </mesh>
          <mesh position={[0, 0.76, 0.13]} material={m.fin}>
            <sphereGeometry args={[0.035, 10, 8]} />
          </mesh>
        </>
      ) : null}
      {/* legs */}
      <Limb from={hipL} to={lL.knee} r={0.075} mat={m.suit} />
      <Limb from={lL.knee} to={lL.ankle} r={0.065} mat={m.suit} />
      <Limb from={hipR} to={lR.knee} r={0.075} mat={m.suit} />
      <Limb from={lR.knee} to={lR.ankle} r={0.065} mat={m.suit} />
      {[lL, lR].map((l, i) =>
        diver ? (
          <mesh key={i} position={[l.ankle.x, l.ankle.y - 0.16, l.ankle.z + 0.02]} rotation={[0.15, 0, 0]} material={m.fin} castShadow>
            <boxGeometry args={[0.16, 0.4, 0.025]} />
          </mesh>
        ) : (
          <mesh key={i} position={[l.ankle.x, l.ankle.y - 0.04, l.ankle.z + 0.05]} material={m.boot} castShadow>
            <boxGeometry args={[0.11, 0.08, 0.24]} />
          </mesh>
        ),
      )}
      {/* arms */}
      <Limb from={shL} to={aL.elbow} r={0.06} mat={m.suit} />
      <Limb from={aL.elbow} to={aL.hand} r={0.052} mat={m.suit} />
      <Limb from={shR} to={aR.elbow} r={0.06} mat={m.suit} />
      <Limb from={aR.elbow} to={aR.hand} r={0.052} mat={m.suit} />
      {[aL.hand, aR.hand].map((h, i) => (
        <mesh key={i} position={h} material={diver ? m.suit : m.skin}>
          <sphereGeometry args={[0.05, 10, 8]} />
        </mesh>
      ))}
    </group>
  );
};

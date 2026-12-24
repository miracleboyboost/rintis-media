import React, { useMemo } from "react";
import * as THREE from "three";
import { BED, CREST, SLOPE, TOE_Z, WL, concreteTex, fbm, useImgTex } from "./DamWorld";
import { rand } from "../theme";

/* =================== FIGURE SKATER (mannequin) =================== */
const skin = "#e9dccb";
const dress = "#b3263a";
const Limb: React.FC<{ len: number; r: number; color: string }> = ({ len, r, color }) => (
  <mesh position={[0, -len / 2, 0]} castShadow>
    <capsuleGeometry args={[r, len - 2 * r, 6, 16]} />
    <meshStandardMaterial color={color} roughness={0.55} />
  </mesh>
);

/** arms: 0 = tucked overhead, 1 = stretched out horizontally */
export const Skater: React.FC<{ spin: number; arms: number }> = ({ spin, arms }) => {
  const a = THREE.MathUtils.degToRad(170 - arms * 80); // angle from hanging-down
  return (
    <group rotation={[0, spin, 0]}>
      {/* skating leg + blade */}
      <group position={[0.05, 0.95, 0]}>
        <Limb len={0.9} r={0.065} color={skin} />
      </group>
      <mesh position={[0.05, 0.05, 0.04]} castShadow>
        <boxGeometry args={[0.09, 0.12, 0.28]} />
        <meshStandardMaterial color="#f4f4f4" roughness={0.4} />
      </mesh>
      <mesh position={[0.05, -0.02, 0.04]}>
        <boxGeometry args={[0.012, 0.04, 0.3]} />
        <meshStandardMaterial color="#c9ced3" metalness={0.9} roughness={0.2} />
      </mesh>
      {/* free leg bent back */}
      <group position={[-0.07, 0.95, 0]} rotation={[0.9, 0, 0.15]}>
        <Limb len={0.5} r={0.065} color={skin} />
        <group position={[0, -0.48, 0]} rotation={[-1.4, 0, 0]}>
          <Limb len={0.45} r={0.055} color={skin} />
        </group>
      </group>
      {/* skirt */}
      <mesh position={[0, 0.98, 0]} castShadow>
        <coneGeometry args={[0.3, 0.3, 32, 1, true]} />
        <meshStandardMaterial color={dress} roughness={0.6} side={THREE.DoubleSide} />
      </mesh>
      {/* torso */}
      <mesh position={[0, 1.25, 0]} castShadow>
        <capsuleGeometry args={[0.15, 0.32, 8, 20]} />
        <meshStandardMaterial color={dress} roughness={0.6} />
      </mesh>
      {/* neck + head + hair bun (gives orientation cue) */}
      <mesh position={[0, 1.55, 0]}>
        <cylinderGeometry args={[0.045, 0.05, 0.1, 12]} />
        <meshStandardMaterial color={skin} roughness={0.55} />
      </mesh>
      <mesh position={[0, 1.69, 0.01]} castShadow>
        <sphereGeometry args={[0.105, 24, 18]} />
        <meshStandardMaterial color={skin} roughness={0.55} />
      </mesh>
      <mesh position={[0, 1.73, -0.1]} castShadow>
        <sphereGeometry args={[0.06, 16, 12]} />
        <meshStandardMaterial color="#3a2a22" roughness={0.7} />
      </mesh>
      {[-1, 1].map((s) => (
        <group key={s} position={[s * 0.2, 1.43, 0]} rotation={[0, 0, s * a]}>
          <Limb len={0.62} r={0.045} color={skin} />
        </group>
      ))}
    </group>
  );
};

export const IceRink: React.FC = () => {
  const tex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = c.height = 1024;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#e9eff3";
    ctx.fillRect(0, 0, 1024, 1024);
    for (let i = 0; i < 260; i++) {
      ctx.strokeStyle = `rgba(150,165,178,${0.05 + rand(i) * 0.12})`;
      ctx.lineWidth = 1 + rand(i + 9) * 2;
      ctx.beginPath();
      const cx = 512 + (rand(i + 1) - 0.5) * 300;
      const cy = 512 + (rand(i + 2) - 0.5) * 300;
      ctx.arc(cx, cy, 60 + rand(i + 3) * 420, rand(i + 4) * 6, rand(i + 4) * 6 + 0.5 + rand(i + 5) * 2.5);
      ctx.stroke();
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 16;
    return t;
  }, []);
  return (
    <>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <circleGeometry args={[30, 96]} />
        <meshStandardMaterial map={tex} roughness={0.12} metalness={0} envMapIntensity={0.6} />
      </mesh>
      <mesh position={[0, 0.55, 0]}>
        <cylinderGeometry args={[30.2, 30.2, 1.1, 128, 1, true]} />
        <meshStandardMaterial color="#e9edf0" roughness={0.4} side={THREE.BackSide} />
      </mesh>
      <mesh position={[0, 1.12, 0]}>
        <torusGeometry args={[30.2, 0.08, 8, 160]} />
        <meshStandardMaterial color="#2f6fd6" roughness={0.5} />
      </mesh>
    </>
  );
};

/* =================== CUTAWAY: intake -> penstock -> turbine -> generator =================== */
export const TURB = { z: TOE_Z + 22, y: -22 };
const penPath = () =>
  new THREE.CatmullRomCurve3([
    new THREE.Vector3(0, 72, -10),
    new THREE.Vector3(0, 72, 12),
    new THREE.Vector3(0, 68, 24),
    new THREE.Vector3(0, 40, 62),
    new THREE.Vector3(0, 5, 96),
    new THREE.Vector3(0, -16, TURB.z - 26),
    new THREE.Vector3(0, TURB.y, TURB.z - 11),
  ]);
const draftPath = () =>
  new THREE.CatmullRomCurve3([
    new THREE.Vector3(0, TURB.y - 4, TURB.z),
    new THREE.Vector3(0, TURB.y - 12, TURB.z + 4),
    new THREE.Vector3(0, TURB.y - 13, TURB.z + 20),
    new THREE.Vector3(0, -12, TURB.z + 48),
  ]);

const flowTex = () => {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 64;
  const ctx = c.getContext("2d")!;
  const img = ctx.createImageData(512, 64);
  for (let y = 0; y < 64; y++)
    for (let x = 0; x < 512; x++) {
      const i = (y * 512 + x) * 4;
      const v = fbm(x / 26, y / 6, 4);
      const s = Math.pow(Math.max(0, v - 0.45) * 1.8, 1.5);
      img.data[i] = 38 + s * 190;
      img.data[i + 1] = 98 + s * 140;
      img.data[i + 2] = 132 + s * 110;
      img.data[i + 3] = 255;
    }
  ctx.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 16;
  return t;
};

const clipFront = [new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0.0)];

const Runner: React.FC<{ spin: number; r?: number }> = ({ spin, r = 5 }) => (
  <group rotation={[0, spin, 0]}>
    <mesh castShadow>
      <cylinderGeometry args={[r * 0.35, r * 0.22, r * 0.9, 24]} />
      <meshStandardMaterial color="#b9a27a" metalness={0.8} roughness={0.3} />
    </mesh>
    {Array.from({ length: 13 }).map((_, i) => (
      <group key={i} rotation={[0, (i / 13) * Math.PI * 2, 0]}>
        <mesh position={[r * 0.62, -r * 0.05, 0]} rotation={[0.55, 0, 0.25]} castShadow>
          <boxGeometry args={[r * 0.6, r * 0.75, r * 0.07]} />
          <meshStandardMaterial color="#c8b48a" metalness={0.85} roughness={0.28} />
        </mesh>
      </group>
    ))}
    <mesh position={[0, -r * 0.42, 0]}>
      <torusGeometry args={[r * 0.95, r * 0.08, 8, 48]} />
      <meshStandardMaterial color="#b9a27a" metalness={0.8} roughness={0.3} />
    </mesh>
  </group>
);

export const Generator: React.FC<{ spin: number; position?: [number, number, number]; scale?: number; cap?: string }> = ({ spin, position = [0, 0, 0], scale = 1, cap = "#d8dde2" }) => (
  <group position={position} scale={scale}>
    {/* stator housing */}
    <mesh castShadow receiveShadow position={[0, 0, 0]}>
      <cylinderGeometry args={[10, 10, 7, 64, 1, false]} />
      <meshStandardMaterial color="#5e7f97" roughness={0.45} metalness={0.4} />
    </mesh>
    <mesh position={[0, 3.6, 0]} castShadow>
      <cylinderGeometry args={[10.4, 10.4, 0.6, 64]} />
      <meshStandardMaterial color="#e2b22a" roughness={0.5} metalness={0.3} />
    </mesh>
    {/* rotating top (marks show rotation) */}
    <group position={[0, 4.4, 0]} rotation={[0, spin, 0]}>
      <mesh castShadow>
        <cylinderGeometry args={[6.5, 7, 1.4, 64]} />
        <meshStandardMaterial color={cap} roughness={0.35} metalness={0.3} />
      </mesh>
      {[0, 1, 2, 3].map((i) => (
        <mesh key={i} position={[Math.cos((i * Math.PI) / 2) * 4.5, 0.75, Math.sin((i * Math.PI) / 2) * 4.5]} rotation={[0, -(i * Math.PI) / 2, 0]}>
          <boxGeometry args={[3, 0.12, 1.2]} />
          <meshStandardMaterial color="#c0392b" roughness={0.5} />
        </mesh>
      ))}
    </group>
  </group>
);

export const Cutaway: React.FC<{ t: number; flow: number; spin: number; power: number }> = ({ t, flow, spin, power }) => {
  const ctex = useMemo(() => concreteTex(), []);
  const ft = useMemo(() => flowTex(), []);
  const ft2 = useMemo(() => {
    const x = ft.clone();
    x.needsUpdate = true;
    return x;
  }, [ft]);
  ft.repeat.set(10, 1);
  ft.offset.set(-t * 1.2 * flow, 0);
  ft2.repeat.set(4, 1);
  ft2.offset.set(-t * 1.0 * flow, 0);
  const pen = useMemo(() => new THREE.TubeGeometry(penPath(), 160, 5.4, 32, false), []);
  const penIn = useMemo(() => new THREE.TubeGeometry(penPath(), 160, 5.0, 24, false), []);
  const dr = useMemo(() => new THREE.TubeGeometry(draftPath(), 80, 5.2, 32, false), []);
  const drIn = useMemo(() => new THREE.TubeGeometry(draftPath(), 80, 4.8, 24, false), []);
  const nm = useImgTex("tex/waternormals.jpg", (x) => {
    x.wrapS = x.wrapT = THREE.RepeatWrapping;
    x.repeat.set(3, 3);
  });
  if (nm) nm.offset.set(t * 0.02, t * 0.04);
  const damShape = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(0, BED);
    s.lineTo(0, CREST);
    s.lineTo(-17, CREST);
    s.lineTo(-17, CREST - 18);
    s.lineTo(-(15 + (CREST - 18 - BED) * SLOPE), BED);
    s.closePath();
    return s;
  }, []);
  const D = 40; // slice depth (x from -D-7 .. -7)
  const back = -7;
  return (
    <group>
      {/* dam slice: shape in (z,y) */}
      <mesh position={[back - D, 0, 0]} rotation={[0, Math.PI / 2, 0]} castShadow receiveShadow>
        <extrudeGeometry args={[damShape, { depth: D, bevelEnabled: false }]} />
        <meshStandardMaterial map={ctex} color="#cfcac0" roughness={0.9} />
      </mesh>
      {/* bedrock */}
      <mesh position={[back - D / 2, BED - 30, 100]} receiveShadow castShadow>
        <boxGeometry args={[D, 60, 520]} />
        <meshStandardMaterial color="#7d7468" roughness={1} />
      </mesh>
      {/* reservoir (cut section) */}
      <mesh position={[back - D / 2 + 1, (WL + BED) / 2, -110]}>
        <boxGeometry args={[D + 14, WL - BED, 220]} />
        <meshStandardMaterial color="#2f6476" transparent opacity={0.78} roughness={0.2} depthWrite={false} />
      </mesh>
      <mesh position={[back - D / 2 + 1, WL, -110]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[D + 14, 220]} />
        <meshStandardMaterial color="#3d6f80" roughness={0.08} normalMap={nm ?? undefined} />
      </mesh>
      {/* tailwater */}
      <mesh position={[back - D / 2 + 1, (0 + BED) / 2, TOE_Z + 170]}>
        <boxGeometry args={[D + 14, -BED, 240]} />
        <meshStandardMaterial color="#35626f" transparent opacity={0.78} roughness={0.2} depthWrite={false} />
      </mesh>
      {/* powerhouse shell (open front) */}
      <group position={[0, 0, TURB.z]}>
        <mesh position={[back - D / 2, 10, 0]} receiveShadow castShadow>
          <boxGeometry args={[D, 6, 58]} />
          <meshStandardMaterial map={ctex} color="#c9c4bb" roughness={0.9} />
        </mesh>
        <mesh position={[back - D / 2, 38, 0]} castShadow receiveShadow>
          <boxGeometry args={[D, 3, 62]} />
          <meshStandardMaterial color="#77838a" roughness={0.6} />
        </mesh>
        <mesh position={[back - D / 2, 7, 28]} castShadow receiveShadow>
          <boxGeometry args={[D, 64, 4]} />
          <meshStandardMaterial map={ctex} color="#c9c4bb" roughness={0.9} />
        </mesh>
        <mesh position={[back - D / 2, -10, 0]} receiveShadow>
          <boxGeometry args={[D, 34, 58]} />
          <meshStandardMaterial map={ctex} color="#bdb7ad" roughness={0.95} />
        </mesh>
      </group>
      {/* penstock: clipped steel liner + flowing water inside */}
      <mesh geometry={pen} castShadow>
        <meshStandardMaterial color="#8e9296" metalness={0.6} roughness={0.4} side={THREE.DoubleSide} clippingPlanes={clipFront} />
      </mesh>
      <mesh geometry={penIn}>
        <meshStandardMaterial map={ft} roughness={0.25} emissive="#0d3a55" emissiveIntensity={0.4} />
      </mesh>
      <mesh geometry={dr} castShadow>
        <meshStandardMaterial color="#8e9296" metalness={0.6} roughness={0.4} side={THREE.DoubleSide} clippingPlanes={clipFront} />
      </mesh>
      <mesh geometry={drIn}>
        <meshStandardMaterial map={ft2} roughness={0.25} emissive="#0d3a55" emissiveIntensity={0.4} />
      </mesh>
      {/* spiral case (cut) + runner */}
      <group position={[0, TURB.y, TURB.z]}>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[9, 3.6, 20, 64]} />
          <meshStandardMaterial color="#8e9296" metalness={0.6} roughness={0.4} side={THREE.DoubleSide} clippingPlanes={clipFront} />
        </mesh>
        <Runner spin={spin} r={5.5} />
      </group>
      {/* shaft */}
      <mesh position={[0, (TURB.y + 14) / 2, TURB.z]} rotation={[0, spin, 0]} castShadow>
        <cylinderGeometry args={[1.1, 1.1, 14 - TURB.y, 16]} />
        <meshStandardMaterial color="#9aa1a7" metalness={0.8} roughness={0.25} />
      </mesh>
      <Generator spin={spin} position={[0, 17, TURB.z]} scale={0.9} />
      {/* power out: glowing line rising from the generator */}
      {power > 0 && (
        <group>
          {[0, 1, 2].map((i) => {
            const k = (t * 0.9 + i / 3) % 1;
            return (
              <mesh key={i} position={[4, 24 + k * 60, TURB.z + 18]}>
                <sphereGeometry args={[1.6, 16, 12]} />
                <meshBasicMaterial color="#ffd23f" transparent opacity={power * Math.sin(k * Math.PI)} toneMapped={false} />
              </mesh>
            );
          })}
          <mesh position={[4, 54, TURB.z + 18]}>
            <cylinderGeometry args={[0.6, 0.6, 60, 12]} />
            <meshBasicMaterial color="#ffb21a" transparent opacity={power * 0.8} toneMapped={false} />
          </mesh>
        </group>
      )}
    </group>
  );
};

/* =================== GENERATOR HALL =================== */
export const Hall: React.FC<{ spin: number; n?: number }> = ({ spin, n = 9 }) => {
  const floorTex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = c.height = 512;
    const ctx = c.getContext("2d")!;
    const img = ctx.createImageData(512, 512);
    for (let y = 0; y < 512; y++)
      for (let x = 0; x < 512; x++) {
        const i = (y * 512 + x) * 4;
        const v = fbm(x / 40, y / 40, 4);
        const l = 178 + (v - 0.5) * 30;
        img.data[i] = l;
        img.data[i + 1] = l * 0.99;
        img.data[i + 2] = l * 0.96;
        img.data[i + 3] = 255;
      }
    ctx.putImageData(img, 0, 0);
    ctx.fillStyle = "rgba(90,90,90,0.25)";
    for (let k = 0; k < 512; k += 128) {
      ctx.fillRect(k, 0, 3, 512);
      ctx.fillRect(0, k, 512, 3);
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(40, 4);
    t.anisotropy = 16;
    return t;
  }, []);
  const wallTex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 256;
    c.height = 256;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#e4e6e6";
    ctx.fillRect(0, 0, 256, 256);
    ctx.fillStyle = "#cfd4d6";
    ctx.fillRect(0, 150, 256, 106);
    ctx.fillStyle = "#f6fbff";
    ctx.fillRect(28, 26, 200, 92);
    ctx.fillStyle = "#b9c3c8";
    for (let x = 28; x < 230; x += 50) ctx.fillRect(x, 26, 6, 92);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = THREE.RepeatWrapping;
    t.repeat.set(24, 1);
    t.anisotropy = 16;
    return t;
  }, []);
  const L = 480;
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
        <planeGeometry args={[L, 44]} />
        <meshStandardMaterial map={floorTex} roughness={0.32} metalness={0.05} />
      </mesh>
      {/* walls */}
      <mesh position={[0, 16, -22]} receiveShadow>
        <planeGeometry args={[L, 32]} />
        <meshStandardMaterial map={wallTex} roughness={0.7} emissive="#ffffff" emissiveMap={wallTex} emissiveIntensity={0.05} />
      </mesh>
      <mesh position={[0, 16, 22]} rotation={[0, Math.PI, 0]} receiveShadow>
        <planeGeometry args={[L, 32]} />
        <meshStandardMaterial map={wallTex} roughness={0.7} />
      </mesh>
      {/* roof with skylights */}
      <mesh position={[0, 32, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <planeGeometry args={[L, 44]} />
        <meshStandardMaterial color="#d9dcdc" roughness={0.8} side={THREE.DoubleSide} />
      </mesh>
      {Array.from({ length: 24 }).map((_, i) => (
        <mesh key={i} position={[-L / 2 + 10 + i * 20, 31.8, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <planeGeometry args={[6, 30]} />
          <meshBasicMaterial color="#fbfcff" toneMapped={false} side={THREE.DoubleSide} />
        </mesh>
      ))}
      {/* crane rails + bridge crane */}
      {[-20.5, 20.5].map((z) => (
        <mesh key={z} position={[0, 25, z]}>
          <boxGeometry args={[L, 1.6, 1.2]} />
          <meshStandardMaterial color="#5c6366" roughness={0.6} metalness={0.4} />
        </mesh>
      ))}
      <group position={[60, 26.5, 0]}>
        {[-1.6, 1.6].map((dx) => (
          <mesh key={dx} position={[dx, 0, 0]} castShadow>
            <boxGeometry args={[1.6, 3, 42]} />
            <meshStandardMaterial color="#e0b21f" roughness={0.5} metalness={0.3} />
          </mesh>
        ))}
        <mesh position={[0, 2, 4]}>
          <boxGeometry args={[6, 2.4, 6]} />
          <meshStandardMaterial color="#e0b21f" roughness={0.5} metalness={0.3} />
        </mesh>
      </group>
      {/* generator units */}
      {Array.from({ length: n }).map((_, i) => (
        <group key={i} position={[-L / 2 + 40 + i * 44, 0, 2]}>
          <mesh position={[0, 0.25, 0]} receiveShadow>
            <cylinderGeometry args={[12.5, 12.5, 0.5, 64]} />
            <meshStandardMaterial color="#b8bfc4" roughness={0.4} metalness={0.2} />
          </mesh>
          <Generator spin={spin + i * 0.7} position={[0, 3.5, 0]} scale={0.95} />
        </group>
      ))}
    </group>
  );
};

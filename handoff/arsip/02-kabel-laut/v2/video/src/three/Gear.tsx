import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { canvasTex, fbm } from "./texload";
import { rand } from "../theme";
import { useRoomPmrem } from "./Studio";

/* ======================= communications satellite (1 unit = 1 m) ======================= */
const foilTex = () =>
  canvasTex("foil", 512, 512, (ctx, w, h) => {
    const img = ctx.createImageData(w, h);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        const n = fbm(x / 22, y / 22, 5);
        const c = fbm(x / 6 + 40, y / 6, 2);
        const k = 0.55 + 0.6 * Math.abs(n - 0.5) * 2 + (c - 0.5) * 0.25;
        img.data[i] = 235 * k;
        img.data[i + 1] = 178 * k;
        img.data[i + 2] = 70 * k;
        img.data[i + 3] = 255;
      }
    ctx.putImageData(img, 0, 0);
  });
const cellTex = () =>
  canvasTex("cells", 512, 512, (ctx, w, h) => {
    ctx.fillStyle = "#c9ccd2";
    ctx.fillRect(0, 0, w, h);
    const n = 8;
    for (let j = 0; j < n * 2; j++)
      for (let i = 0; i < n; i++) {
        const x = (i / n) * w + 4;
        const y = (j / (n * 2)) * h + 3;
        const g = ctx.createLinearGradient(x, y, x + w / n, y + h / (n * 2));
        g.addColorStop(0, "#1b2f63");
        g.addColorStop(1, "#0f1c40");
        ctx.fillStyle = g;
        ctx.fillRect(x, y, w / n - 8, h / (n * 2) - 6);
        ctx.fillStyle = "rgba(160,180,230,0.15)";
        ctx.fillRect(x + (w / n - 8) / 2 - 1, y, 2, h / (n * 2) - 6);
      }
  });

export const Satellite: React.FC<{ position: [number, number, number]; rotation?: [number, number, number]; scale?: number }> = ({ position, rotation = [0, 0, 0], scale = 1 }) => {
  const env = useRoomPmrem();
  const mats = useMemo(() => {
    const foil = new THREE.MeshStandardMaterial({ map: foilTex(), metalness: 1, roughness: 0.32, envMap: env, envMapIntensity: 1.2 });
    const cells = new THREE.MeshStandardMaterial({ map: cellTex(), metalness: 0.55, roughness: 0.22, envMap: env, envMapIntensity: 1.0 });
    const white = new THREE.MeshStandardMaterial({ color: "#e8e8e4", roughness: 0.45, envMap: env, envMapIntensity: 0.6 });
    const metal = new THREE.MeshStandardMaterial({ color: "#a8aab0", metalness: 1, roughness: 0.3, envMap: env });
    return { foil, cells, white, metal };
  }, [env]);
  const dish = useMemo(() => {
    const pts: THREE.Vector2[] = [];
    for (let i = 0; i <= 24; i++) {
      const r = (i / 24) * 1.25;
      pts.push(new THREE.Vector2(r, 0.32 * (r / 1.25) ** 2));
    }
    return new THREE.LatheGeometry(pts, 48);
  }, []);
  const wing = (side: number) => (
    <group position={[side * 1.3, 0, 0]}>
      <mesh material={mats.metal} rotation={[0, 0, Math.PI / 2]} position={[side * 0.7, 0, 0]}>
        <cylinderGeometry args={[0.05, 0.05, 1.4, 12]} />
      </mesh>
      {[0, 1, 2].map((k) => (
        <mesh key={k} material={mats.cells} position={[side * (1.6 + k * 2.15), 0, 0]}>
          <boxGeometry args={[2.05, 0.05, 2.3]} />
        </mesh>
      ))}
    </group>
  );
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh material={mats.foil}>
        <boxGeometry args={[2.2, 2.2, 3.0]} />
      </mesh>
      <mesh material={mats.white} position={[0, 1.18, 0]}>
        <boxGeometry args={[2.3, 0.12, 3.1]} />
      </mesh>
      {wing(1)}
      {wing(-1)}
      {/* antennas facing the Earth (-y) */}
      <group position={[0.4, -1.25, 0.6]} rotation={[Math.PI, 0, 0.3]}>
        <mesh geometry={dish} material={mats.white} />
        <mesh material={mats.metal} position={[0, 0.5, 0]}>
          <cylinderGeometry args={[0.05, 0.08, 0.9, 10]} />
        </mesh>
      </group>
      <group position={[-0.6, -1.2, -0.8]} rotation={[Math.PI, 0, -0.4]} scale={0.6}>
        <mesh geometry={dish} material={mats.white} />
      </group>
      {[-0.7, 0.7].map((x, i) => (
        <mesh key={i} material={mats.metal} position={[x, 0, 1.6]} rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.12, 0.2, 0.3, 14]} />
        </mesh>
      ))}
    </group>
  );
};

/* ======================= repair grapnel (hook dragged on the seabed) ======================= */
export const Grapnel: React.FC<{ position: [number, number, number]; rotation?: [number, number, number]; scale?: number; rope?: [number, number, number] }> = ({ position, rotation = [0, 0, 0], scale = 1, rope }) => {
  const mat = useMemo(() => new THREE.MeshStandardMaterial({ color: "#9a958a", metalness: 0.35, roughness: 0.55 }), []);
  const prong = useMemo(() => {
    const c = new THREE.CatmullRomCurve3([new THREE.Vector3(0, 0.05, 0), new THREE.Vector3(0.28, -0.02, 0), new THREE.Vector3(0.5, 0.12, 0), new THREE.Vector3(0.56, 0.38, 0), new THREE.Vector3(0.48, 0.52, 0)]);
    return new THREE.TubeGeometry(c, 24, 0.045, 10, false);
  }, []);
  const ropeGeo = useMemo(() => {
    if (!rope) return null;
    const a = new THREE.Vector3(0, 1.25, 0);
    const b = new THREE.Vector3(...rope);
    const c = new THREE.QuadraticBezierCurve3(a, a.clone().lerp(b, 0.5).add(new THREE.Vector3(0, -0.6, 0)), b);
    return new THREE.TubeGeometry(c, 60, 0.025, 8, false);
  }, [rope]);
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh material={mat} position={[0, 0.6, 0]}>
        <cylinderGeometry args={[0.06, 0.07, 1.2, 14]} />
      </mesh>
      <mesh material={mat} position={[0, 1.25, 0]} rotation={[0, Math.PI / 2, 0]}>
        <torusGeometry args={[0.12, 0.035, 10, 20]} />
      </mesh>
      {[0, 1, 2, 3, 4].map((i) => (
        <mesh key={i} geometry={prong} material={mat} rotation={[0, (i / 5) * Math.PI * 2, 0]} />
      ))}
      {ropeGeo ? (
        <mesh geometry={ropeGeo}>
          <meshStandardMaterial color="#c9b37a" roughness={0.9} />
        </mesh>
      ) : null}
    </group>
  );
};

/* ======================= bottom trawl net ======================= */
const netTex = () =>
  canvasTex(
    "net",
    256,
    256,
    (ctx, w, h) => {
      ctx.clearRect(0, 0, w, h);
      ctx.strokeStyle = "rgba(40,70,55,1)";
      ctx.lineWidth = 9;
      ctx.beginPath();
      ctx.moveTo(0, h / 2);
      ctx.lineTo(w / 2, 0);
      ctx.lineTo(w, h / 2);
      ctx.lineTo(w / 2, h);
      ctx.closePath();
      ctx.stroke();
      ctx.fillStyle = "rgba(30,55,42,1)";
      for (const [x, y] of [
        [0, h / 2],
        [w / 2, 0],
        [w, h / 2],
        [w / 2, h],
      ])
        ctx.fillRect(x - 7, y - 7, 14, 14);
    },
    true,
  );

/** net mouth at local z=0 facing +z (direction of travel), body trailing to -z */
export const TrawlNet: React.FC<{ t: number; position: [number, number, number]; yaw?: number; warpTo?: [number, number, number] }> = ({ t, position, yaw = 0, warpTo = [0, 14, 30] }) => {
  const L = 11;
  const NU = 48;
  const NV = 36;
  const shape = (u: number, v: number, tt: number) => {
    // u around the cross-section (0..1), v along the body (0 = mouth)
    const w = 4.2 * (1 - v) ** 1.1 + 0.45;
    const hgt = 1.9 * (1 - v) ** 0.9 + 0.4;
    const a = u * Math.PI * 2;
    let x = Math.cos(a) * w;
    let y = Math.sin(a) * hgt;
    if (y < 0) y *= 0.15; // flat-ish belly on the seabed
    y += hgt * 0.15;
    const sway = Math.sin(v * 5 - tt * 3) * 0.12 * v + Math.sin(u * 9 + tt * 2) * 0.03;
    x += sway;
    const z = -v * L - Math.sin(u * Math.PI * 2) ** 2 * 0.25;
    return new THREE.Vector3(x, y + Math.sin(v * 7 + tt * 2.5) * 0.05 * v, z);
  };
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array((NU + 1) * (NV + 1) * 3);
    const uv: number[] = [];
    const idx: number[] = [];
    for (let j = 0; j <= NV; j++)
      for (let i = 0; i <= NU; i++) {
        uv.push((i / NU) * 34, (j / NV) * 28);
      }
    for (let j = 0; j < NV; j++)
      for (let i = 0; i < NU; i++) {
        const a = j * (NU + 1) + i;
        const b = a + NU + 1;
        idx.push(a, b, a + 1, b, b + 1, a + 1);
      }
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(idx);
    return g;
  }, []);
  useLayoutEffect(() => {
    const p = geo.attributes.position as THREE.BufferAttribute;
    for (let j = 0; j <= NV; j++)
      for (let i = 0; i <= NU; i++) {
        const v = shape(i / NU, j / NV, t);
        p.setXYZ(j * (NU + 1) + i, v.x, v.y, v.z);
      }
    p.needsUpdate = true;
    geo.computeVertexNormals();
    geo.computeBoundingSphere();
  });
  const mat = useMemo(() => {
    const tx = netTex().clone();
    tx.needsUpdate = true;
    tx.wrapS = tx.wrapT = THREE.RepeatWrapping;
    return new THREE.MeshStandardMaterial({ map: tx, alphaTest: 0.45, side: THREE.DoubleSide, roughness: 0.9, color: "#9fb59f" });
  }, []);
  // headline floats + groundrope bobbins around the mouth
  const mouth = useMemo(() => Array.from({ length: 33 }, (_, i) => i / 32), []);
  return (
    <group position={position} rotation={[0, yaw, 0]}>
      <mesh geometry={geo} material={mat} frustumCulled={false} />
      {mouth.map((u, i) => {
        const p = shape(u, 0, t);
        const top = p.y > 0.6;
        return top ? (
          <mesh key={i} position={[p.x, p.y + 0.12, p.z]}>
            <sphereGeometry args={[0.16, 14, 10]} />
            <meshStandardMaterial color="#f07a1a" roughness={0.4} />
          </mesh>
        ) : (
          <mesh key={i} position={[p.x, 0.16, p.z]} rotation={[Math.PI / 2, 0, t * 4 + i]}>
            <cylinderGeometry args={[0.19, 0.19, 0.16, 16]} />
            <meshStandardMaterial color="#1c1d1f" roughness={0.75} />
          </mesh>
        );
      })}
      {[-1, 1].map((s) => {
        const a = new THREE.Vector3(s * 4.6, 0.6, 0.2);
        const b = new THREE.Vector3(warpTo[0] + s * 2, warpTo[1], warpTo[2]);
        const c = new THREE.QuadraticBezierCurve3(a, a.clone().lerp(b, 0.5).add(new THREE.Vector3(0, -1.5, 0)), b);
        return (
          <mesh key={s}>
            <tubeGeometry args={[c, 40, 0.03, 6, false]} />
            <meshStandardMaterial color="#2a2b2d" roughness={0.6} metalness={0.4} />
          </mesh>
        );
      })}
      {/* otter-board style weights at the mouth corners */}
      {[-1, 1].map((s) => (
        <mesh key={`o${s}`} position={[s * 4.6, 0.5, 0.4]} rotation={[0, s * 0.35, 0]}>
          <boxGeometry args={[0.12, 1.0, 1.6]} />
          <meshStandardMaterial color="#3d4a52" metalness={0.5} roughness={0.5} />
        </mesh>
      ))}
    </group>
  );
};

/* frayed cable end: inner copper + steel wires sticking out (for break scenes) */
export const CableEnd: React.FC<{ position: [number, number, number]; dir: [number, number, number]; r: number }> = ({ position, dir, r }) => {
  const q = useMemo(() => new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(...dir).normalize()), [dir]);
  return (
    <group position={position} quaternion={q}>
      <mesh position={[0, r * 0.7, 0]}>
        <cylinderGeometry args={[r * 0.55, r * 0.55, r * 1.4, 18]} />
        <meshStandardMaterial color="#c47a3c" metalness={1} roughness={0.35} />
      </mesh>
      {Array.from({ length: 12 }).map((_, i) => {
        const a = (i / 12) * Math.PI * 2;
        const len = r * (1.4 + rand(i * 5) * 2.2);
        return (
          <mesh key={i} position={[Math.cos(a) * r * 0.8, len / 2, Math.sin(a) * r * 0.8]} rotation={[Math.sin(a) * 0.35, 0, -Math.cos(a) * 0.35]}>
            <cylinderGeometry args={[r * 0.09, r * 0.09, len, 6]} />
            <meshStandardMaterial color="#8d9093" metalness={1} roughness={0.4} />
          </mesh>
        );
      })}
      <mesh position={[0, r * 0.1, 0]}>
        <cylinderGeometry args={[r * 0.25, r * 0.25, r * 2.6, 10]} />
        <meshStandardMaterial color="#e3e5e8" metalness={0.9} roughness={0.25} />
      </mesh>
    </group>
  );
};

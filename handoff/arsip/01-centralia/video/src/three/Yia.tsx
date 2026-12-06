import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { canvasTex, fbm, useImgTex } from "./DamWorld";
import { rand } from "../theme";

/* =========================================================
   YIA (Kulon Progo) — clean stylised 3D, modelled from reference photo.
   Coast runs along x. Sea z < 0 (south), land z > 0. 1 unit = 1 m.
   ========================================================= */
export const BEACH = 70; // sand from z=0..BEACH
export const BELT = [90, 240]; // coastal green belt (cemara)
export const RWY = { z: 560, len: 3250, w: 45 };
export const GATES = [-160, -40, 80, 200];
export const GATE_Z = 900 - 65 - 14 - 7 - 14 - 19;
export const TERM = { x: 0, z: 900, w: 560, d: 130, h: 22 };

/* ---------------- ground ---------------- */
export const Ground: React.FC = () => {
  const grass = useMemo(
    () =>
      canvasTex("yiaGrass", 256, (ctx, n) => {
        const img = ctx.createImageData(n, n);
        for (let y = 0; y < n; y++)
          for (let x = 0; x < n; x++) {
            const i = (y * n + x) * 4;
            const v = fbm(x / 40, y / 40, 3);
            img.data[i] = 78 + v * 26;
            img.data[i + 1] = 128 + v * 30;
            img.data[i + 2] = 58 + v * 18;
            img.data[i + 3] = 255;
          }
        ctx.putImageData(img, 0, 0);
      }),
    [],
  );
  const g = useMemo(() => {
    const t = grass.clone();
    t.needsUpdate = true;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(40, 20);
    return t;
  }, [grass]);
  return (
    <group>
      {/* land */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 4000]} receiveShadow>
        <planeGeometry args={[16000, 8000]} />
        <meshStandardMaterial map={g} roughness={0.95} />
      </mesh>
      {/* beach sand sloping into the sea */}
      <mesh rotation={[-Math.PI / 2 + 0.01, 0, 0]} position={[0, 0.3, BEACH / 2 - 10]} receiveShadow>
        <planeGeometry args={[16000, BEACH + 20]} />
        <meshStandardMaterial color="#c7a66c" roughness={0.95} />
      </mesh>
    </group>
  );
};

/* ---------------- sea (Indian Ocean) with surf line ---------------- */
export const Sea: React.FC<{ t: number }> = ({ t }) => {
  const nm = useImgTex("tex/waternormals.jpg", (x) => {
    x.wrapS = x.wrapT = THREE.RepeatWrapping;
    x.anisotropy = 16;
  });
  if (nm) {
    nm.repeat.set(160, 80);
    nm.offset.set(t * 0.005, -t * 0.012);
  }
  const foam = useMemo(
    () =>
      canvasTex("surf", 256, (ctx, n) => {
        const img = ctx.createImageData(n, n);
        for (let y = 0; y < n; y++)
          for (let x = 0; x < n; x++) {
            const i = (y * n + x) * 4;
            const v = fbm(x / 18, y / 6, 4);
            const band = Math.max(0, 1 - Math.abs(y - n * 0.5) / (n * 0.45));
            img.data[i] = img.data[i + 1] = img.data[i + 2] = 250;
            img.data[i + 3] = Math.max(0, (v - 0.35) * 2.2) * 255 * band;
          }
        ctx.putImageData(img, 0, 0);
      }),
    [],
  );
  const f = useMemo(() => {
    const x = foam.clone();
    x.needsUpdate = true;
    x.wrapS = THREE.RepeatWrapping;
    x.repeat.set(60, 1);
    return x;
  }, [foam]);
  f.offset.set(t * 0.01, 0);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -4000]} receiveShadow>
        <planeGeometry args={[16000, 8000]} />
        <meshStandardMaterial color="#1f6f96" roughness={0.25} normalMap={nm ?? undefined} normalScale={new THREE.Vector2(0.18, 0.18)} envMapIntensity={0.4} />
      </mesh>
      {[0, 1].map((k) => (
        <mesh key={k} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.25, -8 - k * 26 - ((t * 4 + k * 13) % 26)]}>
          <planeGeometry args={[16000, 16]} />
          <meshBasicMaterial map={f} transparent opacity={0.85} depthWrite={false} toneMapped={false} />
        </mesh>
      ))}
    </group>
  );
};

/* ---------------- coastal green belt (cemara udang) ---------------- */
export const GreenBelt: React.FC<{ glow?: number }> = ({ glow = 0 }) => {
  const items = useMemo(() => {
    const out: [number, number, number][] = [];
    for (let i = 0; i < 1400; i++) {
      const x = (rand(i * 3) - 0.5) * 7000;
      const z = BELT[0] + rand(i * 5) * (BELT[1] - BELT[0]);
      out.push([x, z, 9 + rand(i * 7) * 6]);
    }
    return out;
  }, []);
  const ref = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const c = new THREE.Color();
    items.forEach(([x, z, h], i) => {
      m.compose(new THREE.Vector3(x, h / 2, z), new THREE.Quaternion(), new THREE.Vector3(h * 0.28, h, h * 0.28));
      ref.current!.setMatrixAt(i, m);
      c.set(rand(i) > 0.5 ? "#3c7d3a" : "#2f6a34");
      ref.current!.setColorAt(i, c);
    });
    ref.current!.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, items.length]} castShadow>
      <coneGeometry args={[1, 1, 7]} />
      <meshStandardMaterial roughness={0.9} flatShading emissive="#7dff6a" emissiveIntensity={glow * 0.25} />
    </instancedMesh>
  );
};

/* ---------------- runway + taxiway + apron ---------------- */
const rwyTex = () =>
  canvasTex("rwy", 256, (ctx, n) => {
    ctx.fillStyle = "#4c4f52";
    ctx.fillRect(0, 0, n, n);
    ctx.fillStyle = "#f2f2ee";
    ctx.fillRect(n / 2 - 3, 0, 6, n * 0.5); // dashed centreline
    ctx.fillRect(6, 0, 4, n); // edge lines
    ctx.fillRect(n - 10, 0, 4, n);
  });
const slabTex = () =>
  canvasTex("slab", 256, (ctx, n) => {
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, n, n);
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 4; j++) {
        const k = rand(i * 7 + j * 13) * 10 - 5;
        ctx.fillStyle = `rgb(${236 + k},${236 + k},${232 + k})`;
        ctx.fillRect(i * 64 + 2, j * 64 + 2, 60, 60);
      }
  });
export const Airfield: React.FC = () => {
  const slab = useMemo(() => {
    const t = slabTex().clone();
    t.needsUpdate = true;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set((TERM.w + 260) / 30, 220 / 30);
    t.anisotropy = 8;
    return t;
  }, []);
  const r = useMemo(() => {
    const t = rwyTex().clone();
    t.needsUpdate = true;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(1, RWY.len / 60);
    return t;
  }, []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, Math.PI / 2]} position={[0, 0.2, RWY.z]} receiveShadow>
        <planeGeometry args={[RWY.w, RWY.len]} />
        <meshStandardMaterial map={r} roughness={0.85} />
      </mesh>
      {/* parallel taxiway */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.18, RWY.z + 160]} receiveShadow>
        <planeGeometry args={[RWY.len * 0.85, 23]} />
        <meshStandardMaterial color="#55585b" roughness={0.85} />
      </mesh>
      {/* apron (light concrete, 7.5 m slabs) */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.22, TERM.z - 140]} receiveShadow>
        <planeGeometry args={[TERM.w + 260, 220]} />
        <meshStandardMaterial map={slab} color="#c2c6c4" roughness={0.8} />
      </mesh>
      {/* yellow taxi-lead lines (wide => stable) */}
      {GATES.map((x) => (
        <mesh key={x} rotation={[-Math.PI / 2, 0, 0]} position={[x, 0.25, TERM.z - 150]}>
          <planeGeometry args={[0.6, 170]} />
          <meshBasicMaterial color="#e3b21f" toneMapped={false} />
        </mesh>
      ))}
    </group>
  );
};

/* ---------------- terminal (from reference: blue glass, stone-clad cores, white trims) ---------------- */
const glassTex = () =>
  canvasTex("yiaGlass", 256, (ctx, n) => {
    const g = ctx.createLinearGradient(0, 0, 0, n);
    g.addColorStop(0, "#3a8fd6");
    g.addColorStop(1, "#1d5f9e");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, n, n);
    ctx.fillStyle = "#2c3238";
    for (let x = 0; x < n; x += 32) ctx.fillRect(x, 0, 4, n); // mullions
    ctx.fillRect(0, n * 0.62, n, 5);
    ctx.fillStyle = "rgba(255,255,255,0.12)";
    ctx.fillRect(0, 0, n, n * 0.25);
  });
const stoneTex = () =>
  canvasTex("yiaStone", 256, (ctx, n) => {
    ctx.fillStyle = "#7d8a80";
    ctx.fillRect(0, 0, n, n);
    for (let y = 0; y < n; y += 16)
      for (let x = (y / 16) % 2 ? 0 : 12; x < n; x += 24) {
        const k = rand(x * 13 + y) * 26 - 13;
        ctx.fillStyle = `rgb(${120 + k},${134 + k},${124 + k})`;
        ctx.fillRect(x + 1, y + 1, 22, 14);
      }
  });

export const Terminal: React.FC = () => {
  const gl = useMemo(() => {
    const t = glassTex().clone();
    t.needsUpdate = true;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(TERM.w / 9, 1);
    return t;
  }, []);
  const st = useMemo(() => {
    const t = stoneTex().clone();
    t.needsUpdate = true;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(2, 4);
    return t;
  }, []);
  const pier = useMemo(() => {
    const t = glassTex().clone();
    t.needsUpdate = true;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(30, 1);
    return t;
  }, []);
  const { x, z, w, d, h } = TERM;
  return (
    <group position={[x, 0, z]}>
      {/* main hall: white podium + blue glass curtain + wide flat roof */}
      <mesh position={[0, 3, 0]} castShadow receiveShadow>
        <boxGeometry args={[w, 6, d]} />
        <meshStandardMaterial color="#e9ebe8" roughness={0.6} />
      </mesh>
      <mesh position={[0, 6 + (h - 8) / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[w - 6, h - 8, d - 6]} />
        <meshStandardMaterial map={gl} roughness={0.2} metalness={0.3} envMapIntensity={0.6} />
      </mesh>
      <mesh position={[0, h - 1, 0]} castShadow receiveShadow>
        <boxGeometry args={[w + 24, 3, d + 30]} />
        <meshStandardMaterial color="#f3f4f2" roughness={0.5} />
      </mesh>
      {/* roof ridge band (soft curve read) */}
      <mesh position={[0, h + 1.5, 0]} castShadow>
        <boxGeometry args={[w - 40, 3, d - 40]} />
        <meshStandardMaterial color="#dfe3e4" roughness={0.5} />
      </mesh>
      {/* airside pier: elevated glass corridor on columns (as in the photo) */}
      <group position={[0, 0, -d / 2 - 14]}>
        <mesh position={[0, 9.5, 0]} castShadow receiveShadow>
          <boxGeometry args={[w * 0.95, 8, 14]} />
          <meshStandardMaterial map={pier} roughness={0.2} metalness={0.3} envMapIntensity={0.6} />
        </mesh>
        <mesh position={[0, 14, 0]} castShadow>
          <boxGeometry args={[w * 0.95 + 2, 1.2, 15]} />
          <meshStandardMaterial color="#d8dcdc" roughness={0.5} />
        </mesh>
        {Array.from({ length: 24 }).map((_, i) => (
          <mesh key={i} position={[-w * 0.47 + i * (w * 0.94 / 23), 2.8, 0]} castShadow>
            <boxGeometry args={[1.6, 5.6, 1.6]} />
            <meshStandardMaterial color="#e6e8e6" roughness={0.6} />
          </mesh>
        ))}
        {/* stone-clad stair/lift cores */}
        {[-200, -70, 70, 200].map((cx) => (
          <mesh key={cx} position={[cx, 9, -10]} castShadow receiveShadow>
            <boxGeometry args={[10, 18, 9]} />
            <meshStandardMaterial map={st} roughness={0.9} />
          </mesh>
        ))}
      </group>
      {/* landside forecourt + road */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.2, d / 2 + 40]} receiveShadow>
        <planeGeometry args={[w + 200, 60]} />
        <meshStandardMaterial color="#6a6d70" roughness={0.9} />
      </mesh>
    </group>
  );
};

/* ---------------- simple airliner (A320-class, clean) ---------------- */
export const Plane: React.FC<{ position: [number, number, number]; yaw?: number; livery?: string }> = ({ position, yaw = 0, livery = "#c8102e" }) => {
  const fus = useMemo(() => {
    const g = new THREE.CapsuleGeometry(2, 32, 8, 24);
    g.rotateZ(Math.PI / 2);
    return g;
  }, []);
  const wing = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(4, 0);
    s.lineTo(-5, 17);
    s.lineTo(-7.5, 17);
    s.lineTo(-3.5, 0);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, { depth: 0.4, bevelEnabled: false });
    g.rotateX(Math.PI / 2);
    return g;
  }, []);
  return (
    <group position={position} rotation={[0, yaw, 0]}>
      <mesh geometry={fus} position={[0, 4, 0]} castShadow>
        <meshStandardMaterial color="#f4f5f6" roughness={0.35} metalness={0.2} />
      </mesh>
      {[-1, 1].map((s) => (
        <group key={s}>
          <mesh geometry={wing} position={[0, 3.2, 0]} scale={[1, 1, s]} castShadow>
            <meshStandardMaterial color="#e6e8ea" roughness={0.4} metalness={0.2} />
          </mesh>
          <mesh position={[1.5, 2.2, s * 6]} rotation={[0, 0, Math.PI / 2]} castShadow>
            <cylinderGeometry args={[1.1, 1.1, 3.6, 18]} />
            <meshStandardMaterial color="#d7dadd" roughness={0.4} metalness={0.3} />
          </mesh>
          <mesh position={[-15.5, 4.6, s * 3.2]} rotation={[0, 0, 0]} castShadow>
            <boxGeometry args={[3.5, 0.3, 6]} />
            <meshStandardMaterial color="#e6e8ea" roughness={0.4} />
          </mesh>
        </group>
      ))}
      {/* tail fin */}
      <mesh position={[-15.5, 7.6, 0]} rotation={[0, 0, -0.45]} castShadow>
        <boxGeometry args={[4.2, 6.5, 0.4]} />
        <meshStandardMaterial color={livery} roughness={0.4} />
      </mesh>
      {/* cockpit windows */}
      <mesh position={[17.4, 5, 0]} rotation={[0, Math.PI / 2, 0]}>
        <planeGeometry args={[2.4, 0.6]} />
        <meshStandardMaterial color="#1b2530" roughness={0.1} metalness={0.6} />
      </mesh>
    </group>
  );
};

/* ---------------- tsunami wave (diagram) ---------------- */
export const Wave: React.FC<{ z: number; h: number; t: number }> = ({ z, h, t }) => {
  const geo = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(-60, 0);
    s.bezierCurveTo(-30, 0, -10, 1, 0, 1);
    s.bezierCurveTo(8, 1, 14, 0.7, 18, 0.35);
    s.bezierCurveTo(20, 0.2, 21, 0.05, 22, 0);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, { depth: 6000, bevelEnabled: false, curveSegments: 24 });
    g.translate(0, 0, -3000);
    g.rotateY(-Math.PI / 2); // crest faces +z (toward land)
    return g;
  }, []);
  return (
    <group position={[0, 0, z]} scale={[1, h, 1]}>
      <mesh geometry={geo} castShadow>
        <meshStandardMaterial color="#17648c" roughness={0.35} />
      </mesh>
      <mesh position={[0, 1.02, 8]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[6000, 9]} />
        <meshBasicMaterial color="#f4fbff" toneMapped={false} transparent opacity={0.9} />
      </mesh>
    </group>
  );
};

/* ---------------- distant Menoreh hills (soft) ---------------- */
export const Hills: React.FC = () => {
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(16000, 3000, 160, 30);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i);
      const y = p.getY(i);
      const k = Math.max(0, (y + 1500) / 3000);
      p.setZ(i, k * (160 + 260 * fbm(x / 1800 + 2, y / 900, 3)));
    }
    g.computeVertexNormals();
    g.rotateX(-Math.PI / 2);
    g.translate(0, 0, 4200);
    return g;
  }, []);
  return (
    <mesh geometry={geo} receiveShadow>
      <meshStandardMaterial color="#5e9a4c" roughness={0.95} flatShading={false} />
    </mesh>
  );
};

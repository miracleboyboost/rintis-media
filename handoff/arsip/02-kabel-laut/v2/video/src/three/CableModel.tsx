import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { canvasTex } from "./texload";

/* All in centimetres. Cable axis = +x, the cut-away steps toward +x. */

const helixWires = (n: number, R: number, r: number, x0: number, x1: number, pitch: number, phase = 0) =>
  Array.from({ length: n }, (_, i) => {
    const pts: THREE.Vector3[] = [];
    const steps = Math.max(8, Math.ceil(((x1 - x0) / pitch) * 40));
    for (let k = 0; k <= steps; k++) {
      const x = x0 + ((x1 - x0) * k) / steps;
      const a = (i / n) * Math.PI * 2 + ((x - x0) / pitch) * Math.PI * 2 + phase;
      pts.push(new THREE.Vector3(x, Math.cos(a) * R, Math.sin(a) * R));
    }
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), steps, r, 10, false);
  });

const capRing = (rIn: number, rOut: number) => {
  const g = new THREE.RingGeometry(rIn, rOut, 48);
  g.rotateY(Math.PI / 2);
  return g;
};
const cyl = (r: number, x0: number, x1: number, seg = 48) => {
  const g = new THREE.CylinderGeometry(r, r, x1 - x0, seg, 1, true);
  g.rotateZ(-Math.PI / 2);
  g.translate((x0 + x1) / 2, 0, 0);
  return g;
};

export const FIBER_COLORS = ["#2f6fd6", "#f08a1c", "#2fa34a", "#8b5a2b", "#8f9aa3", "#f2f2f2", "#d8312a", "#202124", "#f3d21c", "#7e4bc4", "#f27aa8", "#35c4c9"];

/** fibre paths fanning out of the inner tube */
export const fiberCurves = (x0: number, len: number, n = 8) =>
  Array.from({ length: n }, (_, i) => {
    const a = (i / n) * Math.PI * 2;
    const sy = Math.cos(a) * 0.1;
    const sz = Math.sin(a) * 0.1;
    const fan = 0.35 + (i % 3) * 0.2;
    return new THREE.CatmullRomCurve3([
      new THREE.Vector3(x0 - 1.0, sy, sz),
      new THREE.Vector3(x0, sy, sz),
      new THREE.Vector3(x0 + len * 0.45, sy + Math.cos(a) * fan * 0.6, sz + Math.sin(a) * fan * 0.6),
      new THREE.Vector3(x0 + len, sy + Math.cos(a) * fan * 1.25 - 0.25, sz + Math.sin(a) * fan * 1.25),
    ]);
  });

export const CableCutaway: React.FC<{ L?: number; armoured?: boolean; fiberLight?: number; t?: number }> = ({ L = 40, armoured = false, fiberLight = 0, t = 0 }) => {
  const parts = useMemo(() => {
    const wires = helixWires(18, 0.47, 0.085, -0.3, 2.8, 7);
    const armour = armoured ? helixWires(22, 1.27, 0.24, -L, -1.2, 18) : [];
    const fibers = fiberCurves(4.2, 3.6).map((c) => new THREE.TubeGeometry(c, 60, 0.032, 8, false));
    return { wires, armour, fibers };
  }, [L, armoured]);
  const m = useMemo(
    () => ({
      pe: new THREE.MeshPhysicalMaterial({ color: "#121314", roughness: 0.32, clearcoat: 0.5, clearcoatRoughness: 0.3 }),
      peCut: new THREE.MeshStandardMaterial({ color: "#2a2b2d", roughness: 0.7, side: THREE.DoubleSide }),
      copper: new THREE.MeshStandardMaterial({ color: "#d1803f", metalness: 1, roughness: 0.28 }),
      steel: new THREE.MeshStandardMaterial({ color: "#c4c8cc", metalness: 1, roughness: 0.25 }),
      galv: new THREE.MeshStandardMaterial({ color: "#9aa0a3", metalness: 1, roughness: 0.42 }),
      yarn: new THREE.MeshStandardMaterial({ color: "#2b2a26", roughness: 0.95 }),
      tube: new THREE.MeshStandardMaterial({ color: "#e4e7ea", metalness: 1, roughness: 0.18 }),
      gel: new THREE.MeshStandardMaterial({ color: "#f3e7b0", roughness: 0.2, transparent: true, opacity: 0.55 }),
    }),
    [],
  );
  const fiberMats = useMemo(() => FIBER_COLORS.slice(0, 8).map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.35, emissive: c, emissiveIntensity: 0 })), []);
  useLayoutEffect(() => {
    fiberMats.forEach((fm) => (fm.emissiveIntensity = fiberLight * 0.35));
  });
  return (
    <group>
      {/* outer polyethylene sheath */}
      <mesh geometry={cyl(1.0, -L, 0)} material={m.pe} castShadow receiveShadow />
      <mesh geometry={capRing(0.63, 1.0)} material={m.peCut} position={[0, 0, 0]} />
      {/* copper conductor tube */}
      <mesh geometry={cyl(0.62, -L, 1.4)} material={m.copper} castShadow />
      <mesh geometry={capRing(0.5, 0.62)} material={m.copper} position={[1.4, 0, 0]} />
      {/* steel strength wires */}
      {parts.wires.map((g, i) => (
        <mesh key={i} geometry={g} material={m.steel} castShadow />
      ))}
      {/* stainless tube with the fibres */}
      <mesh geometry={cyl(0.3, -L, 4.2)} material={m.tube} castShadow />
      <mesh geometry={capRing(0.2, 0.3)} material={m.tube} position={[4.2, 0, 0]} />
      <mesh position={[4.21, 0, 0]} rotation={[0, Math.PI / 2, 0]}>
        <circleGeometry args={[0.2, 32]} />
        <primitive object={m.gel} attach="material" />
      </mesh>
      {parts.fibers.map((g, i) => (
        <mesh key={i} geometry={g} material={fiberMats[i]} castShadow />
      ))}
      {armoured ? (
        <>
          {parts.armour.map((g, i) => (
            <mesh key={`a${i}`} geometry={g} material={m.galv} castShadow />
          ))}
          <mesh geometry={cyl(1.55, -L, -3.2)} material={m.yarn} castShadow receiveShadow />
          <mesh geometry={capRing(1.0, 1.55)} material={m.yarn} position={[-3.2, 0, 0]} />
        </>
      ) : null}
      {t < -1 ? null : null}
    </group>
  );
};

/** light streaks running along the fibres + glowing tips */
export const FiberLight: React.FC<{ t: number; k: number }> = ({ t, k }) => {
  const curves = useMemo(() => fiberCurves(4.2, 3.6), []);
  const items = useMemo(
    () =>
      curves.map((c, i) => {
        const len = c.getLength();
        const g = new THREE.TubeGeometry(c, 80, 0.048, 8, false);
        const mat = new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
          toneMapped: false,
          uniforms: { uT: { value: 0 }, uK: { value: 0 }, uLen: { value: len }, uOff: { value: i * 0.37 } },
          vertexShader: `varying float vU; void main(){ vU = uv.x; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
          fragmentShader: `uniform float uT; uniform float uK; uniform float uLen; uniform float uOff; varying float vU;
            void main(){ float p = fract(vU * 1.6 - uT * 1.3 + uOff); float a = pow(p, 5.0) * smoothstep(1.0, 0.96, p);
              a = (a * 1.4 + 0.12) * uK; gl_FragColor = vec4(vec3(0.75, 0.95, 1.0) * a * 2.2, a); }`,
        });
        const tip = c.getPoint(1);
        return { g, mat, tip };
      }),
    [curves],
  );
  useLayoutEffect(() => {
    items.forEach((it) => {
      it.mat.uniforms.uT.value = t;
      it.mat.uniforms.uK.value = k;
    });
  });
  if (k <= 0) return null;
  return (
    <group>
      {items.map((it, i) => (
        <group key={i}>
          <mesh geometry={it.g} material={it.mat} />
          <mesh position={it.tip}>
            <sphereGeometry args={[0.07, 12, 10]} />
            <meshBasicMaterial color={new THREE.Color("#bff4ff").multiplyScalar(3 * k)} toneMapped={false} />
          </mesh>
        </group>
      ))}
    </group>
  );
};

/* ruler, 30 cm */
const rulerTex = () =>
  canvasTex(
    "ruler",
    3072,
    256,
    (ctx, w, h) => {
      ctx.fillStyle = "#f4efe2";
      ctx.fillRect(0, 0, w, h);
      const px = (w - 72) / 30;
      ctx.fillStyle = "#1d1d1d";
      ctx.font = "700 44px sans-serif";
      ctx.textAlign = "center";
      for (let mm = 0; mm <= 300; mm++) {
        const x = 36 + (mm / 10) * px;
        const l = mm % 10 === 0 ? 92 : mm % 5 === 0 ? 62 : 38;
        ctx.fillRect(x - 1.5, 0, 3, l);
        if (mm % 10 === 0) ctx.fillText(String(mm / 10), x, 150);
      }
      ctx.font = "600 30px sans-serif";
      ctx.fillText("cm", 36 + px * 0.5, 220);
    },
    true,
  );
export const Ruler: React.FC<{ position: [number, number, number]; rotation?: [number, number, number] }> = ({ position, rotation = [0, 0, 0] }) => {
  const mat = useMemo(() => {
    const tx = rulerTex().clone();
    tx.needsUpdate = true;
    tx.wrapS = tx.wrapT = THREE.ClampToEdgeWrapping;
    return new THREE.MeshStandardMaterial({ map: tx, roughness: 0.5 });
  }, []);
  return (
    <group position={position} rotation={rotation}>
      <mesh position={[15, 0.1, 0]} castShadow receiveShadow>
        <boxGeometry args={[31.2, 0.2, 3.2]} />
        <meshStandardMaterial color="#e9e3d3" roughness={0.5} />
      </mesh>
      <mesh position={[15, 0.205, 0]} rotation={[-Math.PI / 2, 0, 0]} material={mat}>
        <planeGeometry args={[31.2, 2.6]} />
      </mesh>
    </group>
  );
};

/* garden hose with a cut end (outer Ø 2 cm) */
const hoseTex = () =>
  canvasTex("hose", 64, 256, (ctx, w, h) => {
    ctx.fillStyle = "#2f9a43";
    ctx.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 16) {
      ctx.fillStyle = "rgba(255,255,255,0.10)";
      ctx.fillRect(0, y, w, 4);
      ctx.fillStyle = "rgba(0,0,0,0.12)";
      ctx.fillRect(0, y + 9, w, 3);
    }
    ctx.fillStyle = "#f2c230";
    ctx.fillRect(w * 0.42, 0, w * 0.16, h);
  });
export const Hose: React.FC<{ pts: [number, number, number][] }> = ({ pts }) => {
  const { outer, inner, end, dir } = useMemo(() => {
    const c = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)));
    const outer = new THREE.TubeGeometry(c, 200, 1.0, 40, false);
    const inner = new THREE.TubeGeometry(c, 200, 0.74, 32, false);
    return { outer, inner, end: c.getPoint(1), dir: c.getTangent(1) };
  }, [pts]);
  const mat = useMemo(() => {
    const tx = hoseTex().clone();
    tx.needsUpdate = true;
    tx.repeat.set(60, 1);
    return new THREE.MeshPhysicalMaterial({ map: tx, roughness: 0.35, clearcoat: 0.6, clearcoatRoughness: 0.25 });
  }, []);
  const q = useMemo(() => new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), dir), [dir]);
  return (
    <group>
      <mesh geometry={outer} material={mat} castShadow receiveShadow />
      <mesh geometry={inner}>
        <meshStandardMaterial color="#123d1c" roughness={0.8} side={THREE.BackSide} />
      </mesh>
      <mesh position={end} quaternion={q}>
        <ringGeometry args={[0.74, 1.0, 48]} />
        <meshStandardMaterial color="#3aa84f" roughness={0.6} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
};

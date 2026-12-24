import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill } from "remotion";
import { Stage } from "../three/Stage";
import { CameraRig } from "../three/Env";
import { Anchor, CABLE_R, Cable, MarineSnow, Rays, Rocks, Sand, SeabedEnv, Silt, WATER, cablePoints, cableZ, sandTex, seabedH, seabedLow } from "../three/Seabed";
import { canvasTex, fbm } from "../three/texload";
import { CableEnd, TrawlNet } from "../three/Gear";
import { Bubbles, Person, Shark } from "../three/Creatures";
import { RoomEnv } from "../three/Studio";
import { easeInOut, ip, rand } from "../theme";
import { BigNum, DataTag, Label } from "../ui/Kit";
import { CamT, Layer, V3, camPath, lerp, proj, useT, win } from "./common";
import { CableStudio, W } from "./Intro";

export const BRIGHT = { top: "#3a9cb0", mid: "#17606f", deep: "#0a3540" };
export const DEEP = { top: "#123e5a", mid: "#0a2436", deep: "#030c14" };

/* shared shallow seabed set */
const SeaFloor: React.FC<{
  t: number;
  cam: CamT;
  fog?: number;
  exposure?: number;
  palette?: { top: string; mid: string; deep: string };
  sand?: string;
  caus?: number;
  rays?: number;
  rocks?: number;
  bloom?: number;
  children?: React.ReactNode;
}> = ({ t, cam, fog = 0.06, exposure = 1.2, palette = BRIGHT, sand = "#cfc6a8", caus = 1, rays = 0.24, rocks = 60, bloom = 0.2, children }) => (
  <Stage bloom={bloom} threshold={0.85}>
    <SeabedEnv fog={fog} exposure={exposure} palette={palette} />
    <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
    <Sand t={t} cx={Math.round(cam.pos[0] / 10) * 10} cz={Math.round(cam.pos[2] / 10) * 10} caus={caus} color={sand} />
    {rocks > 0 ? <Rocks t={t} seed={3} n={rocks} area={[cam.pos[0] - 25, cam.pos[0] + 30, cam.pos[2] - 30, cam.pos[2] + 4]} avoidZ={[0, 0.9]} /> : null}
    {children}
    <MarineSnow t={t} center={cam.pos} />
    {rays > 0 ? <Rays t={t} center={[cam.pos[0], 0, cam.pos[2] - 6]} opacity={rays} /> : null}
  </Stage>
);

/** a cable broken at x = 0: two pieces, ends pushed apart, frayed ends */
const BrokenCable: React.FC<{ t: number; r?: number; gap?: number }> = ({ t, r = CABLE_R, gap = 0.22 }) => {
  const liftL = (x: number): [number, number] => [0, 0.32 * Math.exp(-Math.pow(x / 1.4, 2))];
  const liftR = (x: number): [number, number] => [0, -0.2 * Math.exp(-Math.pow(x / 1.6, 2))];
  const endL = useMemo(() => {
    const p = cablePoints(-0.6, -gap, 4, liftL, r);
    return { pos: p[4].toArray() as V3, dir: p[4].clone().sub(p[3]).normalize().toArray() as V3 };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [r, gap]);
  const endR = useMemo(() => {
    const p = cablePoints(gap, 0.6, 4, liftR, r);
    return { pos: p[0].toArray() as V3, dir: p[0].clone().sub(p[1]).normalize().toArray() as V3 };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [r, gap]);
  return (
    <>
      <Cable t={t} x0={-45} x1={-gap} lift={liftL} liftKey="L" r={r} />
      <Cable t={t} x0={gap} x1={45} lift={liftR} liftKey="R" r={r} />
      <CableEnd position={endL.pos} dir={endL.dir} r={r} />
      <CableEnd position={endR.pos} dir={endR.dir} r={r} />
    </>
  );
};

/* ======================= 7. DAMAGE ======================= */
export const DamageShot: React.FC = () => {
  const t = useT(); // 0..5.85
  const z0 = cableZ(0);
  const cam = camPath(t, [
    { t: 0, pos: [-3.2, 1.5, z0 + 2.6], look: [0.2, 0.42, z0], fov: 42 },
    { t: 5.85, pos: [-1.6, 1.1, z0 + 2.4], look: [0.1, 0.36, z0], fov: 42 },
  ]);
  const brk = proj([0, seabedLow(0, z0) + 0.05, z0], cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <SeaFloor t={t + 30} cam={cam}>
        <BrokenCable t={t + 30} />
        <Silt t={t} at={[0.1, seabedH(0.1, z0 - 0.3), z0 - 0.3]} k={0.35} seed={4} />
      </SeaFloor>
      <DataTag text="ICPC · ±150–200 GANGGUAN / TAHUN" at={0.2} />
      <Label text="KABEL PUTUS" at={0.8} x={brk.x + 120} y={brk.y + 340} to={brk} tone="red" />
      <BigNum at={2.6} num="150–200" sub="KABEL RUSAK SETIAP TAHUN" top={470} size={170} />
    </AbsoluteFill>
  );
};

/* ======================= 8. SHARK? NO ======================= */
export const SharkShot: React.FC = () => {
  const t = useT(); // 0..1.7
  const z0 = cableZ(0);
  const cam: CamT = { pos: [0.6, 1.3, z0 + 6.6], look: [-0.2, 0.8, z0], fov: 44 };
  const sx = lerp(-3.4, 1.2, t / 1.7);
  const sp = proj([sx + 0.6, 1.25, z0 + 0.4], cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <SeaFloor t={t + 50} cam={cam}>
        <Cable t={t + 50} />
        <Shark t={t} position={[sx, 1.15, z0 + 0.4]} yaw={0.08} length={2.5} />
      </SeaFloor>
      <Label text="HIU" at={1.0} x={sp.x} y={sp.y - 260} to={sp} tone="red" cross size={36} />
    </AbsoluteFill>
  );
};

/* ======================= 9. ANCHOR ======================= */
export const AnchorShot: React.FC = () => {
  const t = useT(); // 0..1.9
  const zA = lerp(-1.6, 0.95, ip(t, [0, 1.9], [0, 1], (x) => x));
  const z0 = cableZ(0);
  const hook = ip(zA, [z0 - 0.35, z0 + 0.05], [0, 1], (x) => x);
  const drag = Math.max(0, zA - (z0 - 0.1)) * 0.85;
  const lift = (x: number): [number, number] => [0.12 * hook * Math.exp(-Math.pow(x / 1.6, 2)), drag * Math.exp(-Math.pow(x / 2.4, 2))];
  const cam = camPath(t, [
    { t: 0, pos: [-3.4, 1.55, z0 + 3.3], look: [0.1, 0.3, z0 - 0.5], fov: 44 },
    { t: 1.9, pos: [-2.9, 1.4, z0 + 3.0], look: [0.1, 0.3, z0 - 0.2], fov: 44 },
  ]);
  const ap = proj([0, 0.55, zA - 0.15], cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <SeaFloor t={t + 80} cam={cam} fog={0.055}>
        <Cable t={t + 80} lift={lift} liftKey={zA.toFixed(3)} />
        <Anchor position={[0, seabedH(0, zA) - 0.06, zA]} yaw={0} tilt={1.12} scale={0.55} chainDir={[0, 0.75, 1]} />
        <Silt t={t} at={[0, seabedH(0, zA - 0.35), zA - 0.35]} k={0.55} />
        <Silt t={t} at={[0.15, seabedH(0.15, zA - 1.1), zA - 1.1]} k={0.85} seed={9} />
      </SeaFloor>
      <Label text="JANGKAR KAPAL" at={0.35} x={ap.x - 60} y={ap.y - 300} to={ap} tone="orange" />
    </AbsoluteFill>
  );
};

/* ======================= 10. TRAWL NET ======================= */
export const NetShot: React.FC = () => {
  const t = useT(); // 0..3.05
  const zN = lerp(-6.5, 5.5, t / 3.05);
  const z0 = cableZ(0);
  const over = ip(zN, [z0 - 0.2, z0 + 1.2], [0, 1], (x) => x);
  const lift = (x: number): [number, number] => [0.06 * over * Math.exp(-Math.pow(x / 3, 2)), over * 0.35 * Math.exp(-Math.pow(x / 4, 2))];
  const cam = camPath(t, [
    { t: 0, pos: [-13.5, 3.6, 7.5], look: [0, 0.6, -0.5], fov: 44 },
    { t: 3.05, pos: [-12, 3.2, 8.5], look: [0, 0.6, 0.8], fov: 44 },
  ]);
  const np = proj([0, 1.6, zN - 2], cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <SeaFloor t={t + 90} cam={cam} fog={0.045} rocks={40}>
        <Cable t={t + 90} lift={lift} liftKey={over.toFixed(3)} />
        <TrawlNet t={t} position={[0, 0, zN]} warpTo={[0, 16, 40]} />
        {[0, 1, 2].map((i) => (
          <Silt key={i} t={t} at={[(i - 1) * 3.5, seabedH((i - 1) * 3.5, zN - 1), zN - 1 - i * 0.5]} k={0.8} seed={i * 11 + 2} />
        ))}
      </SeaFloor>
      <DataTag text="ICPC · ±2/3 KERUSAKAN: JANGKAR & JARING" at={1.0} />
      <Label text="JARING NELAYAN" at={0.3} x={np.x} y={np.y - 300} to={np} tone="orange" />
    </AbsoluteFill>
  );
};

/* ======================= 11. BURIED NEAR SHORE (cross-section) ======================= */
const strataTex = () =>
  canvasTex("strata", 1024, 512, (ctx, w, h) => {
    const img = ctx.createImageData(w, h);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        const d = y / h + (fbm(x / 120, y / 40, 3) - 0.5) * 0.12;
        const band = d < 0.35 ? [214, 192, 146] : d < 0.62 ? [188, 160, 112] : [146, 124, 92];
        const n = (fbm(x / 6, y / 6, 2) - 0.5) * 40 + (rand(x * 3.1 + y * 7.7) - 0.5) * 22;
        img.data[i] = band[0] + n;
        img.data[i + 1] = band[1] + n;
        img.data[i + 2] = band[2] + n * 0.8;
        img.data[i + 3] = 255;
      }
    ctx.putImageData(img, 0, 0);
    for (let k = 0; k < 220; k++) {
      ctx.fillStyle = `rgba(${90 + rand(k) * 60},${80 + rand(k + 1) * 50},${70},0.8)`;
      ctx.beginPath();
      ctx.ellipse(rand(k + 2) * w, h * 0.4 + rand(k + 3) * h * 0.6, 3 + rand(k + 4) * 7, 2 + rand(k + 5) * 5, rand(k + 6) * 3, 0, Math.PI * 2);
      ctx.fill();
    }
  });

const BX = 6;
const BD = 3;
const BZ = 4;
const TR = { w: 0.8, b: 0.18, d: 1.25 };
const blockShape = () => {
  const s = new THREE.Shape();
  s.moveTo(-BX, -BD);
  s.lineTo(BX, -BD);
  s.lineTo(BX, 0);
  s.lineTo(TR.w, 0);
  s.lineTo(TR.b, -TR.d);
  s.lineTo(-TR.b, -TR.d);
  s.lineTo(-TR.w, 0);
  s.lineTo(-BX, 0);
  s.closePath();
  return s;
};
const fillShape = (k: number) => {
  const top = -TR.d + TR.d * k + (k >= 1 ? 0.06 : 0);
  const wAt = (y: number) => TR.b + (TR.w - TR.b) * ((y + TR.d) / TR.d);
  const s = new THREE.Shape();
  s.moveTo(-TR.b, -TR.d);
  s.lineTo(TR.b, -TR.d);
  s.lineTo(Math.min(TR.w, wAt(top)) + (k >= 1 ? 0.25 : 0), top);
  if (k >= 1) s.quadraticCurveTo(0, top + 0.12, -TR.w - 0.25, top);
  else s.lineTo(-wAt(top), top);
  s.closePath();
  return s;
};

const SectionBlock: React.FC<{ fill: number }> = ({ fill }) => {
  const mats = useMemo(() => {
    const st = strataTex().clone();
    st.needsUpdate = true;
    st.wrapS = st.wrapT = THREE.ClampToEdgeWrapping;
    st.repeat.set(1 / (2 * BX), 1 / BD);
    st.offset.set(0.5, 1);
    const sd = sandTex().clone();
    sd.needsUpdate = true;
    sd.repeat.set(0.35, 0.35);
    return {
      cap: new THREE.MeshStandardMaterial({ map: st, roughness: 1 }),
      top: new THREE.MeshStandardMaterial({ map: sd, color: "#e3d6b4", roughness: 1 }),
      fillCap: new THREE.MeshStandardMaterial({ color: "#e6cf98", roughness: 1 }),
    };
  }, []);
  const block = useMemo(() => {
    const g = new THREE.ExtrudeGeometry(blockShape(), { depth: 2 * BZ, bevelEnabled: false });
    g.translate(0, 0, -BZ);
    return g;
  }, []);
  const fillGeo = useMemo(() => {
    if (fill <= 0.001) return null;
    const g = new THREE.ExtrudeGeometry(fillShape(Math.min(1, fill)), { depth: 2 * BZ * Math.min(1, 0.15 + fill), bevelEnabled: false, curveSegments: 12 });
    g.translate(0, 0, BZ - 2 * BZ * Math.min(1, 0.15 + fill));
    return g;
  }, [fill]);
  return (
    <group>
      <mesh geometry={block} material={[mats.cap, mats.top]} receiveShadow castShadow />
      {fillGeo ? <mesh geometry={fillGeo} material={[mats.fillCap, mats.top]} castShadow receiveShadow /> : null}
      {/* armoured cable lying in the trench, running along z */}
      <mesh position={[0, -TR.d + 0.075, 0]} rotation={[Math.PI / 2, 0, 0]} castShadow>
        <cylinderGeometry args={[0.075, 0.075, 2 * BZ + 0.02, 24]} />
        <meshStandardMaterial color="#1b1c1d" roughness={0.6} />
      </mesh>
      {[
        [0.076, "#1b1c1d"],
        [0.06, "#9aa0a3"],
        [0.042, "#141516"],
        [0.02, "#d1803f"],
      ].map(([r, c], i) => (
        <mesh key={i} position={[0, -TR.d + 0.075, BZ + 0.012 + i * 0.002]}>
          <circleGeometry args={[r as number, 32]} />
          <meshStandardMaterial color={c as string} roughness={0.5} metalness={i === 1 || i === 3 ? 0.8 : 0} />
        </mesh>
      ))}
      {/* sea water above the block */}
      <mesh position={[0, 1.3, 0]}>
        <boxGeometry args={[2 * BX, 2.6, 2 * BZ]} />
        <meshStandardMaterial color="#4cb6d6" transparent opacity={0.3} roughness={0.1} depthWrite={false} />
      </mesh>
      <mesh position={[0, 2.6, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[2 * BX, 2 * BZ]} />
        <meshStandardMaterial color="#9fe2f2" transparent opacity={0.45} roughness={0.05} metalness={0.1} depthWrite={false} />
      </mesh>
    </group>
  );
};

/** vertical dimension line between two screen points + label */
const Dim: React.FC<{ a: { x: number; y: number }; b: { x: number; y: number }; text: string; at: number; t: number }> = ({ a, b, text, at, t }) => {
  const p = ip(t, [at, at + 0.3], [0, 1]);
  if (p <= 0) return null;
  return (
    <AbsoluteFill style={{ opacity: p, pointerEvents: "none" }}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#1d2420" strokeWidth={4} />
        <line x1={a.x - 16} y1={a.y} x2={a.x + 16} y2={a.y} stroke="#1d2420" strokeWidth={4} />
        <line x1={b.x - 16} y1={b.y} x2={b.x + 16} y2={b.y} stroke="#1d2420" strokeWidth={4} />
      </svg>
      <div style={{ position: "absolute", left: (a.x + b.x) / 2 + 22, top: (a.y + b.y) / 2 - 24, background: "white", border: "2px solid #1d2420", borderRadius: 8, padding: "4px 12px", fontFamily: "JetBrains Mono", fontWeight: 800, fontSize: 26 }}>{text}</div>
    </AbsoluteFill>
  );
};

export const BuryShot: React.FC = () => {
  const t = useT(); // 0..5.8 (section until 4.05, then armour close-up)
  const fill = ip(t, [1.75, 2.9], [0, 1], (x) => x);
  const cam = camPath(t, [
    { t: 0, pos: [1.3, 0.4, BZ + 5.8], look: [0.1, -1.1, 0], fov: 46 },
    { t: 4.05, pos: [0.7, 0.2, BZ + 4.9], look: [0.1, -1.15, 0], fov: 46 },
  ]);
  const cEnd = proj([0, -TR.d + 0.075, BZ], cam);
  const sTop = proj([0.98, 0.0, BZ], cam);
  const sBot = proj([0.98, -TR.d + 0.075, BZ], cam);
  const sand = proj([0.25, -0.55, BZ], cam);
  const acam = camPath(t - 4.05, [
    { t: 0, pos: W([-3, 10, 15]), look: W([-3.5, 0.8, 0]), fov: 34 },
    { t: 1.75, pos: W([-2.0, 8.5, 12.5]), look: W([-3.0, 0.8, 0]), fov: 34 },
  ]);
  const wire = proj(W([-2.2, 2.1, 0.5]), acam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Layer o={win(t, -1, 4.05, 0.1)}>
        <Stage bloom={0.1} threshold={0.95}>
          <RoomEnv bg="#cfe6ee" exposure={0.95} env={0.6} fog={["#cfe6ee", 30, 90]} />
          <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
          <hemisphereLight args={["#ffffff", "#9a8a70", 0.5]} />
          <directionalLight position={[-6, 14, 10]} intensity={2.0} castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-10} shadow-camera-right={10} shadow-camera-top={10} shadow-camera-bottom={-10} shadow-bias={-0.0006} />
          <SectionBlock fill={fill} />
        </Stage>
        <DataTag text="ILUSTRASI · KEDALAMAN KUBUR ±1–2 M" at={0.2} />
        <Label text="KABEL" at={0.5} x={cEnd.x - 230} y={cEnd.y + 60} to={cEnd} tone="dark" />
        <Label text="PASIR" at={2.6} x={sand.x - 250} y={sand.y - 170} to={sand} tone="orange" />
        <Dim a={sTop} b={sBot} text="±1–2 M" at={2.9} t={t} />
      </Layer>
      <Layer o={win(t, 4.05, 99, 0.1)}>
        <CableStudio t={t} cam={acam} hose={0} dark={0} light={0} armoured />
        <DataTag text="KABEL DEKAT PANTAI · BERLAPIS BAJA" at={4.15} />
        <Label text="KAWAT BAJA" at={4.25} x={wire.x - 40} y={wire.y - 230} to={wire} tone="blue" />
      </Layer>
    </AbsoluteFill>
  );
};

/* ======================= 12. DEEP OCEAN PROFILE ======================= */
const prof = (x: number) => {
  // shelf -> slope -> abyssal plain (illustrative, depth exaggerated)
  const shelf = -3.5 - x * 0.04;
  const plain = -42 + Math.sin(x * 0.13) * 0.8;
  const k = THREE.MathUtils.smoothstep(x, 34, 62);
  return shelf * (1 - k) + plain * k;
};
const PX = 130;
const PZ = 9;
const DeepSection: React.FC = () => {
  const geos = useMemo(() => {
    const ground = new THREE.Shape();
    ground.moveTo(0, -58);
    ground.lineTo(PX, -58);
    for (let x = PX; x >= 0; x -= 1) ground.lineTo(x, prof(x));
    ground.closePath();
    const water = new THREE.Shape();
    water.moveTo(0, 0);
    for (let x = 0; x <= PX; x += 1) water.lineTo(x, prof(x) + 0.02);
    water.lineTo(PX, 0);
    water.closePath();
    const g = new THREE.ExtrudeGeometry(ground, { depth: 2 * PZ, bevelEnabled: false });
    g.translate(0, 0, -PZ);
    const w = new THREE.ExtrudeGeometry(water, { depth: 2 * PZ, bevelEnabled: false });
    w.translate(0, 0, -PZ);
    const cablePts: THREE.Vector3[] = [];
    for (let x = 0; x <= PX; x += 0.5) cablePts.push(new THREE.Vector3(x, prof(x) + 0.3, PZ + 0.35));
    const cable = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(cablePts), 400, 0.3, 10, false);
    return { g, w, cable };
  }, []);
  const mats = useMemo(() => {
    const st = strataTex().clone();
    st.needsUpdate = true;
    st.wrapS = st.wrapT = THREE.RepeatWrapping;
    st.repeat.set(1 / 25, 1 / 30);
    const water = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: { a: { value: new THREE.Color("#7fd6ec") }, b: { value: new THREE.Color("#0a2a4a") } },
      vertexShader: `varying float vY; varying vec3 vN; void main(){ vY = (modelMatrix * vec4(position,1.0)).y; vN = normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
      fragmentShader: `uniform vec3 a; uniform vec3 b; varying float vY; varying vec3 vN;
        void main(){ float k = smoothstep(0.0, -44.0, vY); vec3 c = mix(a, b, pow(k, 0.8)); float al = mix(0.62, 0.95, k) * (abs(vN.z) > 0.5 ? 1.0 : 0.6); gl_FragColor = vec4(c, al); }`,
    });
    return {
      cap: new THREE.MeshStandardMaterial({ map: st, roughness: 1, color: "#d8cbb0" }),
      top: new THREE.MeshStandardMaterial({ color: "#a99a7c", roughness: 1 }),
      water,
    };
  }, []);
  return (
    <group>
      <mesh geometry={geos.g} material={[mats.cap, mats.top]} />
      <mesh geometry={geos.cable}>
        <meshStandardMaterial color="#181919" roughness={0.5} />
      </mesh>
      <mesh geometry={geos.w} material={mats.water} renderOrder={2} />
      <mesh position={[PX / 2, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]} renderOrder={3}>
        <planeGeometry args={[PX, 2 * PZ]} />
        <meshStandardMaterial color="#bfefff" transparent opacity={0.55} roughness={0.05} depthWrite={false} />
      </mesh>
      {/* fishing boat + anchor on the shelf */}
      <group position={[16, 0.35, 2]}>
        <mesh castShadow>
          <boxGeometry args={[6, 1.4, 2.2]} />
          <meshStandardMaterial color="#c0392b" roughness={0.6} />
        </mesh>
        <mesh position={[-0.8, 1.3, 0]}>
          <boxGeometry args={[2.2, 1.4, 1.8]} />
          <meshStandardMaterial color="#f2f2ee" roughness={0.6} />
        </mesh>
      </group>
      <mesh>
        <tubeGeometry args={[new THREE.QuadraticBezierCurve3(new THREE.Vector3(18.5, 0.4, 2), new THREE.Vector3(21, -2, 2), new THREE.Vector3(23, prof(23) + 0.3, 2)), 30, 0.08, 6, false]} />
        <meshStandardMaterial color="#3b3b3b" roughness={0.6} />
      </mesh>
      <Anchor position={[23.2, prof(23.2) - 0.05, 2]} yaw={Math.PI / 2} tilt={1.1} scale={0.55} chainDir={[0, 1, -1]} />
    </group>
  );
};

export const DeepShot: React.FC = () => {
  const t = useT(); // 0..5.15
  const cam = camPath(t, [
    { t: 0, pos: [19, -4, 56], look: [19, -7, 0], fov: 42 },
    { t: 1.7, pos: [27, -6, 60], look: [27, -9, 0], fov: 42 },
    { t: 5.15, pos: [76, -26, 80], look: [76, -30, 0], fov: 42 },
  ]);
  const anc = proj([23, prof(23) + 0.6, 2], cam);
  const deep = proj([79, prof(79) + 0.6, PZ + 0.35], cam);
  const shelfD = proj([10, prof(10), PZ], cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Stage bloom={0.1} threshold={0.95}>
        <RoomEnv bg="#d6ecf3" exposure={0.95} env={0.6} />
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <hemisphereLight args={["#ffffff", "#8090a0", 0.6]} />
        <directionalLight position={[20, 60, 40]} intensity={1.8} />
        <DeepSection />
      </Stage>
      <DataTag text="ILUSTRASI · SKALA DIPERKECIL" at={0.2} />
      <Label text="JANGKAR & JARING: ±0–200 M" at={0.3} out={2.3} x={anc.x + 40} y={anc.y + 220} to={anc} tone="orange" />
      <Label text="DANGKAL" at={0.5} out={2.3} x={shelfD.x + 60} y={shelfD.y + 90} to={null} tone="dark" />
      <Label text="LAUT DALAM ±4.000 M" at={2.2} x={deep.x - 60} y={deep.y - 400} to={deep} tone="dark" />
      <Label text="AMAN DARI JANGKAR" at={3.3} x={deep.x - 60} y={deep.y - 300} to={null} tone="green" />
    </AbsoluteFill>
  );
};

/* ======================= 13. BROKEN AT 5 KM ======================= */
export const BreakShot: React.FC = () => {
  const t = useT(); // 0..4.85
  const z0 = cableZ(0);
  const cam = camPath(t, [
    { t: 0, pos: [-1.9, 0.9, z0 + 1.6], look: [0.1, 0.3, z0], fov: 42 },
    { t: 4.85, pos: [-1.0, 0.7, z0 + 1.5], look: [0.05, 0.26, z0], fov: 42 },
  ]);
  const brk = proj([0, seabedLow(0, z0) + 0.02, z0], cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <SeaFloor t={t + 140} cam={cam} palette={DEEP} fog={0.11} exposure={1.3} sand="#8c8576" caus={0} rays={0} rocks={25} bloom={0.15}>
        <BrokenCable t={t} r={0.012} gap={0.12} />
        <spotLight position={[cam.pos[0], cam.pos[1] + 1.2, cam.pos[2]]} target-position={[0, 0, z0]} angle={0.7} penumbra={0.8} intensity={30} distance={12} color="#e8f4ff" />
      </SeaFloor>
      <DataTag text="ILUSTRASI · DASAR LAUT DALAM" at={0.2} />
      <Label text="KABEL PUTUS" at={0.4} x={brk.x + 150} y={brk.y + 340} to={brk} tone="red" />
      <BigNum at={2.3} num="5" unit="km" sub="DI BAWAH PERMUKAAN LAUT" top={470} />
    </AbsoluteFill>
  );
};

/* ======================= 14. DIVER CAN'T GO THAT DEEP ======================= */
export const DiverShot: React.FC = () => {
  const t = useT(); // 0..4.45
  const y = -t * 0.7;
  const cam: CamT = { pos: [3.2, y + 0.9, 5.6], look: [0, y - 0.1, 0], fov: 40 };
  const dp = proj([-0.45, y - 0.35, 0], cam);
  const fogK = ip(t, [0, 4.45], [0, 1], (x) => x);
  const pal = useMemo(
    () => ({
      top: `#${new THREE.Color(BRIGHT.top).lerp(new THREE.Color(DEEP.top), fogK).getHexString()}`,
      mid: `#${new THREE.Color(BRIGHT.mid).lerp(new THREE.Color(DEEP.mid), fogK).getHexString()}`,
      deep: `#${new THREE.Color(BRIGHT.deep).lerp(new THREE.Color(DEEP.deep), fogK).getHexString()}`,
    }),
    [fogK],
  );
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Stage bloom={0.2} threshold={0.85}>
        <SeabedEnv fog={0.09} exposure={1.25} palette={pal} />
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Person position={[0, y, 0]} rotation={[0.2, -0.5, 2.35]} diver suit="#253240" skin="#c99a76" legSwing={Math.sin(t * 5) * 0.35} armSwing={0.1} armReach={0.15} kneeBend={0.2} />
        <Bubbles t={t} center={[-0.6, y + 2.2, 0.1]} n={60} box={[0.6, 4.5, 0.6]} size={0.03} speed={1.6} />
        <Rays t={t} center={[0, y + 4, -4]} opacity={0.22} />
        <MarineSnow t={t} center={cam.pos} />
      </Stage>
      <Label text="PENYELAM" at={0.6} x={dp.x + 200} y={dp.y + 330} to={dp} tone="red" cross size={34} />
      <DataTag text="HITUNGAN · 5.000 M ÷ 10 M ≈ 500 ATM" at={2.4} />
      <BigNum at={2.75} num="500×" sub="TEKANAN DI KEDALAMAN 5 KM" top={470} />
    </AbsoluteFill>
  );
};

export const _unused = [WATER, easeInOut, rand, useLayoutEffect, Rocks];

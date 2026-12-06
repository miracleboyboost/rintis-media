import React, { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill } from "remotion";
import { Stage } from "../three/Stage";
import { CameraRig } from "../three/Env";
import { CableNet, Earth, ID_LAND, Landing, R, SpaceEnv, latLon } from "../three/Globe";
import { Cable, MarineSnow, Rays, Rocks, Sand, SeabedEnv, cableZ, seabedLow } from "../three/Seabed";
import { usePreloadTex, canvasTex } from "../three/texload";
import { Satellite } from "../three/Gear";
import { RoomEnv } from "../three/Studio";
import { CableCutaway, FiberLight, Hose, Ruler } from "../three/CableModel";
import { Bubbles } from "../three/Creatures";
import { easeInOut, ip } from "../theme";
import { BigNum, DataTag, Label } from "../ui/Kit";
import { CamT, V3, camPath, lerp, proj, useT } from "./common";

/* ======================= 2. NOT A SATELLITE ======================= */
export const SatShot: React.FC = () => {
  usePreloadTex();
  const t = useT(); // 0..1.6
  const k = easeInOut(Math.min(1, t / 1.6));
  const { cam, sat, q } = useMemo(() => {
    const c = latLon(-14, lerp(100, 104, k), 131);
    const l = latLon(18, lerp(108, 111, k), 100);
    const dir = l.clone().sub(c).normalize();
    const s = c.clone().add(dir.clone().multiplyScalar(19)).add(new THREE.Vector3(1.2, 2.6, 0));
    const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), s.clone().normalize().negate());
    q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), 0.6 + t * 0.12));
    return { cam: { pos: c.toArray() as V3, look: l.toArray() as V3, fov: 42 }, sat: s, q };
  }, [k, t]);
  const sp = proj(sat.toArray() as V3, cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Stage bloom={0.4} threshold={0.8}>
        <SpaceEnv exposure={1.0} />
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <ambientLight intensity={0.25} />
        <directionalLight position={latLon(-5, 60, 1000).toArray()} intensity={2.6} />
        <Earth dim={1} />
        <group position={sat} quaternion={q}>
          <Satellite position={[0, 0, 0]} scale={0.9} />
        </group>
      </Stage>
      <Label text="SATELIT" at={0.72} x={sp.x} y={sp.y - 260} to={{ x: sp.x, y: sp.y - 40 }} tone="red" cross size={36} />
    </AbsoluteFill>
  );
};

/* ======================= 3. DIVE TO THE SEABED ======================= */
const surfaceTex = () =>
  canvasTex("surfaceUnder", 512, 512, (ctx, w, h) => {
    ctx.fillStyle = "#9be6f2";
    ctx.fillRect(0, 0, w, h);
    for (let i = 0; i < 160; i++) {
      ctx.strokeStyle = `rgba(255,255,255,${0.25 + (i % 5) * 0.08})`;
      ctx.lineWidth = 3 + (i % 4);
      ctx.beginPath();
      const x = (i * 97) % w;
      const y = (i * 61) % h;
      ctx.ellipse(x, y, 30 + (i % 7) * 9, 14 + (i % 3) * 6, (i % 9) * 0.4, 0, Math.PI * 2);
      ctx.stroke();
    }
  });
export const WaterSurfaceUnder: React.FC<{ y: number; t: number; center: [number, number] }> = ({ y, t, center }) => {
  const mat = useMemo(() => {
    const tx = surfaceTex().clone();
    tx.needsUpdate = true;
    tx.repeat.set(10, 10);
    return new THREE.MeshBasicMaterial({ map: tx, side: THREE.DoubleSide, fog: true, color: "#cfefff" });
  }, []);
  mat.map!.offset.set(t * 0.02, t * 0.013);
  return (
    <mesh material={mat} position={[center[0], y, center[1]]} rotation={[Math.PI / 2, 0, 0]}>
      <planeGeometry args={[160, 160]} />
    </mesh>
  );
};

export const DiveShot: React.FC = () => {
  const t = useT(); // 0..2.3
  const cam = camPath(t, [
    { t: 0, pos: [-4, 8.8, 5.5], look: [0.5, 3.5, -4], fov: 50 },
    { t: 2.3, pos: [-2.2, 1.05, cableZ(-2.2) + 2.3], look: [2.6, 0.1, cableZ(2.6)], fov: 46 },
  ]);
  const cp = proj([3.4, seabedLow(3.4, cableZ(3.4)) + 0.05, cableZ(3.4)], cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Stage bloom={0.2} threshold={0.85}>
        <SeabedEnv fog={0.05} exposure={1.25} />
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <WaterSurfaceUnder y={12} t={t} center={[cam.pos[0], cam.pos[2]]} />
        <Sand t={t + 10} cx={0} cz={0} />
        <Rocks t={t + 10} seed={5} n={60} area={[-25, 25, -30, 8]} avoidZ={[0, 0.7]} />
        <Cable t={t + 10} />
        <Rays t={t + 10} center={[cam.pos[0], 0, cam.pos[2] - 6]} opacity={0.28} />
        <MarineSnow t={t} center={cam.pos} />
        <Bubbles t={t} center={[cam.pos[0] + 0.5, cam.pos[1], cam.pos[2] - 2]} n={120} box={[4, 9, 3]} size={0.045} speed={2.2} />
      </Stage>
      <Label text="KABEL INTERNET" at={0.55} x={cp.x + 60} y={cp.y - 230} to={cp} tone="dark" />
    </AbsoluteFill>
  );
};

/* ======================= 4–5. CABLE CUT-AWAY IN THE STUDIO (cm) ======================= */
export const YAW = 0.95; // cable runs diagonally: bottom-left -> top-right on screen
export const W = (p: V3): V3 => {
  const c = Math.cos(YAW);
  const s = Math.sin(YAW);
  return [p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c];
};
const HOSE_Z = -4.2;

export const CableStudio: React.FC<{ t: number; cam: CamT; hose: number; dark: number; light: number; armoured?: boolean }> = ({ t, cam, hose, dark, light, armoured = false }) => {
  const hoseX = lerp(-45, 0, easeInOut(Math.min(1, hose)));
  const bg = new THREE.Color("#cfc9be").lerp(new THREE.Color("#070b0e"), dark);
  const floor = new THREE.Color("#c9c2b5").lerp(new THREE.Color("#0d1317"), dark);
  return (
    <Stage bloom={0.15 + light * 1.0} threshold={0.9 - light * 0.3}>
      <RoomEnv bg={`#${bg.getHexString()}`} exposure={0.82 - dark * 0.3} env={0.55 - dark * 0.4} fog={[`#${bg.getHexString()}`, 60, 160]} />
      <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
      <hemisphereLight args={["#ffffff", "#6e665a", 0.35 * (1 - dark * 0.85)]} />
      <directionalLight
        position={[-14, 30, 16]}
        intensity={1.9 * (1 - dark * 0.8)}
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
        shadow-camera-left={-30}
        shadow-camera-right={30}
        shadow-camera-top={30}
        shadow-camera-bottom={-30}
        shadow-bias={-0.0005}
        shadow-radius={5}
      />
      <directionalLight position={[20, 10, -20]} intensity={0.9 * (1 - dark * 0.8)} color="#dfe9ff" />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[600, 600]} />
        <meshStandardMaterial color={`#${floor.getHexString()}`} roughness={0.9} />
      </mesh>
      <group rotation={[0, YAW, 0]}>
        <group position={[0, 1.0, 0]}>
          <CableCutaway fiberLight={light} t={t} armoured={armoured} />
          <FiberLight t={t} k={light} />
        </group>
        <Ruler position={[-26, 0, 3.3]} />
        {hose > 0 ? (
          <group position={[hoseX, 0, 0]}>
            <Hose
              pts={[
                [-70, 1.0, HOSE_Z - 2.5],
                [-35, 1.0, HOSE_Z - 1.2],
                [-14, 1.0, HOSE_Z - 0.3],
                [-2.5, 1.0, HOSE_Z],
              ]}
            />
          </group>
        ) : null}
      </group>
    </Stage>
  );
};

export const SizeShot: React.FC = () => {
  const t = useT(); // 0..6.1
  const cam = camPath(t, [
    { t: 0, pos: W([1.5, 30, 26]), look: W([0.5, 0, 0]), fov: 34 },
    { t: 3.2, pos: W([2.0, 19, 19]), look: W([0.6, 0.5, -0.8]), fov: 34 },
    { t: 6.1, pos: W([0.5, 21, 21]), look: W([-0.6, 0.5, -2.0]), fov: 34 },
  ]);
  const hose = ip(t, [3.9, 4.9], [0, 1], (x) => x);
  const cableP = proj(W([-5, 2.0, 0]), cam);
  const hoseP = proj(W([-6 + lerp(-45, 0, easeInOut(Math.min(1, hose))), 2.0, HOSE_Z - 0.1]), cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <CableStudio t={t} cam={cam} hose={hose} dark={0} light={0} />
      <DataTag text="ILUSTRASI · LAPISAN DISEDERHANAKAN" at={0.2} />
      <Label text="KABEL LAUT DALAM" at={0.6} x={cableP.x + 160} y={cableP.y + 170} to={cableP} tone="dark" />
      <BigNum at={2.95} num="±2" unit="cm" sub="TEBAL KABEL DI LAUT DALAM" top={470} />
      <Label text="SELANG AIR" at={4.6} x={hoseP.x - 60} y={hoseP.y - 170} to={hoseP} tone="green" />
    </AbsoluteFill>
  );
};

export const FiberShot: React.FC = () => {
  const t = useT(); // 0..6.05
  const cam = camPath(t, [
    { t: 0, pos: W([4.5, 14, 13]), look: W([4.8, 0.8, 0]), fov: 34 },
    { t: 3.4, pos: W([7.4, 7.5, 7.0]), look: W([6.9, 1.0, 0.2]), fov: 34 },
    { t: 6.05, pos: W([7.9, 5.6, 5.6]), look: W([7.3, 1.0, 0.3]), fov: 34 },
  ]);
  const dark = ip(t, [3.35, 4.0], [0, 1]);
  const light = ip(t, [3.45, 4.2], [0, 1]);
  const tip = proj(W([7.7, 1.0, 0.35]), cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <CableStudio t={t} cam={cam} hose={0} dark={dark} light={light} />
      <DataTag text="ILUSTRASI · SERAT DIPERBESAR" at={0.2} />
      <Label text="SERAT KACA" at={1.15} out={3.4} x={tip.x - 80} y={tip.y - 240} to={tip} tone="dark" />
      <Label text="≈ SETEBAL RAMBUT" at={2.0} out={3.4} x={tip.x - 80} y={tip.y - 170} to={null} tone="green" />
      <BigNum at={3.6} num="cahaya" sub="DATA DIKIRIM SEBAGAI KEDIPAN CAHAYA" top={470} size={150} />
    </AbsoluteFill>
  );
};

/* ======================= 6. GLOBE ======================= */
export const GlobeShot: React.FC = () => {
  usePreloadTex();
  const t = useT(); // 0..6.45
  const pth = camPath(t, [
    { t: 0, pos: latLon(22, 40, 360).toArray() as V3, look: [0, 0, 0], fov: 34 },
    { t: 3.6, pos: latLon(10, 95, 330).toArray() as V3, look: [0, 0, 0], fov: 34 },
    { t: 6.45, pos: latLon(-1, 114, 210).toArray() as V3, look: [0, 0, 0], fov: 34 },
  ]);
  const progress = ip(t, [0.1, 2.6], [0, 1], (x) => x);
  const idGlow = ip(t, [4.4, 5.0], [0, 1]);
  const marks = ip(t, [4.5, 5.0], [0, 1]);
  const sun = latLon(10, 60, 1000);
  const names = ["JAKARTA", "BATAM", "MANADO"];
  const offs = [
    [-170, 150],
    [-150, -150],
    [120, -170],
  ];
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Stage bloom={0.55} threshold={0.72}>
        <SpaceEnv exposure={1.0} />
        <CameraRig position={pth.pos} lookAt={pth.look} fov={pth.fov} />
        <ambientLight intensity={0.15} />
        <directionalLight position={sun.toArray()} intensity={2.3} />
        <Earth dim={0.85}>
          <CableNet t={t} progress={progress} idGlow={idGlow} pulses={ip(t, [2.2, 3.0], [0, 1])} />
          {ID_LAND.map((ll, i) => (
            <Landing key={i} ll={ll} t={t + i * 0.3} k={marks} />
          ))}
        </Earth>
      </Stage>
      <DataTag text="TELEGEOGRAPHY · ±600 SISTEM KABEL" at={0.2} />
      <BigNum at={2.1} out={4.4} num="500+" sub="KABEL DI DASAR SAMUDRA" top={470} />
      {ID_LAND.map((ll, i) => {
        const p = proj(latLon(ll[0], ll[1], R * 1.01).toArray() as V3, pth);
        return <Label key={i} text={names[i]} at={4.6 + i * 0.15} x={p.x + offs[i][0]} y={p.y + offs[i][1]} to={p} tone="orange" />;
      })}
    </AbsoluteFill>
  );
};

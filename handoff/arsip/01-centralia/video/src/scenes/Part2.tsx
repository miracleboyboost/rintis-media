import React, { useMemo } from "react";
import { AbsoluteFill } from "remotion";
import { Stage } from "../three/Stage";
import { CameraRig } from "../three/Env";
import { Sky } from "../three/Sky";
import { usePreloadTex } from "../three/DamWorld";
import { Particles, Emitter, Glow } from "../three/Fx";
import { Person } from "../three/People";
import { BLOCK, EarthBlock, PIT, SEAMS, pitDig } from "../three/Section";
import { OneHouse, Trees, useMats } from "../three/Town";
import { Cam, project } from "../three/project";
import { Callout } from "../ui/Template";
import { ip, rand } from "../theme";
import { Card, Fade, Photo, Tag, Year, camMove, camPath, useT } from "./common";
import { TownWorld } from "./World";
import { SB, SHAFT, ShaftTop } from "./Part1";

const vents = (n: number, x0: number, x1: number, seed: number, size = 9): Emitter[] =>
  Array.from({ length: n }).map((_, i) => ({ p: [x0 + rand(i * 3.7 + seed) * (x1 - x0), 0.5, -200 + rand(i * 5.1 + seed) * 240] as [number, number, number], r: 2, n: 10, size, rise: 3.2, life: 8, seed: i + seed }));

/* ---------- the maze of old workings ---------- */
export const S06Maze: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const op = 1;
  const cam = camMove(t, 0, 6.2, { pos: [300, 110, 360], look: [-10, -55, -80], fov: 44 }, { pos: [250, 80, 330], look: [-20, -60, -80], fov: 44 });
  const tun = project([40, SEAMS[0].top(40) - 3, -100], cam);
  const seam = project([120, SEAMS[1].top(120) - 3, BLOCK.z1], cam);
  return (
    <AbsoluteFill>
      <Stage>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="overcast" center={[0, -50, -90]} size={460} fogNear={800} fogFar={4200} sunDir={[0.4, 0.7, 0.8]} />
        <EarthBlock t={t} rockOpacity={op} xray={ip(t, [0.8, 2.0], [0, 1])} />
        <TownWorld era="1960" block={BLOCK} dig />
      </Stage>
      <Tag text="ILUSTRASI · PENAMPANG" />
      <Callout anchor={tun} label="Lorong bekas tambang" sub="SEPERTI LABIRIN" dx={150} dy={-220} at={1.8} />
      <Callout anchor={seam} label="Lapisan batu bara" sub="ANTRASIT" dx={-170} dy={170} at={3.0} />
    </AbsoluteFill>
  );
};

/* ---------- May 1962: trash burned in the old strip-mine pit ---------- */
const Trash: React.FC = () => {
  const items = useMemo(
    () =>
      Array.from({ length: 140 }).map((_, i) => {
        const a = rand(i) * Math.PI * 2;
        const r = Math.sqrt(rand(i + 1)) * 0.5;
        const x = PIT.x + Math.cos(a) * PIT.rx * r;
        const z = PIT.z + Math.sin(a) * PIT.rz * r;
        const s = 0.5 + rand(i + 2) * 1.4;
        return { p: [x, pitDig(x, z) + s * 0.3, z] as [number, number, number], s, rot: rand(i + 3) * 3, c: ["#6b5a48", "#4a4a46", "#8a7a5a", "#3a3530", "#7a6a60", "#5a3a2a", "#9a9a90"][i % 7] };
      }),
    [],
  );
  return (
    <>
      {items.map((k, i) => (
        <mesh key={i} position={k.p} rotation={[k.rot, k.rot * 2, 0]} castShadow receiveShadow>
          {i % 3 ? <boxGeometry args={[k.s, k.s * 0.6, k.s * 0.8]} /> : <dodecahedronGeometry args={[k.s * 0.6, 0]} />}
          <meshStandardMaterial color={k.c} roughness={0.95} />
        </mesh>
      ))}
    </>
  );
};
const pitFloorY = pitDig(PIT.x, PIT.z);
const flames = (t0?: number): Emitter[] =>
  Array.from({ length: 9 }).map((_, i) => ({
    p: [PIT.x + (rand(i * 7) - 0.5) * 16, pitFloorY + 0.5, PIT.z + (rand(i * 9) - 0.5) * 16] as [number, number, number],
    r: 1.2,
    n: 16,
    size: 3.2,
    rise: 4,
    life: 1.2,
    seed: i,
    start: t0,
  }));
export const S07Spark: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const cam = camMove(t, 0, 6.7, { pos: [PIT.x + 95, 60, PIT.z + 90], look: [PIT.x, pitFloorY + 2, PIT.z], fov: 40 }, { pos: [PIT.x + 80, 48, PIT.z + 76], look: [PIT.x, pitFloorY + 3, PIT.z], fov: 40 });
  const fire = ip(t, [2.7, 4.0], [0, 1]);
  const smoke: Emitter[] = Array.from({ length: 5 }).map((_, i) => ({ p: [PIT.x + (rand(i) - 0.5) * 14, pitFloorY + 2, PIT.z + (rand(i + 5) - 0.5) * 14] as [number, number, number], r: 2.5, n: 16, size: 7, rise: 4, life: 7, seed: i + 40, amount: fire }));
  const fl = flames();
  return (
    <AbsoluteFill>
      <Stage bloom={0.35} threshold={0.9}>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="overcast" center={[PIT.x, -8, PIT.z]} size={90} fogNear={300} fogFar={2600} />
        <TownWorld era="1960" block={BLOCK} dig />
        <Trash />
        <Glow p={[PIT.x, pitFloorY + 0.4, PIT.z]} r={18 * fire + 0.01} a={0.8 * fire} />
        <pointLight position={[PIT.x, pitFloorY + 4, PIT.z]} color="#ff8a3a" intensity={1500 * fire} distance={90} decay={2} />
        <Particles t={t} emitters={fl.map((e) => ({ ...e, amount: fire }))} color="#ff7a1a" hot="#ffd27a" heat={1} additive opacity={0.28} wind={[0.3, 0, 0]} grow={0.6} />
        <Particles t={t} emitters={smoke} color="#5a5650" opacity={0.5} wind={[2, 0, 0.5]} />
      </Stage>
      <Tag />
      <Year at={0.3} text="1962" />
      <Card at={2.9} k="MEI 1962" v="Sampah dibakar" l="di bekas tambang terbuka" w={640} y={1180} />
    </AbsoluteFill>
  );
};

/* ---------- the fire creeps into the seam and the tunnels ---------- */
export const S08Spread: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const front = ip(t, [1.8, 8.3], [PIT.x - 10, 40], (k) => k);
  const cam = camMove(t, 0, 8.4, { pos: [-150, 30, 260], look: [-200, -30, 0], fov: 44 }, { pos: [-30, 10, 280], look: [-60, -40, 0], fov: 44 });
  const seam = project([Math.min(front, -100) - 20, SEAMS[0].top(-140) - 2.5, BLOCK.z1], cam);
  const tun = project([-80, SEAMS[0].top(-80) - 3, BLOCK.z1], cam);
  const sm = useMemo(() => vents(14, -280, 40, 51, 8), []);
  return (
    <AbsoluteFill>
      <Stage bloom={0.6} threshold={0.82}>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="dusk" center={[-120, -40, -60]} size={360} fogNear={700} fogFar={4000} sunDir={[-0.5, 0.5, 0.7]} />
        <EarthBlock t={t} front={front} />
        <TownWorld era="1960" block={BLOCK} dig />
        <Glow p={[PIT.x, pitFloorY + 0.4, PIT.z]} r={14} a={0.6} />
        <Particles t={t} emitters={sm.filter((e) => e.p[0] < front - 30)} color="#9a948c" opacity={0.3} wind={[1.4, 0, 0.5]} fogColor="#7d6f68" fogNear={700} fogFar={4000} />
      </Stage>
      <Tag text="ILUSTRASI · PENAMPANG" />
      <Callout anchor={seam} label="Lapisan batu bara" sub="API MERAMBAT" dx={160} dy={-160} at={4.1} />
      <Callout anchor={tun} label="Lorong bawah tanah" dx={-150} dy={170} at={6.1} />
    </AbsoluteFill>
  );
};

/* ---------- why it never goes out ---------- */
export const S09Why: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const cam = camPath(t, [
    { t: 0, c: { pos: [50, 6, 215], look: [-10, -30, 0], fov: 44 } },
    { t: 12.7, c: { pos: [25, 4, 185], look: [-20, -30, 0], fov: 44 } },
  ]);
  const coal = project([20, SEAMS[0].top(20) - 1, BLOCK.z1], cam);
  const tunnel = project([-20, SEAMS[0].top(-20) - 2.2, BLOCK.z1], cam);
  const crack = project([0, 0.5, BLOCK.z1 - 10], cam);
  const air: Emitter[] = [-80, -20, 40].map((x, i) => ({ p: [x, SEAMS[0].top(x) - 3, BLOCK.z1 + 2] as [number, number, number], r: 0.8, n: 10, size: 1.6, rise: 0, life: 3.5, seed: 70 + i }));
  const cracks: Emitter[] = [-90, -40, 0, 35, 70].map((x, i) => ({ p: [x, 0.3, BLOCK.z1 - 6 - i * 3] as [number, number, number], r: 0.8, n: 12, size: 5, rise: 2.6, life: 6, seed: 90 + i }));
  const airOn = ip(t, [4.0, 4.6], [0, 1]);
  return (
    <AbsoluteFill>
      <Stage bloom={0.6} threshold={0.82}>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="dusk" center={[0, -30, 0]} size={200} fogNear={600} fogFar={3600} sunDir={[-0.4, 0.5, 0.8]} />
        <EarthBlock t={t} front={320} />
        <TownWorld era="1960" block={BLOCK} dig />
        <Particles t={t} emitters={air.map((e) => ({ ...e, amount: airOn }))} color="#cfe6ff" opacity={0.35} wind={[0, 0, -3]} grow={0.8} fogColor="#7d6f68" />
        <Particles t={t} emitters={cracks} color="#b7b0a6" opacity={0.4} wind={[0.8, 0, 0.3]} fogColor="#7d6f68" />
      </Stage>
      <Tag text="ILUSTRASI · PENAMPANG" />
      <Callout anchor={coal} label="Batu bara" sub="1 · BAHAN BAKAR" dx={160} dy={-330} at={1.9} />
      <Callout anchor={tunnel} label="Lorong tambang" sub="2 · ALIRAN UDARA" dx={170} dy={-20} at={4.0} />
      <Callout anchor={crack} label="Retakan tanah" sub="3 · OKSIGEN BARU" dx={160} dy={-150} at={6.3} />
      <Card at={9.7} k="SEGITIGA API" v="Tak pernah padam" l="bahan bakar + udara + oksigen" w={720} y={1560} />
    </AbsoluteFill>
  );
};

/* ---------- every attempt failed ---------- */
export const S10Fail: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const cam = camMove(t, 0, 4.2, { pos: [300, 140, 380], look: [0, -40, -60], fov: 44 }, { pos: [330, 150, 340], look: [0, -40, -60], fov: 44 });
  const sm = useMemo(() => vents(24, -260, 260, 81), []);
  return (
    <AbsoluteFill>
      <Stage bloom={0.6} threshold={0.82}>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="dusk" center={[0, -40, -90]} size={460} fogNear={700} fogFar={4000} sunDir={[-0.6, 0.45, 0.6]} />
        <EarthBlock t={t + 80} front={320} />
        <TownWorld era="1960" block={BLOCK} dig />
        <Particles t={t + 30} emitters={sm} color="#a9a39a" opacity={0.35} wind={[1.5, 0, 0.6]} fogColor="#7d6f68" fogNear={700} fogFar={4000} />
      </Stage>
      <Photo src="refs/05_Old_Mine_Fire_1969.jpg" at={0.1} credit="Api tambang Centralia, 1969 · U.S. Bureau of Mines (domain publik)" caption="Di dalam tambang, 1969" y={400} h={560} w={760} x={160} rot={-2} />
      <Card at={1.0} k="DIGALI · DISIRAM · DIISI LUMPUR" v="Semua gagal" l="api terus menjalar" w={720} y={1280} />
    </AbsoluteFill>
  );
};

/* ---------- the boy survives ---------- */
export const S11Rescue: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const mats = useMats(null, "winter", "1981");
  const tree = useMemo(() => [{ x: 2.6, z: -2.2, s: 1.0, yaw: 2.2, kind: 1, tone: 0.2 }], []);
  const reach = ip(t, [1.4, 3.0], [0.25, 1]);
  const grab = ip(t, [3.0, 3.6], [0, 1]);
  const pull = ip(t, [3.6, 6.0], [0, 1]);
  const town = t >= 6.4;
  const boyY = -2.95 + grab * 0.74 + pull * 0.3;
  const cam: Cam = town
    ? camMove(t, 6.4, 13.2, { pos: [140, 70, 260], look: [-40, 0, 40], fov: 44 }, { pos: [110, 55, 230], look: [-40, 0, 30], fov: 44 })
    : camMove(t, 0, 6.4, { pos: [4.2, 0.9, 7.6], look: [0, -1.3, -0.7], fov: 42 }, { pos: [3.6, 0.7, 6.6], look: [0, -1.0, -0.8], fov: 42 });
  const steam: Emitter[] = [{ p: [0, -6, -0.2], r: 0.3, n: 18, size: 1.1, rise: 2.2, life: 4, seed: 9 }];
  const townVents: Emitter[] = useMemo(() => Array.from({ length: 16 }).map((_, i) => ({ p: [-180 + rand(i * 3) * 300, 0.3, -150 + rand(i * 7) * 300] as [number, number, number], r: 1.5, n: 10, size: 7, rise: 2.4, life: 7, seed: 200 + i })), []);
  return (
    <AbsoluteFill>
      {!town ? (
        <Stage>
          <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
          <Sky mood="winter" center={[0, -2, -4]} size={30} fogNear={160} fogFar={1600} sunDir={[0.35, 0.7, 1]} />
          <EarthBlock b={SB} t={t} shaft={SHAFT} showTunnels={false} holes={[]} />
          <ShaftTop />
          <OneHouse mats={mats} position={[0, 0, -18]} yaw={Math.PI} color="#ece9e0" />
          <Trees mats={mats} list={tree} season="winter" />
          <mesh position={[0.35, -0.9, -0.3]} rotation={[0, 0, 1.2]}>
            <cylinderGeometry args={[0.04, 0.07, 1.1, 8]} />
            <meshStandardMaterial color="#4a3a2a" roughness={1} />
          </mesh>
          <Person position={[-0.05, boyY + Math.sin(t * 1.3) * 0.03, -0.25]} scale={0.86} pose={{ shL: 3.0, shR: 2.9, shLout: -0.15, shRout: -0.25, elL: 0.15, elR: 0.2, kneeL: 0.5, kneeR: 0.2, hipL: 0.2, head: -0.35 }} coat="#3f5a3a" pants="#3a4a66" hat="#a8322d" />
          {/* cousin kneeling at the edge, reaching down and pulling */}
          <Person position={[0.02, 0.15, -1.9 - pull * 0.12]} pitch={1.47} yaw={0} scale={0.98} pose={{ shL: reach * 1.62 - pull * 0.3, shR: reach * 1.58 - pull * 0.3, shLout: 0.12, shRout: 0.12, elL: 0.05, elR: 0.05, head: 0.0, hipL: 0.05, hipR: -0.05 }} coat="#7a3a2a" pants="#33363d" hat="#2a3a5a" hair="#3a2a1e" />
          <Particles t={t} emitters={steam} color="#efeeea" opacity={0.35} wind={[0, 0, 0.05]} fogColor="#c4c9cc" />
        </Stage>
      ) : (
        <Stage>
          <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
          <Sky mood="winter" center={[-40, 0, 30]} size={300} fogNear={300} fogFar={2600} />
          <TownWorld era="1981" season="winter" />
          <Particles t={t} emitters={townVents} color="#eceae5" opacity={0.4} wind={[1.2, 0, 0.4]} fogColor="#c4c9cc" />
        </Stage>
      )}
      <Fade t={t} at={6.4} />
      <Tag text={town ? "REKONSTRUKSI 3D" : "ILUSTRASI · PENAMPANG"} />
      {!town && <Card at={0.6} out={6.3} k="BERPEGANGAN PADA" v="Akar pohon" l="lalu ditarik keluar sepupunya" w={720} y={1250} />}
      {town && <Photo src="refs/09_Censign.jpg" at={7.0} credit="Papan peringatan di Centralia · JohnDS (domain publik)" caption="Bahaya: api tambang bawah tanah" y={420} h={520} w={720} x={180} rot={2} />}
      {town && <Card at={8.6} k="SEJAK SAAT ITU" v="Kota tak aman" l="untuk ditinggali" w={640} y={1250} />}
    </AbsoluteFill>
  );
};

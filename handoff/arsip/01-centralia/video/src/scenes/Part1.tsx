import React, { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill } from "remotion";
import { Stage } from "../three/Stage";
import { CameraRig } from "../three/Env";
import { Sky } from "../three/Sky";
import { usePreloadTex } from "../three/DamWorld";
import { Earth, SpaceEnv, latLon } from "../three/Earth";
import { Particles, Emitter } from "../three/Fx";
import { Person } from "../three/People";
import { BLOCK, Block, EarthBlock } from "../three/Section";
import { Car, OneHouse, Trees, YARD_HOUSE, townLayout, useMats, carColor, DOWNTOWN, House } from "../three/Town";
import { grassTex } from "../three/Tex";
import { Cam, project } from "../three/project";
import { Callout } from "../ui/Template";
import { T, easeInOut, ip, rand } from "../theme";
import { Card, Fade, Photo, Tag, Year, camMove, camPath, useT, v3 } from "./common";
import { TownWorld } from "./World";

/* ---------- grandmother's back yard (Feb 1981) ---------- */
const YH = townLayout[YARD_HOUSE];
const FWD: [number, number] = [Math.sin(YH.yaw), Math.cos(YH.yaw)];
const SIDE: [number, number] = [FWD[1], -FWD[0]];
const at = (back: number, side: number, y = 0): [number, number, number] => [YH.x - FWD[0] * back + SIDE[0] * side, y, YH.z - FWD[1] * back + SIDE[1] * side];
export const HOLE = at(15, 0);
const HOLE_R = 0.65;

/** yard plate with a real hole in it (replaces the big ground locally) */
const YardPlate: React.FC<{ open: number }> = ({ open }) => {
  const mat = useMemo(() => new THREE.MeshStandardMaterial({ map: grassTex(true), roughness: 0.97 }), []);
  const geo = useMemo(() => {
    const s = new THREE.Shape();
    const S = 40;
    s.moveTo(-S, -S);
    s.lineTo(S, -S);
    s.lineTo(S, S);
    s.lineTo(-S, S);
    s.closePath();
    const h = new THREE.Path();
    h.absarc(0, 0, HOLE_R, 0, Math.PI * 2, true);
    s.holes.push(h);
    const g = new THREE.ShapeGeometry(s, 48);
    g.rotateX(-Math.PI / 2);
    const uv = g.attributes.uv;
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) uv.setXY(i, (p.getX(i) + HOLE[0]) / 24, (p.getZ(i) + HOLE[2]) / 24);
    return g;
  }, []);
  const lid = useMemo(() => {
    const g = new THREE.CircleGeometry(HOLE_R + 0.02, 40);
    g.rotateX(-Math.PI / 2);
    return g;
  }, []);
  const drop = ip(open, [0, 1], [0, 7], (k) => k * k);
  return (
    <group position={[HOLE[0], 0, HOLE[2]]}>
      <mesh geometry={geo} material={mat} receiveShadow position={[0, 0.0, 0]} />
      {/* shaft wall + dark depth */}
      <mesh position={[0, -6, 0]}>
        <cylinderGeometry args={[HOLE_R, HOLE_R * 0.9, 12, 32, 6, true]} />
        <meshStandardMaterial color="#3b3027" roughness={1} side={THREE.BackSide} />
      </mesh>
      <mesh position={[0, -11.9, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[HOLE_R, 32]} />
        <meshBasicMaterial color="#1a0c05" />
      </mesh>
      {/* crumbled rim */}
      <mesh position={[0, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[HOLE_R, HOLE_R + 0.35 * Math.min(1, open * 3), 40]} />
        <meshStandardMaterial color="#5a4636" roughness={1} polygonOffset polygonOffsetFactor={-2} />
      </mesh>
      {open < 1 && <mesh geometry={lid} material={mat} position={[0, 0.005 - drop, 0]} rotation={[open * 0.5, 0, open * 0.3]} />}
    </group>
  );
};

const CAMP = at(22, 5);
const hideNear = (x: number, z: number) => Math.hypot(x - CAMP[0], z - CAMP[2]) < 14;
export const S01Yard: React.FC = () => {
  const t = useT();
  const open = ip(t, [9.05, 9.5], [0, 1], (k) => k);
  const winterTree = useMemo(() => [{ x: at(13.4, -2.6)[0], z: at(13.4, -2.6)[2], s: 1.15, yaw: 0.6, kind: 0, tone: 0.3 }], []);
  const mats = useMats(null, "winter", "1981");
  // boy: walks from the back porch toward the steaming spot, stops, looks down, falls
  const walkK = ip(t, [1.2, 6.2], [0, 1], easeInOut);
  const bp = v3(at(7.5, -0.6), at(14.2, -0.1), walkK);
  const fall = ip(t, [9.1, 9.75], [0, 1], (k) => k * k);
  const boyY = -fall * 2.6;
  const walking = t > 1.2 && t < 6.2;
  const shake = t > 9.0 && t < 9.9 ? Math.sin(t * 70) * 0.06 * ip(t, [9.0, 9.2, 9.9], [0, 1, 0]) : 0;
  const cam = camPath(t, [
    { t: 0, c: { pos: [...at(22.5, 5.5, 2.3)] as [number, number, number], look: at(10.5, -0.8, 1.4), fov: 38 } },
    { t: 6.5, c: { pos: [...at(21, 4.2, 1.9)] as [number, number, number], look: at(14, 0, 0.9), fov: 38 } },
    { t: 10, c: { pos: [...at(20.2, 3.2, 1.7)] as [number, number, number], look: at(15, 0, 0.4), fov: 38 } },
  ]);
  cam.pos = [cam.pos[0] + shake, cam.pos[1] + shake * 0.5, cam.pos[2]];
  const steam: Emitter[] = [
    { p: [HOLE[0], 0.05, HOLE[2]], r: 0.35, n: 16, size: 0.9, rise: 0.75, life: 4.5, seed: 1, amount: 1 - open * 0.3 },
    { p: [at(16.5, 3)[0], 0.05, at(16.5, 3)[2]], r: 0.3, n: 10, size: 0.8, rise: 0.6, life: 4, seed: 2 },
  ];
  const burst: Emitter[] = [{ p: [HOLE[0], 0.1, HOLE[2]], r: 0.35, n: 40, size: 1.0, rise: 3.4, life: 3.4, seed: 5, start: 9.15 }];
  usePreloadTex();
  return (
    <AbsoluteFill>
      <Stage>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="winter" center={HOLE} size={60} fogNear={120} fogFar={1400} />
        <TownWorld era="1981" season="winter" groundHole={[HOLE[0], HOLE[2], 39.9]} hideTrees={hideNear} />
        <YardPlate open={open} />
        <Trees mats={mats} list={winterTree} season="winter" />
        <Person position={[bp[0], boyY, bp[2]]} yaw={Math.atan2(-FWD[0], -FWD[1])} scale={0.86} walk={walking ? t * 6.5 : undefined} pose={fall > 0 ? { shL: 2.6, shR: 2.4, elL: 0.3, elR: 0.4, hipL: 0.4, kneeL: 0.6, head: -0.3 } : { head: ip(t, [6.2, 7.0], [0, 0.55]), spine: ip(t, [6.2, 7.0], [0, 0.12]) }} coat="#3f5a3a" pants="#3a4a66" hat="#a8322d" hair="#5a3a22" />
        <Particles t={t} emitters={steam} color="#eef0f1" opacity={0.3} wind={[0.25, 0, 0.1]} fogColor="#c4c9cc" />
        <Particles t={t} emitters={burst} color="#e6e2dc" opacity={0.32} wind={[0.3, 0, 0.1]} fogColor="#c4c9cc" grow={1.8} />
      </Stage>
      <Tag />
      <Year at={0.4} out={6.8} text="1981" />
    </AbsoluteFill>
  );
};

/* ---------- the 46 m collapse shaft (cut-away) ---------- */
export const SB: Block = { x0: -14, x1: 14, z0: -26, z1: 0, D: 60 };
export const SHAFT = { x: 0, w: 1.3, y0: 0, y1: -46 };

/** top soil plate with a half-hole notch at the cut face */
export const ShaftTop: React.FC<{ season?: "winter" | "summer" }> = ({ season = "winter" }) => {
  const mat = useMemo(() => new THREE.MeshStandardMaterial({ map: grassTex(season === "winter"), roughness: 0.97 }), [season]);
  const geo = useMemo(() => {
    const s = new THREE.Shape();
    const r = SHAFT.w / 2;
    s.moveTo(SB.x0, -SB.z0);
    s.lineTo(SB.x1, -SB.z0);
    s.lineTo(SB.x1, -SB.z1);
    s.lineTo(r, -SB.z1);
    s.absarc(0, -SB.z1, r, 0, Math.PI, false);
    s.lineTo(SB.x0, -SB.z1);
    s.closePath();
    const g = new THREE.ShapeGeometry(s, 32);
    g.rotateX(-Math.PI / 2);
    const uv = g.attributes.uv;
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / 12, p.getZ(i) / 12);
    return g;
  }, []);
  return <mesh geometry={geo} material={mat} receiveShadow />;
};

/** amber depth ruler on the cut face */
export const Ruler: React.FC<{ x: number; y0: number; y1: number; k: number }> = ({ x, y0, y1, k }) => {
  const h = (y0 - y1) * k;
  return (
    <group position={[x, y0, SB.z1 + 0.06]}>
      <mesh position={[0, -h / 2, 0]}>
        <boxGeometry args={[0.18, Math.max(0.01, h), 0.04]} />
        <meshBasicMaterial color={T.accent} toneMapped={false} />
      </mesh>
      {Array.from({ length: 10 }).map((_, i) => {
        const y = -i * 5;
        if (-y > h) return null;
        return (
          <mesh key={i} position={[0.3, y, 0]}>
            <boxGeometry args={[i % 2 ? 0.4 : 0.8, 0.12, 0.04]} />
            <meshBasicMaterial color={T.accent} toneMapped={false} />
          </mesh>
        );
      })}
    </group>
  );
};

export const S02Shaft: React.FC = () => {
  const t = useT();
  const mats = useMats(null, "winter", "1981");
  const cam = camPath(t, [
    { t: 0, c: { pos: [2.2, 0.4, 10.5], look: [0, -1.6, -0.4], fov: 44 } },
    { t: 1.0, c: { pos: [1.6, -2.5, 11], look: [0, -4.5, -0.4], fov: 44 } },
    { t: 3.4, c: { pos: [0.8, -39, 12], look: [0, -44, -0.4], fov: 46 } },
    { t: 5.2, c: { pos: [10, -26, 60], look: [-2, -24, -2], fov: 52 } },
    { t: 7.5, c: { pos: [12, -24, 66], look: [-2, -23, -2], fov: 52 } },
  ]);
  const rk = ip(t, [1.0, 3.4], [0, 1], (k) => k);
  const tree = useMemo(() => [{ x: 2.6, z: -2.2, s: 1.0, yaw: 2.2, kind: 1, tone: 0.2 }], []);
  const steam: Emitter[] = [
    { p: [0, -45, -0.2], r: 0.35, n: 26, size: 1.0, rise: 9, life: 5.5, seed: 3 },
    { p: [0, -20, -0.2], r: 0.3, n: 14, size: 0.9, rise: 6, life: 4, seed: 4 },
    { p: [0, 0.2, -0.2], r: 0.3, n: 14, size: 1.3, rise: 1.4, life: 4, seed: 6 },
  ];
  const c = cam as Cam;
  const lbl1 = project([0.4, -30, -0.2], c);
  const lbl2 = project([0.3, -12, -0.2], c);
  const rulerMid = project([-3.2, -23, SB.z1], c);
  usePreloadTex();
  return (
    <AbsoluteFill>
      <Stage bloom={0.35} threshold={0.85}>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="winter" center={[0, -20, -10]} size={70} fogNear={160} fogFar={1600} sunDir={[0.35, 0.7, 1]} />
        <EarthBlock b={SB} t={t} shaft={SHAFT} showTunnels={false} holes={[]} />
        <ShaftTop />
        <OneHouse mats={mats} position={[0, 0, -18]} yaw={Math.PI} color="#ece9e0" />
        <Trees mats={mats} list={tree} season="winter" />
        {/* the root he held on to */}
        <mesh position={[0.35, -0.9, -0.3]} rotation={[0, 0, 1.2]}>
          <cylinderGeometry args={[0.04, 0.07, 1.1, 8]} />
          <meshStandardMaterial color="#4a3a2a" roughness={1} />
        </mesh>
        <Person position={[-0.05, -2.95, -0.25]} yaw={0} scale={0.86} pose={{ shL: 3.0, shR: 2.9, shLout: -0.15, shRout: -0.25, elL: 0.15, elR: 0.2, kneeL: 0.5, kneeR: 0.2, hipL: 0.2, head: -0.35 }} coat="#3f5a3a" pants="#3a4a66" hat="#a8322d" />
        <Ruler x={-3.2} y0={0} y1={-46} k={rk} />
        <Particles t={t + 10} emitters={steam} color="#efeeea" hot="#ffb27a" heat={0.6} opacity={0.4} wind={[0, 0, 0.05]} fogColor="#c4c9cc" />
      </Stage>
      <Tag text="ILUSTRASI · PENAMPANG" />
      {t > 2.8 && (
        <div style={{ position: "absolute", left: Math.max(40, rulerMid.x - 300), top: rulerMid.y - 70, fontFamily: "Space Grotesk", fontWeight: 700, fontSize: 110, color: T.accent, textShadow: "0 6px 26px rgba(0,0,0,0.7)", opacity: ip(t, [2.8, 3.3], [0, 1]) }}>46 m</div>
      )}
      <Callout anchor={lbl2} label="Uap panas" sub="DARI DALAM TANAH" dx={190} dy={-80} at={4.6} />
      <Callout anchor={lbl1} label="Gas beracun" sub="KARBON MONOKSIDA" dx={190} dy={-40} at={5.7} />
      <Card at={5.4} k="KEDALAMAN LUBANG" v="± 46 m" l="setinggi gedung 15 lantai" w={700} y={1560} />
    </AbsoluteFill>
  );
};

/* ---------- where: globe -> Pennsylvania ---------- */
const CEN_LL: [number, number] = [40.8, -76.34];
export const S03Where: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const R = 100;
  const k = ip(t, [0, 4.2], [4.2, 2.05], easeInOut);
  const dir = latLon(CEN_LL[0] - 6, CEN_LL[1] + 4, 1).normalize();
  const pos = dir.clone().multiplyScalar(R * k);
  const target = latLon(CEN_LL[0], CEN_LL[1], R);
  const c: Cam = { pos: [pos.x, pos.y, pos.z], look: [target.x * 0.55, target.y * 0.55, target.z * 0.55], fov: 40 };
  const mk = latLon(CEN_LL[0], CEN_LL[1], R * 1.01);
  const pin = project([mk.x, mk.y, mk.z], c);
  const pulse = (t * 0.9) % 1;
  return (
    <AbsoluteFill>
      <Stage>
        <CameraRig position={c.pos} lookAt={c.look} fov={c.fov} />
        <SpaceEnv exposure={1.0} />
        <ambientLight intensity={0.25} />
        <directionalLight position={[pos.x * 3 + 200, pos.y * 3 + 150, pos.z * 3]} intensity={2.4} />
        <Earth R={R} spin={0} tilt={false} />
      </Stage>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: ip(t, [3.4, 4.0], [0, 1]) }}>
        <circle cx={pin.x} cy={pin.y} r={14 + pulse * 40} fill="none" stroke={T.accent} strokeWidth={5} opacity={1 - pulse} />
        <circle cx={pin.x} cy={pin.y} r={12} fill={T.accent} stroke="white" strokeWidth={4} />
      </svg>
      <Callout anchor={pin} label="Centralia" sub="PENNSYLVANIA, AMERIKA SERIKAT" dx={160} dy={-200} at={3.6} />
    </AbsoluteFill>
  );
};

/* ---------- fire beneath the town (dusk diorama) ---------- */
const smokeVents = (n: number, front: number, seed = 0): Emitter[] => {
  const out: Emitter[] = [];
  for (let i = 0; i < n; i++) {
    const x = -260 + rand(i * 3.7 + seed) * 520;
    if (x > front) continue;
    const z = -200 + rand(i * 5.1 + seed) * 240;
    out.push({ p: [x, 0.5, z], r: 2, n: 10, size: 9, rise: 3.2, life: 8, seed: i + seed });
  }
  return out;
};
export const S04Fire: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const cam = camMove(t, 0, 7.2, { pos: [470, 150, 430], look: [-20, -48, -60], fov: 42 }, { pos: [380, 120, 470], look: [-20, -52, -60], fov: 42 });
  const vents = useMemo(() => smokeVents(26, 300, 11), []);
  return (
    <AbsoluteFill>
      <Stage bloom={0.6} threshold={0.8}>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="dusk" center={[0, -40, -90]} size={460} fogNear={700} fogFar={4000} sunDir={[-0.6, 0.45, 0.6]} />
        <EarthBlock t={t} front={320} />
        <TownWorld era="1981" block={BLOCK} />
        <Particles t={t + 20} emitters={vents} color="#b9b4ad" opacity={0.35} wind={[1.5, 0, 0.6]} fogColor="#7d6f68" fogNear={700} fogFar={4000} />
      </Stage>
      <Tag text="ILUSTRASI · PENAMPANG" />
      <Year at={3.6} text="1962" />
      <Card at={4.0} k="API BAWAH TANAH" v="Menyala sejak 1962" l="di lapisan batu bara" w={720} y={1180} />
    </AbsoluteFill>
  );
};

/* ---------- the busy coal town (1960s) ---------- */
const Walkers: React.FC<{ t: number }> = ({ t }) => {
  const list = useMemo(
    () =>
      Array.from({ length: 16 }).map((_, i) => ({
        x: (rand(i) < 0.5 ? -1 : 1) * (6.8 + rand(i + 1) * 0.6),
        z0: 30 + rand(i + 2) * 120,
        dir: rand(i + 3) < 0.5 ? -1 : 1,
        sp: 1.1 + rand(i + 4) * 0.4,
        coat: ["#6a2f2a", "#2d3f5a", "#5a5248", "#2f4a38", "#7a6a50", "#3a3a40"][i % 6],
        hat: rand(i + 9) < 0.5 ? "#2a2622" : null,
      })),
    [],
  );
  return (
    <>
      {list.map((w, i) => (
        <Person key={i} position={[w.x, 0.06, w.z0 + w.dir * w.sp * t]} yaw={w.dir > 0 ? 0 : Math.PI} walk={t * 5.6 * w.sp + i} coat={w.coat} hat={w.hat} pants="#2f2f34" />
      ))}
    </>
  );
};
export const S05Then: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const street = t < 4.9;
  const cam = street
    ? camMove(t, 0, 4.9, { pos: [2.5, 3.2, 150], look: [-1, 3.6, 70], fov: 50 }, { pos: [2.5, 3.0, 128], look: [-1, 3.4, 50], fov: 50 })
    : camPath(t, [
        { t: 4.9, c: { pos: [210, 120, 300], look: [20, 0, 10], fov: 46 } },
        { t: 15, c: { pos: [250, 150, 250], look: [10, 0, -10], fov: 46 } },
      ]);
  const church = project([-105, 24, -30], cam);
  const school = project([176, 9, 115], cam);
  const store = project([DOWNTOWN[4].p[0], 9, DOWNTOWN[4].p[2]], cam);
  const hh = townLayout.find((h: House) => h.x > 70 && h.x < 120 && h.z > 150 && h.z < 170) ?? townLayout[100];
  const house = project([hh.x, 8, hh.z], cam);
  const drive = (i: number, z0: number, sp: number) => z0 - sp * t;
  return (
    <AbsoluteFill>
      <Stage>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="overcast" center={street ? [0, 0, 100] : [0, 0, 0]} size={street ? 90 : 420} fogNear={street ? 180 : 500} fogFar={street ? 1600 : 3600} />
        <TownWorld era="1960" cars wires={street} />
        <Car position={[2.2, 0, drive(0, 118, 7)]} yaw={Math.PI} color={carColor(2)} />
        <Car position={[-2.2, 0, 20 + 6 * t]} yaw={0} color={carColor(5)} />
        {street && <Walkers t={t} />}
      </Stage>
      <Fade t={t} at={4.9} />
      <Tag />
      <Card at={5.2} out={8.4} k="MASA JAYA" v="± 2.700 jiwa" l="penduduk kota tambang" w={700} y={1180} />
      <Callout anchor={church} label="Gereja" dx={-160} dy={-120} at={8.6} out={12.1} />
      <Callout anchor={school} label="Sekolah" dx={-150} dy={-150} at={9.5} out={12.1} />
      <Callout anchor={store} label="Toko" dx={160} dy={-170} at={10.2} out={12.1} />
      <Callout anchor={house} label="Rumah kayu" dx={-160} dy={120} at={11.3} out={12.1} />
      <Photo src="refs/06_Centralia_PA_in_1971.jpg" at={12.2} out={15.2} credit="Foto udara Centralia, 1971 · USGS (domain publik)" caption="Centralia, 1971" y={540} h={460} w={760} x={160} rot={2} />
    </AbsoluteFill>
  );
};

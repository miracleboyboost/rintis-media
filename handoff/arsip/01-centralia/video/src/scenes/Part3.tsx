import React, { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill } from "remotion";
import { Stage } from "../three/Stage";
import { CameraRig } from "../three/Env";
import { Sky } from "../three/Sky";
import { usePreloadTex } from "../three/DamWorld";
import { Particles, Emitter } from "../three/Fx";
import { CHURCH_HILL, Ground, House, KEEP, Trees, groundH, townLayout, useMats, TreeI } from "../three/Town";
import { dirtTex, graffitiTex } from "../three/Tex";
import { Cam, project } from "../three/project";
import { T, grotesk, ip, rand } from "../theme";
import { Card, Fade, Photo, Tag, Year, camMove, camPath, useT } from "./common";
import { TownWorld } from "./World";

const surfaceVents = (n: number, seed: number, size = 6, spread = 220): Emitter[] =>
  Array.from({ length: n }).map((_, i) => ({ p: [-spread + rand(i * 3.3 + seed) * spread * 2, 0.3, -spread + rand(i * 7.7 + seed) * spread * 2] as [number, number, number], r: 1.2, n: 10, size, rise: 2.2, life: 7, seed: seed + i }));

/* ---------- 1983–2002: the town is emptied ---------- */
const D0 = 2.4;
const D1 = 17.0;
const demolishAt = (h: House) => (KEEP.has(h.id) ? 1e9 : D0 + h.order * (D1 - D0));
export const S12Exodus: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const gone = (h: House) => ip(t, [demolishAt(h), demolishAt(h) + 0.6], [0, 1], (k) => k);
  const dust: Emitter[] = useMemo(
    () =>
      townLayout
        .filter((h) => !KEEP.has(h.id) && rand(h.id * 3.9) < 0.22)
        .map((h, i) => ({ p: [h.x, 1, h.z] as [number, number, number], r: 3, n: 8, size: 9, rise: 1.6, life: 3, seed: 300 + i, start: demolishAt(h) })),
    [],
  );
  const cam = camPath(t, [
    { t: 0, c: { pos: [320, 230, 380], look: [0, 0, 10], fov: 44 } },
    { t: 19.1, c: { pos: [400, 260, 230], look: [0, 0, 0], fov: 44 } },
  ]);
  return (
    <AbsoluteFill>
      <Stage>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="overcast" center={[0, 0, 0]} size={480} fogNear={600} fogFar={4200} />
        <TownWorld era="1981" gone={gone} landmarkGone={ip(t, [D0, D1], [0, 1], (k) => k)} />
        <Particles t={t} emitters={dust} color="#b3a796" opacity={0.45} wind={[1, 0, 0.3]} grow={1.2} />
      </Stage>
      <Tag />
      <Card at={1.0} out={9.0} k="KONGRES AS · 1983" v="$42 juta" l="untuk memindahkan warga" w={680} y={1200} />
      <Year at={9.2} out={15.4} text="1992" />
      <Card at={9.6} out={15.4} k="1992" v="Diambil alih" l="seluruh tanah kota → negara bagian" w={760} y={1200} />
      <Year at={15.6} text="2002" />
      <Card at={15.9} k="2002" v="Kode pos dihapus" l="ZIP 17927 tak berlaku lagi" w={720} y={1200} />
    </AbsoluteFill>
  );
};

/* ---------- today: empty streets, smoke from the cracks ---------- */
export const S13Empty: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const cam = camMove(t, 0, 5.1, { pos: [3, 2.2, 190], look: [0, 2.4, 80], fov: 48 }, { pos: [2.5, 2.2, 160], look: [0, 2.2, 50], fov: 48 });
  const vents: Emitter[] = useMemo(
    () => Array.from({ length: 12 }).map((_, i) => ({ p: [(rand(i * 5) < 0.5 ? -1 : 1) * (12 + rand(i) * 30), 0.2, 40 + rand(i * 3) * 120] as [number, number, number], r: 0.8, n: 12, size: 3.5, rise: 1.6, life: 6, seed: 400 + i })),
    [],
  );
  return (
    <AbsoluteFill>
      <Stage>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="overcast" center={[0, 0, 120]} size={120} fogNear={120} fogFar={1300} />
        <TownWorld era="now" wires />
        <Particles t={t} emitters={vents} color="#e8e8e4" opacity={0.38} wind={[0.4, 0, 0.2]} />
      </Stage>
      <Tag />
      <Photo src="refs/10_Fire_under_Centralia_Pennsylvania_in_Dec.jpg" at={2.6} credit="Centralia, Desember 2006 · Scott Drzyzga (CC BY 2.0)" caption="Asap dari dalam tanah" y={340} h={440} w={720} x={180} rot={-2} />
    </AbsoluteFill>
  );
};

/* ---------- the Graffiti Highway (old PA-61), buried in 2020 ---------- */
const RoadWorld: React.FC<{ t: number; bury: number }> = ({ t, bury }) => {
  const mats = useMats(null, "summer", "now");
  const road = useMemo(() => {
    const g = new THREE.PlaneGeometry(10, 600, 1, 1);
    g.rotateX(-Math.PI / 2);
    const uv = g.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * (10 / 24), uv.getY(i) * (600 / 24));
    return g;
  }, []);
  const roadMat = useMemo(() => new THREE.MeshStandardMaterial({ map: graffitiTex(), roughness: 0.85, polygonOffset: true, polygonOffsetFactor: -2 }), []);
  const dirt = useMemo(() => new THREE.MeshStandardMaterial({ map: dirtTex(), roughness: 1 }), []);
  const trees: TreeI[] = useMemo(() => {
    const out: TreeI[] = [];
    for (let i = 0; i < 260; i++) {
      const side = rand(i) < 0.5 ? -1 : 1;
      out.push({ x: side * (10 + rand(i * 3) * 70), z: -300 + rand(i * 5) * 600, s: 0.8 + rand(i * 7) * 0.6, yaw: rand(i * 9) * 6, kind: Math.floor(rand(i * 11) * 4), tone: rand(i * 13) });
    }
    return out;
  }, []);
  const mounds = useMemo(() => Array.from({ length: 9 }).map((_, i) => ({ x: (rand(i) - 0.5) * 5, z: 60 - i * 26 + rand(i + 3) * 6, r: 3.5 + rand(i + 1) * 1.5 })), []);
  return (
    <>
      <Ground mats={mats} season="summer" />
      <mesh geometry={road} material={roadMat} position={[0, 0.04, 0]} receiveShadow />
      <Trees mats={mats} list={trees} season="summer" />
      {mounds.map((m, i) => {
        const k = ip(bury, [i / 12, i / 12 + 0.25], [0, 1]);
        if (k <= 0) return null;
        return (
          <mesh key={i} position={[m.x, -m.r * 0.55 * (1 - k) - 0.3, m.z]} scale={[1.3, 0.55, 1]} material={dirt} castShadow receiveShadow>
            <sphereGeometry args={[m.r, 24, 14, 0, Math.PI * 2, 0, Math.PI / 2]} />
          </mesh>
        );
      })}
    </>
  );
};
export const S14Graffiti: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const bury = ip(t, [3.0, 5.4], [0, 1], (k) => k);
  const cam = camMove(t, 0, 6.1, { pos: [3, 3.2, 140], look: [0, 0.6, 60], fov: 46 }, { pos: [8, 9, 110], look: [0, 0, 30], fov: 46 });
  return (
    <AbsoluteFill>
      <Stage>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="overcast" center={[0, 0, 60]} size={90} fogNear={150} fogFar={1500} />
        <RoadWorld t={t} bury={bury} />
      </Stage>
      <Tag />
      <Photo src="refs/17_Cracked_highway_from_subsurface_coal_fir.jpg" at={0.2} out={2.9} credit="Rute 61 yang retak · James St. John (CC BY 2.0)" caption="Jalan retak akibat api" y={340} h={440} w={720} x={180} rot={2} />
      <Year at={3.1} text="2020" />
      <Card at={3.3} k="APRIL 2020" v="Ditimbun tanah" l="jalan grafiti ditutup" w={640} y={1200} />
    </AbsoluteFill>
  );
};

/* ---------- five residents left ---------- */
export const S15Five: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const cam = camMove(t, 0, 4.9, { pos: [260, 170, 330], look: [0, 0, -40], fov: 44 }, { pos: [230, 150, 300], look: [0, 0, -50], fov: 44 });
  const kept = townLayout.filter((h) => KEEP.has(h.id));
  const vents = useMemo(() => surfaceVents(14, 500, 7), []);
  return (
    <AbsoluteFill>
      <Stage>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="overcast" center={[0, 0, -40]} size={500} fogNear={600} fogFar={4200} />
        <TownWorld era="now" />
        <Particles t={t} emitters={vents} color="#e6e5e0" opacity={0.35} wind={[1, 0, 0.4]} />
      </Stage>
      <Tag />
      {kept.map((h, i) => {
        const p = project([h.x, 9, h.z], cam as Cam);
        const o = ip(t, [0.4 + i * 0.25, 0.8 + i * 0.25], [0, 1]);
        return (
          <svg key={h.id} width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: o }}>
            <circle cx={p.x} cy={p.y} r={22} fill="none" stroke={T.accent} strokeWidth={5} />
            <circle cx={p.x} cy={p.y} r={7} fill={T.accent} />
          </svg>
        );
      })}
      <Card at={1.0} k="SENSUS 2020" v="5 penduduk" l="dari ± 2.700 jiwa" w={600} y={1200} />
    </AbsoluteFill>
  );
};

/* ---------- outro: walking over the smoking ground at dusk ---------- */
const outroHide = (x: number, z: number) => x > -20 && x < 70 && z > -400 && z < -240;
export const S16Outro: React.FC = () => {
  const t = useT();
  usePreloadTex();
  const hill: [number, number, number] = [CHURCH_HILL[0], groundH(CHURCH_HILL[0], CHURCH_HILL[2]) + 8, CHURCH_HILL[2]];
  const cam = camMove(t, 0, 8.5, { pos: [15, 12, -270], look: [hill[0], hill[1] - 3, hill[2]], fov: 40 }, { pos: [25, 12, -305], look: [hill[0], hill[1] - 2, hill[2]], fov: 40 });
  const vents: Emitter[] = useMemo(() => Array.from({ length: 14 }).map((_, i) => ({ p: [10 + rand(i * 3) * 90, groundH(10, -350) + 0.2, -390 + rand(i * 7) * 70] as [number, number, number], r: 1, n: 12, size: 4, rise: 1.5, life: 7, seed: 600 + i })), []);
  const q = ip(t, [3.8, 4.4], [0, 1]);
  return (
    <AbsoluteFill>
      <Stage bloom={0.4} threshold={0.85}>
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <Sky mood="dusk" center={[60, 0, -320]} size={160} fogNear={200} fogFar={1800} sunDir={[-0.6, 0.35, 0.4]} />
        <TownWorld era="now" hideTrees={outroHide} />
        <Particles t={t} emitters={vents} color="#c9c2b8" hot="#ffb27a" heat={0.35} opacity={0.38} wind={[0.5, 0, 0.2]} fogColor="#7d6f68" fogNear={200} fogFar={1800} />
      </Stage>
      <Tag />
      <div style={{ position: "absolute", left: 60, right: 60, top: 760, textAlign: "center", fontFamily: grotesk, fontWeight: 700, fontSize: 76, lineHeight: 1.1, color: "white", opacity: q, textShadow: "0 6px 30px rgba(0,0,0,0.7)" }}>
        Berani berjalan di atas <span style={{ color: T.accent }}>tanah ini?</span>
      </div>
      <Fade t={t} at={0} len={0.3} />
    </AbsoluteFill>
  );
};

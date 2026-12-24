import React from "react";
import { AbsoluteFill } from "remotion";
import { Stage } from "../three/Stage";
import { CameraRig } from "../three/Env";
import { CableNet, Earth, ID_LAND, Landing, R, SpaceEnv, globeCam } from "../three/Globe";
import { Anchor, BurialMound, Cable, CablePulses, MarineSnow, Rays, Rocks, Sand, SeabedEnv, Silt, cableZ, seabedH } from "../three/Seabed";
import { usePreloadTex } from "../three/texload";
import { easeInOut, ip } from "../theme";
import { InfoCard } from "../ui/Template";
import { BigText, Clip, Cross, Flash, SourceTag, Still, useT, win } from "./Media";

type V3 = [number, number, number];
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const lerp3 = (a: V3, b: V3, k: number): V3 => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];

/** smooth path through keyframes of arbitrary numeric tuples */
const path = (t: number, keys: { t: number; v: number[] }[]) => {
  if (t <= keys[0].t) return keys[0].v;
  for (let i = 0; i + 1 < keys.length; i++)
    if (t <= keys[i + 1].t) {
      const k = easeInOut((t - keys[i].t) / (keys[i + 1].t - keys[i].t));
      return keys[i].v.map((a, j) => lerp(a, keys[i + 1].v[j], k));
    }
  return keys[keys.length - 1].v;
};

const Layer: React.FC<{ o: number; children: React.ReactNode }> = ({ o, children }) => (o <= 0 ? null : <AbsoluteFill style={{ opacity: Math.min(1, o) }}>{children}</AbsoluteFill>);

/* ======================= 1. HOOK ======================= */
const Hook: React.FC = () => {
  const t = useT();
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Layer o={win(t, -1, 2.3, 0.12)}>
        <Clip src="media/phone_v.mp4" from={2.0} srcW={1080} srcH={1920} fx={0.42} fy={0.56} zoom={[1.0, 1.18]} dur={2.4} filter="saturate(1.05) contrast(1.05)" />
      </Layer>
      <Layer o={win(t, 2.3, 9, 0.12)}>
        <Clip src="media/bubbles.mp4" from={3.0} srcW={1080} srcH={1920} zoom={[1.12, 1.0]} dur={2.0} t0={2.3} filter="saturate(1.1) brightness(0.92)" />
      </Layer>
      <Flash at={2.3} peak={0.55} />
      <SourceTag kind="VIDEO ASLI" text="" at={0.1} />
    </AbsoluteFill>
  );
};

/* ======================= 2. NOT SATELLITE ======================= */
const Sat: React.FC = () => {
  const t = useT();
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Clip src="media/satnight.mp4" from={2.0} srcW={1280} srcH={720} fx={0.55} zoom={[1.0, 1.08]} dur={1.8} filter="brightness(1.05) saturate(1.1)" />
      <Cross at={0.6} label="SATELIT" top={760} />
      <SourceTag kind="VIDEO ASLI" text="bumi dari orbit" at={0} />
      <Flash at={0} peak={0.35} len={0.15} />
      {t < 0 ? null : null}
    </AbsoluteFill>
  );
};

/* ======================= 3. GLOBE ======================= */
const GlobeView: React.FC<{ t: number; cam: number[]; progress: number; idGlow: number; pulses: number; marks: number }> = ({ t, cam, progress, idGlow, pulses, marks }) => {
  const c = globeCam(cam[0], cam[1], cam[2], 34);
  const sun = globeCam(cam[0] + 8, cam[1] - 30, 1000);
  return (
    <Stage bloom={0.55} threshold={0.72}>
      <SpaceEnv exposure={1.0} />
      <CameraRig position={c.pos} lookAt={[0, 0, 0]} fov={c.fov} />
      <ambientLight intensity={0.12} />
      <directionalLight position={sun.pos} intensity={2.2} />
      <Earth dim={0.78}>
        <CableNet t={t} progress={progress} idGlow={idGlow} pulses={pulses} />
        {ID_LAND.map((ll, i) => (
          <Landing key={i} ll={ll} t={t + i * 0.3} k={marks} />
        ))}
      </Earth>
    </Stage>
  );
};

const Globe: React.FC = () => {
  usePreloadTex();
  const t = useT();
  const cam = path(t, [
    { t: 0, v: [28, -32, 360] },
    { t: 5.5, v: [18, 52, 350] },
    { t: 10.6, v: [6, 100, 330] },
    { t: 13.3, v: [-1, 114, 215] },
  ]);
  const progress = ip(t, [0.2, 6.5], [0, 1], (x) => x);
  const idGlow = ip(t, [11.2, 11.9], [0, 1]);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <GlobeView t={t} cam={cam} progress={progress} idGlow={idGlow} pulses={ip(t, [5, 6.5], [0, 1])} marks={ip(t, [11.3, 11.8], [0, 1])} />
      <BigText at={0.6} out={4.4} top={430} small="DATA ANTARBENUA" big="± 99%" sub="lewat kabel bawah laut" />
      <BigText at={5.9} out={10.9} top={430} small="LEBIH DARI" big="500" sub="kabel di dasar samudra" />
      <BigText at={11.4} top={430} small="SEBAGIAN MENDARAT DI" big="Indonesia" size={130} />
      <SourceTag kind="ILUSTRASI 3D" text="jalur kabel disederhanakan" at={0} />
    </AbsoluteFill>
  );
};

/* ======================= 4. SIZE (real cable photo) ======================= */
const Size: React.FC = () => {
  const t = useT();
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Still src="refs/c01_optical_cables_4k.jpg" srcW={3840} srcH={2570} t0={0.2} dur={3.2} fx={[0.28, 0.875]} fy={[0.5, 0.42]} zoom={[1.0, 1.32]} filter="contrast(1.04) saturate(1.05)" />
      <BigText at={1.6} out={4.3} top={430} small="KABEL LAUT DALAM" big="± 2 cm" size={140} boxed />
      <BigText at={4.4} top={430} small="KURANG LEBIH SETEBAL" big="selang air" size={118} boxed />
      <SourceTag kind="FOTO ASLI" text="Lonnie Hagadorn · CC BY-SA 4.0" at={0} />
      {t < 0 ? null : null}
    </AbsoluteFill>
  );
};

/* ======================= 5. FIBER ======================= */
const Fiber: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    <Clip src="media/fiber.mp4" from={1.5} srcW={1280} srcH={720} fx={0.42} fx1={0.58} zoom={[1.05, 1.2]} dur={6} filter="saturate(1.15) contrast(1.06)" />
    <BigText at={1.3} out={3.6} top={470} small="SERAT KACA" big="± 0,1 mm" sub="setipis rambut" size={140} />
    <BigText at={3.8} top={470} small="DATA BERJALAN SEBAGAI" big="cahaya" size={150} />
    <SourceTag kind="VIDEO ASLI" text="serat optik" at={0} />
  </AbsoluteFill>
);

/* ======================= 6. SHIPS (real photos) ======================= */
const Ship: React.FC = () => {
  const t = useT();
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Layer o={win(t, -1, 3.6, 0.3)}>
        <Still src="refs/c03_cable_innovator_4k.jpg" srcW={3840} srcH={2555} t0={0} dur={3.9} fx={[0.47, 0.53]} fy={[0.5, 0.52]} zoom={[1.0, 1.12]} />
      </Layer>
      <Layer o={win(t, 3.6, 99, 0.3)}>
        <Still src="refs/c04_brehat_4k.jpg" srcW={3840} srcH={2555} t0={3.3} dur={3.9} fx={[0.62, 0.5]} fy={[0.5, 0.5]} zoom={[1.12, 1.0]} />
      </Layer>
      <InfoCard y={1120} sub="KAPAL PEMASANG KABEL" value="Cable Innovator" label="" at={0.4} out={3.6} width={760} />
      <InfoCard y={1120} sub="KAPAL PEMASANG KABEL" value="Île de Bréhat" label="" at={3.9} out={5.0} width={760} />
      <InfoCard y={1120} sub="SATU PROYEK" value="berminggu-minggu" label="di tengah laut" at={5.1} width={760} />
      <SourceTag kind="FOTO ASLI" text="Gordon Leggett · CC BY 4.0" at={0} />
    </AbsoluteFill>
  );
};

/* ======================= seabed shared shot ======================= */
const SeabedShot: React.FC<{
  t: number;
  cam: { pos: V3; look: V3; fov: number };
  fog?: number;
  exposure?: number;
  mound?: { xa: number; xb: number; k: number };
  lift?: { fn: (x: number) => [number, number]; key: string };
  anchor?: { p: V3; tilt: number };
  silt?: { at: V3; k: number }[];
  pulses?: number;
  caus?: number;
  rays?: number;
}> = ({ t, cam, fog = 0.075, exposure = 1.05, mound, lift, anchor, silt = [], pulses = 0, caus = 1, rays = 0.22 }) => (
  <Stage bloom={pulses > 0 ? 0.7 : 0.25} threshold={0.8}>
    <SeabedEnv fog={fog} exposure={exposure} />
    <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
    <Sand t={t} cx={Math.round(cam.pos[0] / 10) * 10} cz={Math.round(cam.pos[2] / 10) * 10} caus={caus} />
    <Rocks t={t} seed={3} n={70} area={[cam.pos[0] - 25, cam.pos[0] + 30, cam.pos[2] - 30, cam.pos[2] + 6]} avoidZ={[0, 0.7]} />
    <Cable t={t} lift={lift?.fn} liftKey={lift?.key} />
    {mound && <BurialMound t={t} xa={mound.xa} xb={mound.xb} k={mound.k} />}
    {anchor && <Anchor position={anchor.p} yaw={0} tilt={anchor.tilt} scale={0.55} chainDir={[0, 0.75, 1]} />}
    {silt.map((s, i) => (
      <Silt key={i} t={t} at={s.at} k={s.k} seed={i * 17 + 1} />
    ))}
    <CablePulses t={t} x0={-45} x1={45} k={pulses} count={34} speed={6} />
    <MarineSnow t={t} center={cam.pos} />
    {rays > 0 && <Rays t={t} center={[cam.pos[0], 0, cam.pos[2] - 6]} opacity={rays} />}
  </Stage>
);

/* ======================= 7. BURY ======================= */
const Bury: React.FC = () => {
  const t = useT();
  const k = ip(t, [1.0, 4.4], [0, 1], (x) => x);
  const front = lerp(11, 0.6, k);
  const cam = {
    pos: lerp3([-3.4, 1.35, cableZ(-3.4) + 1.55], [-2.9, 1.2, cableZ(-2.9) + 1.35], easeInOut(t / 4.6)),
    look: [2.6, 0.0, cableZ(2.6) - 0.2] as V3,
    fov: 44,
  };
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <SeabedShot t={t + 40} cam={cam} mound={{ xa: 11, xb: 0.6, k }} silt={k > 0 && k < 1 ? [{ at: [front, seabedH(front, cableZ(front)), cableZ(front)], k: 0.55 }] : []} />
      <SourceTag kind="ILUSTRASI 3D" text="kabel dikubur dekat pantai" at={0} />
    </AbsoluteFill>
  );
};

/* ======================= 8. DAMAGE ======================= */
const Damage: React.FC = () => {
  const t = useT();
  const x = lerp(-14, -9, t / 6.2);
  const cam = { pos: [x, 1.7, cableZ(x) + 2.6] as V3, look: [x + 9, 0.0, cableZ(x + 9) - 0.4] as V3, fov: 44 };
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <SeabedShot t={t + 60} cam={cam} fog={0.085} exposure={0.95} />
      <BigText at={2.9} top={470} small="KERUSAKAN KABEL SETIAP TAHUN" big="150–200" sub="di seluruh dunia" size={150} />
      <SourceTag kind="ILUSTRASI 3D" text="" at={0} />
    </AbsoluteFill>
  );
};

/* ======================= 9. SHARK? ======================= */
const Shark: React.FC = () => {
  const t = useT();
  const grey = ip(t, [1.3, 1.6], [0, 1]);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Clip src="media/shark.mp4" from={2.2} srcW={1920} srcH={1080} fx={0.36} fx1={0.56} zoom={[1.0, 1.06]} dur={2.6} filter={`saturate(${1.1 - grey * 0.8}) brightness(${1 - grey * 0.25})`} />
      <BigText at={0.45} out={1.35} top={520} big="Hiu?" size={190} />
      <Cross at={1.3} label="BUKAN" top={600} />
      <SourceTag kind="VIDEO ASLI" text="" at={0} />
    </AbsoluteFill>
  );
};

/* ======================= 10. ANCHOR + NET ======================= */
const AnchorScene: React.FC = () => {
  const t = useT();
  // side view along the cable; anchor is dragged left -> right (+z) across it and snags it
  const zA = lerp(-1.5, 0.95, ip(t, [0, 2.3], [0, 1], (x) => x));
  const z0 = cableZ(0);
  const hook = ip(zA, [z0 - 0.35, z0 + 0.05], [0, 1], (x) => x);
  const drag = Math.max(0, zA - (z0 - 0.1)) * 0.85;
  const lift = (x: number): [number, number] => [0.12 * hook * Math.exp(-Math.pow(x / 1.6, 2)), drag * Math.exp(-Math.pow(x / 2.4, 2))];
  const cam = { pos: lerp3([-7.6, 1.55, 0.15], [-7.0, 1.4, 0.2], easeInOut(t / 2.3)), look: [0, 0.38, 0.05] as V3, fov: 44 };
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Layer o={win(t, -1, 2.3, 0.15)}>
        <SeabedShot
          t={t + 80}
          cam={cam}
          fog={0.07}
          lift={{ fn: lift, key: zA.toFixed(3) }}
          anchor={{ p: [0, seabedH(0, zA) - 0.06, zA], tilt: 1.12 }}
          silt={[
            { at: [0, seabedH(0, zA - 0.35), zA - 0.35], k: 0.55 },
            { at: [0.15, seabedH(0.15, zA - 1.1), zA - 1.1], k: 0.85 },
          ]}
          rays={0.18}
        />
        <InfoCard y={1120} sub="PENYEBAB #1" value="Jangkar kapal" label="terseret di dasar laut" at={1.0} width={760} />
        <SourceTag kind="ILUSTRASI 3D" text="" at={0} />
      </Layer>
      <Layer o={win(t, 2.3, 99, 0.15)}>
        <Clip src="media/net.mp4" from={3.0} srcW={1280} srcH={720} fx={0.4} zoom={[1.05, 1.15]} dur={1.8} t0={2.3} filter="saturate(1.05)" />
        <InfoCard y={1120} sub="PENYEBAB #2" value="Jaring nelayan" label="" at={2.45} width={760} />
        <SourceTag kind="VIDEO ASLI" text="" at={2.3} />
      </Layer>
    </AbsoluteFill>
  );
};

/* ======================= 11. OUTRO ======================= */
const Outro: React.FC = () => {
  usePreloadTex();
  const t = useT();
  const sx = lerp(-12, -4, ip(t, [2.6, 6.8], [0, 1], (x) => x));
  const seaCam = { pos: [sx, 0.62, cableZ(sx) + 0.32] as V3, look: [sx + 5.5, 0.0, cableZ(sx + 5.5)] as V3, fov: 48 };
  const g = path(t, [
    { t: 6.6, v: [-1, 114, 190] },
    { t: 10.6, v: [8, 100, 430] },
  ]);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Layer o={win(t, -1, 2.6, 0.15)}>
        <Clip src="media/phone_v.mp4" from={6.0} srcW={1080} srcH={1920} fx={0.4} fy={0.55} zoom={[1.05, 1.2]} dur={2.6} filter="saturate(1.05)" />
        <SourceTag kind="VIDEO ASLI" text="" at={0} />
      </Layer>
      <Layer o={win(t, 2.6, 6.6, 0.2)}>
        <SeabedShot t={t + 120} cam={seaCam} fog={0.13} exposure={0.5} pulses={ip(t, [2.7, 3.2], [0, 1])} caus={0.3} rays={0.08} />
        <SourceTag kind="ILUSTRASI 3D" text="data = cahaya" at={2.6} />
      </Layer>
      <Layer o={win(t, 6.6, 99, 0.3)}>
        <GlobeView t={t} cam={g} progress={1} idGlow={0.4} pulses={1} marks={1} />
        <BigText at={8.6} top={470} small="INTERNET DUNIA" big="ada di dasar laut" size={96} />
      </Layer>
      <Flash at={2.6} peak={0.5} />
    </AbsoluteFill>
  );
};

export const SCENE_COMPONENTS: Record<string, React.FC> = {
  Hook,
  Sat,
  Globe,
  Size,
  Fiber,
  Ship,
  Bury,
  Damage,
  Shark,
  Anchor: AnchorScene,
  Outro,
};

export { R };

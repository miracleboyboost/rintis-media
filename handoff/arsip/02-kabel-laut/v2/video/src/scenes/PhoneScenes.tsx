import React from "react";
import { AbsoluteFill } from "remotion";
import { Stage } from "../three/Stage";
import { CameraRig } from "../three/Env";
import { Desk, Mug, Notebook, Phone, RoomEnv } from "../three/Studio";
import { ip } from "../theme";
import { CommentBox, Label } from "../ui/Kit";
import { CamT, camPath, proj, useT } from "./common";

/* shared shot of the phone lying on a desk (units: cm) */
const P0: CamT = { pos: [4.5, 30, 17], look: [0.2, 0, -0.6], fov: 34 };

const PhoneSet: React.FC<{ t: number; cam: CamT; scroll: number; progress: number }> = ({ t, cam, scroll, progress }) => (
  <Stage bloom={0.15} threshold={0.95}>
    <RoomEnv bg="#d9d2c4" exposure={1.05} env={0.75} />
    <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
    <hemisphereLight args={["#fff6e8", "#6b5040", 0.55]} />
    <directionalLight
      position={[-40, 60, 20]}
      intensity={2.4}
      color="#fff1dc"
      castShadow
      shadow-mapSize-width={2048}
      shadow-mapSize-height={2048}
      shadow-camera-left={-40}
      shadow-camera-right={40}
      shadow-camera-top={40}
      shadow-camera-bottom={-40}
      shadow-bias={-0.0004}
      shadow-radius={6}
    />
    <Desk />
    <Phone t={t} scroll={scroll} progress={progress} yaw={-0.08} />
    <Mug position={[-15, 0, -9]} />
    <Notebook position={[17, 0, -6]} rot={0.35} />
  </Stage>
);

export const PhoneShot: React.FC = () => {
  const t = useT();
  const cam = camPath(t, [
    { t: 0, pos: P0.pos, look: P0.look, fov: P0.fov },
    { t: 2.55, pos: [0.6, 15.5, 4.2], look: [0.05, 0, -0.9], fov: 34 },
  ]);
  const s = proj([0.9, 0.8, 1.2], cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <PhoneSet t={t} cam={cam} scroll={0} progress={0.25 + t * 0.12} />
      <Label text="VIDEO YANG KAMU TONTON" at={0.35} out={2.2} x={560} y={560} to={s} tone="dark" />
    </AbsoluteFill>
  );
};

/** outro: back on the desk, the feed scrolls; ends exactly on the opening frame (loop) */
export const OutroShot: React.FC = () => {
  const t = useT(); // 0 .. ~5.35
  const end = 5.35;
  const cam = camPath(t, [
    { t: 0, pos: [-6, 22, 12], look: [0.4, 0, -0.4], fov: 34 },
    { t: end, pos: P0.pos, look: P0.look, fov: P0.fov },
  ]);
  const scroll = ip(t, [1.75, 2.35], [0, 1]);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <PhoneSet t={t + 70} cam={cam} scroll={scroll} progress={0.05 + Math.max(0, t - 2.35) * 0.1} />
      <CommentBox at={1.2} text="Baru tahu internet lewat laut? Tulis di komentar" top={1290} />
    </AbsoluteFill>
  );
};

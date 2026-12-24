import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { OVERLAYS, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX, same library as #07) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.12, 6.0], // open air over the bay
  ["sfx/s1486.mp3", 9.9, 0.12, 2.6], // whoosh to 1996
  ["sfx/s1061.mp3", 10.9, 0.24, 0.9], // 1996
  ["sfx/s1486.mp3", 21.5, 0.12, 2.6], // to the staffs
  ["sfx/s1061.mp3", 31.85, 0.24, 0.9], // 20 cm
  ["sfx/s1486.mp3", 34.7, 0.12, 2.6], // under the ground
  ["sfx/s1486.mp3", 46.5, 0.12, 2.6], // aerial
  ["sfx/s1061.mp3", 58.87, 0.24, 0.9], // 82%
  ["sfx/s1061.mp3", 64.79, 0.24, 0.9], // 3.9 cm
  ["sfx/m2658.mp3", 70.0, 0.11, 9.0], // evening air, closing beat
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts a little after the last line, then fades out */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 74.6, 75.4, LAST - 2.8, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

export const MainVideo: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    {SCENES.map((s) => {
      const O = OVERLAYS[s.id];
      return (
        <Sequence key={s.id} name={s.id} from={s.f0} durationInFrames={s.n} premountFor={24}>
          <View id={s.id} whip={s.f0 > 0} />
          <Grade />
          {O ? <O t0={s.from} /> : null}
        </Sequence>
      );
    })}
    <Watermark />
    <Captions />
    <Audio src={staticFile("voice.mp3")} />
    <Audio src={staticFile("sfx/music.mp3")} volume={music} />
    {SFX.map(([f, at, v, len], i) => (
      <Sequence key={i} from={Math.round(at * FPS)} durationInFrames={Math.round(len * FPS)} name={`sfx-${i}`}>
        <Audio src={staticFile(f)} volume={(fr) => v * interpolate(fr, [0, 2, (len - 0.6) * FPS, len * FPS], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      </Sequence>
    ))}
  </AbsoluteFill>
);

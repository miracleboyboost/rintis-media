import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { OVERLAYS, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX, same library as #07) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.10, 6.0], // open air at the apron
  ["sfx/s1061.mp3", 12.9, 0.22, 0.9], // 1995
  ["sfx/s1486.mp3", 13.6, 0.10, 2.6], // camera swings to the runway
  ["sfx/s1486.mp3", 37.9, 0.13, 2.6], // whip to Jakarta
  ["sfx/s1061.mp3", 39.33, 0.22, 0.9], // 15 Jan 1998
  ["sfx/s1061.mp3", 46.45, 0.20, 0.9], // clause lights up
  ["sfx/s1486.mp3", 50.0, 0.13, 2.6], // whip to the hangar
  ["sfx/s1061.mp3", 58.95, 0.20, 0.9], // ribuan
  ["sfx/s1061.mp3", 68.55, 0.22, 0.9], // 2017
  ["sfx/s1486.mp3", 77.7, 0.10, 2.6], // up into the sky
  ["sfx/s1061.mp3", 78.8, 0.20, 0.9], // 2020
  ["sfx/s1486.mp3", 84.5, 0.10, 2.6], // sky to the museum
  ["sfx/m2658.mp3", 86.0, 0.10, 9.5], // open air, closing beat
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts a little after the last line, then fades out */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 90.7, 91.4, LAST - 2.8, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

export const MainVideo: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    {SCENES.map((s) => {
      const O = OVERLAYS[s.id];
      return (
        <Sequence key={s.id} name={s.id} from={s.f0} durationInFrames={s.n} premountFor={24}>
          <View id={s.id} whip={false} />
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

import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.09, 33.0], // open air over the mud field
  ["sfx/s1061.mp3", 10.95, 0.16, 0.9], // 29 Mei 2006
  ["sfx/s1061.mp3", 19.35, 0.16, 0.9], // 180.000
  ["sfx/s1061.mp3", 29.55, 0.16, 0.9], // 40.000+
  ["sfx/s1061.mp3", 35.05, 0.16, 0.9], // 13
  ["sfx/s1061.mp3", 48.55, 0.18, 0.9], // ±3 km
  ["sfx/s1061.mp3", 84.15, 0.16, 0.9], // 11 km
  ["sfx/s1061.mp3", 88.75, 0.16, 0.9], // 500+
  ["sfx/m2658.mp3", 81.0, 0.09, 26.0], // open air again, closing pull-back
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 102.4, 103.0, LAST - 3.0, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

export const MainVideo: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    {SCENES.map((s) => (
      <Sequence key={s.id} name={s.id} from={s.f0} durationInFrames={s.n} premountFor={24}>
        <View id={s.id} />
      </Sequence>
    ))}
    <Grade />
    <Overlays />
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

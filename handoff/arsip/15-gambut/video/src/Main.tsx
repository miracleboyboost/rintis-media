import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.07, 44.0], // open air over the peatland
  ["sfx/f1736.mp3", 0.0, 0.13, 11.5], // the fire front (hook)
  ["sfx/s1061.mp3", 12.05, 0.16, 0.9], // 2026
  ["sfx/s1061.mp3", 17.3, 0.16, 0.9], // puluhan ribu ha
  ["sfx/s1061.mp3", 29.5, 0.16, 0.9], // 10 m
  ["sfx/f1736.mp3", 44.2, 0.14, 15.8], // fire on the trench edge
  ["sfx/f2715.mp3", 55.0, 0.12, 8.2], // helicopter
  ["sfx/f1198.mp3", 57.4, 0.22, 1.7], // water release
  ["sfx/f3179.mp3", 58.2, 0.30, 2.0], // water hits the fire
  ["sfx/m2658.mp3", 60.0, 0.07, 54.0], // open air again
  ["sfx/s1061.mp3", 68.3, 0.16, 0.9], // 200 ribu ha
  ["sfx/s1061.mp3", 74.6, 0.16, 0.9], // 3 juta
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 109.4, 110.0, LAST - 3.0, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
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

import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/s1061.mp3", 2.4, 0.16, 0.9], // 13,5 miliar
  ["sfx/s1486.mp3", 16.0, 0.10, 2.6], // the light sets off
  ["sfx/s1061.mp3", 37.4, 0.16, 0.9], // 6,5 m
  ["sfx/s1061.mp3", 47.6, 0.16, 0.9], // 18 keping
  ["sfx/s1486.mp3", 53.2, 0.10, 2.6], // the fold
  ["sfx/s1061.mp3", 66.2, 0.16, 0.9], // 5 lapis
  ["sfx/s1061.mp3", 69.3, 0.14, 0.9], // 85
  ["sfx/s1061.mp3", 72.8, 0.14, 0.9], // -233
  ["sfx/s1486.mp3", 76.4, 0.12, 2.8], // rewind to Dec 2021
  ["sfx/s1296.mp3", 79.0, 0.22, 4.6], // fairing jettison, stage separation
  ["sfx/s1061.mp3", 83.2, 0.16, 0.9], // 1,5 juta km
  ["sfx/s1061.mp3", 87.0, 0.16, 0.9], // 300
  ["sfx/s1061.mp3", 96.5, 0.18, 0.9], // latched
  ["sfx/s1486.mp3", 101.0, 0.10, 2.6], // zoom into the deep field
  ["sfx/s1061.mp3", 102.5, 0.16, 0.9], // 280 juta
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 117.0, 117.6, LAST - 2.5, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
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

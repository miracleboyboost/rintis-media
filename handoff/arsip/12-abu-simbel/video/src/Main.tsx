import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.10, 24.6], // open air by the river
  ["sfx/s1061.mp3", 1.6, 0.18, 0.9], // 3.200+ tahun
  ["sfx/s1061.mp3", 13.7, 0.18, 0.9], // ±20 m
  ["sfx/m1177.mp3", 24.6, 0.16, 6.0], // the water rises (illustration)
  ["sfx/s1061.mp3", 35.8, 0.20, 0.9], // 1964
  ["sfx/s1061.mp3", 40.2, 0.16, 0.9], // LANGKAH 1
  ["sfx/s1061.mp3", 45.9, 0.16, 0.9], // LANGKAH 2
  ["sfx/s1061.mp3", 52.0, 0.16, 0.9], // LANGKAH 3
  ["sfx/s1061.mp3", 65.4, 0.20, 0.9], // 1.000+ blok
  ["sfx/s1486.mp3", 75.5, 0.12, 2.6], // up to the new site
  ["sfx/s1061.mp3", 91.7, 0.20, 0.9], // 22 Sep 1968
  ["sfx/m1177.mp3", 100.3, 0.14, 12.5], // inside the temple
  ["sfx/m2658.mp3", 117.6, 0.10, 12.6], // open air, closing pull-back
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 125.7, 126.3, LAST - 3.0, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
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

import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.07, 24.4], // open air over the locks
  ["sfx/s1061.mp3", 4.3, 0.16, 0.9], // 26 m
  ["sfx/s1061.mp3", 15.4, 0.16, 0.9], // 20.000 km
  ["sfx/s1486.mp3", 23.0, 0.10, 2.6], // back to the past
  ["sfx/s1061.mp3", 24.5, 0.14, 0.9], // 80 km
  ["sfx/m2658.mp3", 25.0, 0.08, 44.0], // jungle air
  ["sfx/s1061.mp3", 31.7, 0.16, 0.9], // 1881
  ["sfx/s1061.mp3", 47.7, 0.16, 0.9], // 20.000 pekerja
  ["sfx/s1061.mp3", 51.0, 0.14, 0.9], // 1889
  ["sfx/s1061.mp3", 55.5, 0.16, 0.9], // 1904
  ["sfx/s1486.mp3", 68.9, 0.10, 2.6], // ganti akal
  ["sfx/m1177.mp3", 74.4, 0.14, 5.4], // the lake fills
  ["sfx/s1061.mp3", 76.7, 0.14, 0.9], // 26 m
  ["sfx/s1061.mp3", 85.3, 0.14, 0.9], // 320 m
  ["sfx/m1177.mp3", 93.6, 0.16, 12.6], // water through the culvert, the ship rises
  ["sfx/s1061.mp3", 102.2, 0.14, 0.9], // 8 m
  ["sfx/s1061.mp3", 119.9, 0.16, 0.9], // 1914
  ["sfx/s1061.mp3", 130.0, 0.14, 0.9], // 1999
  ["sfx/s1061.mp3", 135.0, 0.14, 0.9], // 2016
  ["sfx/m1177.mp3", 143.6, 0.14, 6.0], // water dumped to the sea
  ["sfx/s1061.mp3", 144.4, 0.16, 0.9], // 200 juta
  ["sfx/s1061.mp3", 149.9, 0.14, 0.9], // 2023
  ["sfx/s1061.mp3", 155.8, 0.14, 0.9], // 36 -> 24
  ["sfx/m1177.mp3", 163.0, 0.12, 9.0], // rain refills the lake
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 169.9, 170.5, LAST - 2.5, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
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
    <Audio src={staticFile("sfx/music_long.mp3")} volume={music} />
    {SFX.map(([f, at, v, len], i) => (
      <Sequence key={i} from={Math.round(at * FPS)} durationInFrames={Math.round(len * FPS)} name={`sfx-${i}`}>
        <Audio src={staticFile(f)} volume={(fr) => v * interpolate(fr, [0, 2, (len - 0.6) * FPS, len * FPS], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      </Sequence>
    ))}
  </AbsoluteFill>
);

import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.07, 17.0], // city air
  ["sfx/s1061.mp3", 2.2, 0.14, 0.9], // 383 m
  ["sfx/s1061.mp3", 13.0, 0.14, 0.9], // 75 lantai
  ["sfx/s1486.mp3", 17.4, 0.20, 3.4], // ground cut opens (whoosh)
  ["sfx/s1486.mp3", 25.6, 0.14, 3.0], // sinking
  ["sfx/m2658.mp3", 28.5, 0.05, 30.0], // site air
  ["sfx/s1061.mp3", 44.2, 0.16, 0.9], // 85 m
  ["sfx/s1061.mp3", 60.5, 0.14, 0.9], // 6 basement
  ["sfx/m2658.mp3", 60.0, 0.05, 36.0], // site air
  ["sfx/s1061.mp3", 92.8, 0.16, 0.9], // 383 m
  ["sfx/m2658.mp3", 96.0, 0.10, 8.0], // wind
  ["sfx/m2658.mp3", 117.2, 0.10, 8.0], // wind
  ["sfx/s1061.mp3", 127.3, 0.16, 0.9], // 2023
  ["sfx/s1486.mp3", 136.8, 0.16, 3.4], // ground cut opens again
  ["sfx/m2658.mp3", 137.0, 0.07, 13.0], // closing air
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 145.2, 145.8, LAST - 2.5, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

export const MainVideo: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    {SCENES.map((s) => (
      <Sequence key={s.id} name={s.id} from={s.f0} durationInFrames={s.n} premountFor={24}>
        <View id={s.id} />
      </Sequence>
    ))}
    {/* no vignette: keeps the interior bright (rule 49) */}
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

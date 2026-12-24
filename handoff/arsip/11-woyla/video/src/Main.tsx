import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.10, 9.0], // open air around the aircraft
  ["sfx/s1061.mp3", 1.4, 0.18, 0.9], // 28 Maret 1981
  ["sfx/s1061.mp3", 14.3, 0.22, 0.9], // 48 + 5
  ["sfx/s1486.mp3", 18.6, 0.12, 2.6], // up to the map
  ["sfx/s1061.mp3", 24.8, 0.22, 0.9], // 80
  ["sfx/s1061.mp3", 27.7, 0.18, 0.9], // US$1,5 juta
  ["sfx/s1486.mp3", 38.6, 0.12, 2.6], // up and south to Jakarta
  ["sfx/s1061.mp3", 50.8, 0.18, 0.9], // LANGKAH 1
  ["sfx/s1061.mp3", 64.6, 0.18, 0.9], // LANGKAH 2
  ["sfx/s1061.mp3", 77.6, 0.14, 0.9], // macet
  ["sfx/s1061.mp3", 85.1, 0.18, 0.9], // LANGKAH 3
  ["sfx/s1486.mp3", 85.6, 0.12, 2.6], // up and north to Bangkok
  ["sfx/s1061.mp3", 96.6, 0.20, 0.9], // 30 Maret
  ["sfx/s1061.mp3", 107.9, 0.24, 0.9], // 02.40
  ["sfx/s1061.mp3", 120.5, 0.26, 0.9], // 2:49
  ["sfx/s1061.mp3", 138.2, 0.20, 0.9], // 3 menit
  ["sfx/m2658.mp3", 139.0, 0.10, 9.7], // open air, closing pull-back
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 143.95, 144.6, LAST - 3.0, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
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

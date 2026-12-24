import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.08, 45.0], // open air over the landfill
  ["sfx/s1061.mp3", 1.1, 0.16, 0.9], // 16 lantai
  ["sfx/s1061.mp3", 28.6, 0.16, 0.9], // 7.000 ton
  ["sfx/s1061.mp3", 44.9, 0.16, 0.9], // 1989
  ["sfx/s1486.mp3", 45.0, 0.12, 2.6], // rewind into the time-lapse
  ["sfx/m1177.mp3", 47.4, 0.10, 10.0], // the mound grows (illustration)
  ["sfx/s1061.mp3", 49.4, 0.16, 0.9], // 110 ha
  ["sfx/m2658.mp3", 57.0, 0.08, 60.0], // open air again
  ["sfx/s1061.mp3", 72.5, 0.16, 0.9], // Maret 2026
  ["sfx/s1296.mp3", 73.0, 0.34, 5.0], // the slope gives way
  ["sfx/s1061.mp3", 79.4, 0.16, 0.9], // puluhan juta ton
  ["sfx/s1061.mp3", 84.8, 0.16, 0.9], // Agustus 2026
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 112.4, 113.0, LAST - 2.5, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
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

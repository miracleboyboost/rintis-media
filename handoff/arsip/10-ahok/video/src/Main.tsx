import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.10, 6.5], // open air over the city
  ["sfx/s1061.mp3", 2.8, 0.22, 0.9], // 2.200
  ["sfx/s1486.mp3", 7.2, 0.12, 2.6], // dive to Kampung Pulo
  ["sfx/s1061.mp3", 8.3, 0.20, 0.9], // 80
  ["sfx/s1486.mp3", 39.9, 0.12, 2.6], // rise to Waduk Pluit
  ["sfx/s1486.mp3", 45.4, 0.10, 2.6], // down to the pump house
  ["sfx/s1061.mp3", 47.5, 0.22, 0.9], // Feb 2015
  ["sfx/s1061.mp3", 50.85, 0.16, 0.9], // lights out
  ["sfx/s1486.mp3", 59.3, 0.12, 2.6], // out to Balai Kota
  ["sfx/s1486.mp3", 69.0, 0.12, 2.6], // up to Monas
  ["sfx/s1061.mp3", 73.75, 0.22, 0.9], // 480
  ["sfx/s1061.mp3", 77.6, 0.22, 0.9], // 80
  ["sfx/s1486.mp3", 77.8, 0.10, 2.6], // to Cipinang Melayu
  ["sfx/s1061.mp3", 89.85, 0.22, 0.9], // 80
  ["sfx/m2658.mp3", 86.0, 0.10, 9.0], // open air, closing beat
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 90.9, 91.6, LAST - 2.8, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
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

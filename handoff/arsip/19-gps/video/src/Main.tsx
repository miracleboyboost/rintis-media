import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.07, 10.6], // open air on Jl. Thamrin
  ["sfx/s2951.mp3", 1.6, 0.30, 1.0], // the up-arrow is crossed out
  ["sfx/s1486.mp3", 10.4, 0.30, 2.6], // map zoom out to the globe (whoosh)
  ["sfx/s1061.mp3", 10.3, 0.16, 0.9], // 1983
  ["sfx/s1061.mp3", 20.0, 0.14, 0.9], // 269
  ["sfx/s1061.mp3", 24.7, 0.14, 0.9], // GPS untuk sipil
  ["sfx/s1061.mp3", 32.6, 0.16, 0.9], // 31 satelit
  ["sfx/s1061.mp3", 35.1, 0.14, 0.9], // 20.200 km
  ["sfx/s2589.mp3", 40.4, 0.22, 6.4], // pings from the antenna
  ["sfx/s2589.mp3", 44.6, 0.26, 7.4], // the wave travels to Jakarta
  ["sfx/s1061.mp3", 53.4, 0.14, 0.9], // jarak
  ["sfx/s1061.mp3", 57.4, 0.12, 0.9], // circle 1
  ["sfx/s1061.mp3", 63.5, 0.12, 0.9], // circle 2
  ["sfx/s1061.mp3", 69.5, 0.12, 0.9], // circle 3
  ["sfx/s1061.mp3", 75.5, 0.12, 0.9], // circle 4
  ["sfx/s1061.mp3", 81.2, 0.18, 0.9], // kamu
  ["sfx/s1061.mp3", 86.7, 0.14, 0.9], // sepersejuta
  ["sfx/s1061.mp3", 89.0, 0.14, 0.9], // 300 m
  ["sfx/s1061.mp3", 103.9, 0.14, 0.9], // +38
  ["sfx/s1061.mp3", 121.2, 0.16, 0.9], // 5 m
  ["sfx/s1486.mp3", 122.9, 0.26, 2.6], // globe back into the map
  ["sfx/m2658.mp3", 126.8, 0.07, 17.2], // open air again, closing pull-back
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 139.9, 140.5, LAST - 2.5, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

export const MainVideo: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    {SCENES.map((s) => (
      <Sequence key={s.id} name={s.id} from={s.f0} durationInFrames={s.n} premountFor={24}>
        <View id={s.id} />
      </Sequence>
    ))}
    {/* no vignette on #19: the navy space background must stay >= 70 mean (rule 49) */}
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

import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.08, 17.0], // desert air
  ["sfx/s1061.mp3", 2.4, 0.14, 0.9], // 146 m
  ["sfx/s1061.mp3", 4.4, 0.14, 0.9], // 4.500
  ["sfx/s1486.mp3", 16.9, 0.24, 3.4], // the pyramid un-builds (whoosh)
  ["sfx/m2658.mp3", 19.0, 0.06, 30.0], // desert air
  ["sfx/s1061.mp3", 27.0, 0.14, 0.9], // 2 cm
  ["sfx/m1177.mp3", 47.6, 0.10, 9.0], // boats on the water
  ["sfx/s1061.mp3", 57.7, 0.14, 0.9], // 2,5 t
  ["sfx/s1061.mp3", 61.2, 0.14, 0.9], // 2,3 juta
  ["sfx/s1061.mp3", 69.2, 0.14, 0.9], // 20 tahun
  ["sfx/s1061.mp3", 81.8, 0.16, 0.9], // half
  ["sfx/m2658.mp3", 85.0, 0.06, 40.0], // desert air
  ["sfx/s1061.mp3", 129.9, 0.16, 0.9], // 146 m
  ["sfx/s1486.mp3", 139.2, 0.16, 3.4], // the casing falls away
  ["sfx/m2658.mp3", 138.0, 0.08, 11.6], // open air, closing pull-back
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 145.0, 145.6, LAST - 2.5, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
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

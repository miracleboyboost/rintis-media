import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.07, 12.0], // open air over Taipei
  ["sfx/s1061.mp3", 2.1, 0.16, 0.9], // 508 m
  ["sfx/s1486.mp3", 11.2, 0.24, 2.6], // the tower un-builds (whoosh)
  ["sfx/s1061.mp3", 19.3, 0.14, 0.9], // 80 m
  ["sfx/s1061.mp3", 31.0, 0.14, 0.9], // 8 mega columns
  ["sfx/s1061.mp3", 64.2, 0.14, 0.9], // 41
  ["sfx/s1061.mp3", 68.3, 0.16, 0.9], // 660 ton
  ["sfx/m2658.mp3", 79.2, 0.10, 13.8], // wind
  ["sfx/s1061.mp3", 97.4, 0.14, 0.9], // 40%
  ["sfx/m2658.mp3", 99.6, 0.13, 14.2], // Soudelor
  ["sfx/s1061.mp3", 104.2, 0.14, 0.9], // 160 km/jam
  ["sfx/m2658.mp3", 116.0, 0.07, 8.0], // open air again, closing pull-back
];

const LAST = TOTAL_FRAMES / FPS;
/** music bed under the voice, lifts after the last line, fades out with the pull-back */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 119.4, 120.0, LAST - 2.5, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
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

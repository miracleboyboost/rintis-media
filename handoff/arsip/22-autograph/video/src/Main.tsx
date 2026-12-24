import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Watermark } from "./ui/Kit";
import { Overlays, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.08, 17.6], // city air
  ["sfx/s1061.mp3", 2.2, 0.14, 0.9], // 383 m
  ["sfx/s1061.mp3", 12.9, 0.14, 0.9], // 75 lantai
  ["sfx/s1486.mp3", 17.3, 0.18, 3.4], // the ground section opens
  ["sfx/s1296.mp3", 23.2, 0.2, 4.6], // the tower sinks + tilts (illustration)
  ["sfx/s1486.mp3", 27.9, 0.14, 3.0], // rewind to the empty site
  ["sfx/s1296.mp3", 29.6, 0.1, 5.8], // the auger drills down
  ["sfx/s1061.mp3", 44.2, 0.14, 0.9], // 85 m
  ["sfx/s1061.mp3", 49.0, 0.14, 0.9], // 25 lantai
  ["sfx/s1296.mp3", 59.6, 0.1, 3.8], // digging the pit
  ["sfx/m2658.mp3", 84.0, 0.06, 12.0], // open air as the tower grows
  ["sfx/s1061.mp3", 92.6, 0.14, 0.9], // 383 m
  ["sfx/s2658.mp3", 98.8, 0.14, 5.2], // high wind
  ["sfx/s1296.mp3", 99.4, 0.12, 4.3], // quake rumble
  ["sfx/s781.mp3", 110.9, 0.14, 1.4], // the belt truss appears
  ["sfx/s2658.mp3", 117.4, 0.1, 3.8], // wind again, the tower holds
  ["sfx/s1061.mp3", 127.0, 0.14, 0.9], // 2023
  ["sfx/s1486.mp3", 136.8, 0.14, 3.4], // section opens under the tower
  ["sfx/m2658.mp3", 138.0, 0.08, 12.0], // open air, closing pull-back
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

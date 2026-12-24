import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Header } from "./ui/Kit";
import { OVERLAYS, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m2658.mp3", 0.0, 0.12, 5.1], // city air over the aerial
  ["sfx/s1486.mp3", 4.9, 0.13, 3.0], // to Silaban's office
  ["sfx/s1061.mp3", 21.9, 0.26, 0.9], // KETUHANAN
  ["sfx/m476.mp3", 28.3, 0.09, 3.0], // the winner: applause
  ["sfx/s1486.mp3", 29.1, 0.13, 3.0], // to the citadel
  ["sfx/s1061.mp3", 44.95, 0.26, 0.9], // 45 M
  ["sfx/s1061.mp3", 47.2, 0.26, 0.9], // 1945
  ["sfx/s1061.mp3", 50.0, 0.22, 0.9], // 12 tiang
  ["sfx/s1486.mp3", 54.8, 0.12, 3.0],
  ["sfx/m476.mp3", 61.1, 0.1, 4.6], // inauguration 1978
  ["sfx/s1061.mp3", 68.35, 0.26, 0.9], // 200.000
  ["sfx/s1486.mp3", 73.3, 0.12, 3.0], // to the tunnel aerial
  ["sfx/m2658.mp3", 82.6, 0.12, 7.7], // evening air, closing beat
];

const LAST = TOTAL_FRAMES / FPS;
/** music: bed under the voice, lifts a little for the closing beat, then fades out */
const music = (f: number) => {
  const t = f / FPS;
  return interpolate(t, [0, 1, 86.3, 87.3, LAST - 2.6, LAST - 0.1], [0, 0.06, 0.06, 0.095, 0.095, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

export const MainVideo: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    {SCENES.map((s) => {
      const O = OVERLAYS[s.id];
      return (
        <Sequence key={s.id} name={s.id} from={s.f0} durationInFrames={s.n} premountFor={24}>
          <View id={s.id} />
          <Grade />
          {O ? <O t0={s.from} /> : null}
          <Header kicker={s.kicker} title={s.title} instant={s.f0 === 0} />
        </Sequence>
      );
    })}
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

import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES } from "./theme";
import { Captions, Grade, Header } from "./ui/Kit";
import { OVERLAYS } from "./Shots";
import { View } from "./k3d/scenes";

/** sound design: [file, at seconds, volume, seconds] */
export const SFX: [string, number, number, number][] = [
  ["sfx/s1486.mp3", 6.55, 0.22, 3.0], // to the islands
  ["sfx/s1486.mp3", 14.95, 0.2, 3.0], // pull back to space
  ["sfx/s1061.mp3", 18.8, 0.35, 0.9], // A
  ["sfx/s1061.mp3", 21.12, 0.35, 0.9], // B
  ["sfx/s1061.mp3", 23.68, 0.35, 0.9], // C
  ["sfx/s1206.mp3", 27.86, 0.1, 4.6], // pad by the sea (Cape Canaveral)
  ["sfx/s1296.mp3", 32.3, 0.32, 2.6], // engines
  ["sfx/s781.mp3", 34.45, 0.22, 1.6], // separation
  ["sfx/s1486.mp3", 45.85, 0.18, 3.0],
  ["sfx/s1061.mp3", 53.98, 0.4, 0.9], // "Jawabannya C"
  ["sfx/s1486.mp3", 80.1, 0.18, 3.0],
  ["sfx/s1486.mp3", 86.3, 0.18, 3.0],
];

export const MainVideo: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    {SCENES.map((s) => {
      const from = Math.round(s.from * FPS);
      const dur = Math.round(s.to * FPS) - from;
      const O = OVERLAYS[s.id];
      return (
        <Sequence key={s.id} name={s.id} from={from} durationInFrames={dur} premountFor={24}>
          <View id={s.id} />
          <Grade />
          {O ? <O t0={s.from} /> : null}
          <Header kicker={s.kicker} title={s.title} instant={s.from === 0} />
        </Sequence>
      );
    })}
    <Captions />
    <Audio src={staticFile("voice.mp3")} />
    <Audio src={staticFile("sfx/music.mp3")} volume={() => 0.06} />
    {SFX.map(([f, at, v, len], i) => (
      <Sequence key={i} from={Math.round(at * FPS)} durationInFrames={Math.round(len * FPS)} name={`sfx-${i}`}>
        <Audio src={staticFile(f)} volume={(fr) => v * interpolate(fr, [0, 2, (len - 0.6) * FPS, len * FPS], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      </Sequence>
    ))}
  </AbsoluteFill>
);

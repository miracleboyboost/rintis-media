import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES } from "./theme";
import { Captions, Grade, Header } from "./ui/Kit";
import { OVERLAYS } from "./Shots";
import { View } from "./k3d/scenes";

/** sound design: [file, at seconds, volume, seconds] */
export const SFX: [string, number, number, number][] = [
  ["sfx/s2782.mp3", 0.45, 0.9, 4.5], // hook blast
  ["sfx/s1296.mp3", 0.6, 0.45, 4.4], // rumble
  ["sfx/s1486.mp3", 4.85, 0.28, 3.0], // into the map
  ["sfx/s2658.mp3", 5.0, 0.18, 3.7], // high wind
  ["sfx/s1296.mp3", 8.6, 0.4, 3.3],
  ["sfx/s1686.mp3", 10.6, 0.9, 4.0], // meledak
  ["sfx/s1300.mp3", 11.4, 0.3, 2.5], // volcanic lightning
  ["sfx/s1200.mp3", 11.9, 0.35, 6.6], // windy sea
  ["sfx/s1187.mp3", 11.9, 0.3, 6.6], // ship creaks
  ["sfx/s1278.mp3", 14.0, 0.85, 4.5], // blast reaches the ship
  ["sfx/s1072.mp3", 18.55, 0.22, 8.8], // old room clock
  ["sfx/s1686.mp3", 23.45, 0.55, 3.2], // needle jump
  ["sfx/s1486.mp3", 27.25, 0.28, 3.0], // to the globe
  ["sfx/s2658.mp3", 27.4, 0.14, 9.8],
  ["sfx/s1278.mp3", 36.05, 0.6, 1.2], // "meriam"
  ["sfx/s1489.mp3", 37.3, 0.4, 2.3], // pressure wave
  ["sfx/s2658.mp3", 37.2, 0.18, 4.6],
  ["sfx/s1072.mp3", 41.85, 0.3, 2.5], // barograph
  ["sfx/s1206.mp3", 44.4, 0.25, 4.5], // calm shore, sea drawing back
  ["sfx/s1194.mp3", 47.5, 0.45, 6.2], // the wave comes
  ["sfx/s781.mp3", 49.9, 0.8, 3.7], // impact
  ["sfx/s1296.mp3", 53.6, 0.5, 3.7], // collapse rumble
  ["sfx/s2782.mp3", 54.4, 0.35, 2.8],
  ["sfx/s1486.mp3", 57.15, 0.25, 3.0],
  ["sfx/s2658.mp3", 57.3, 0.22, 3.8],
  ["sfx/s603.mp3", 65.25, 0.25, 3.4], // alarm bell: "ada kebakaran"
  ["sfx/s1196.mp3", 68.7, 0.25, 6.9],
  ["sfx/s1686.mp3", 69.2, 0.35, 3.0], // surtseyan blasts
  ["sfx/s1061.mp3", 81.94, 0.4, 0.9], // "dicatat"
  ["sfx/s1196.mp3", 83.1, 0.3, 7.5], // calm sea, end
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

import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES } from "./theme";
import { Captions, Grade, Header } from "./ui/Kit";
import { OVERLAYS, View } from "./Shots";

/** sound design: [file, at seconds, volume, seconds] (Mixkit free SFX) */
export const SFX: [string, number, number, number][] = [
  ["sfx/m1590.mp3", 0.0, 0.26, 6.4], // DC-3 droning over Aceh
  ["sfx/s1486.mp3", 6.05, 0.16, 3.0], // to the gold
  ["sfx/m1939.mp3", 6.45, 0.35, 1.2], // coins handled
  ["sfx/m3187.mp3", 8.6, 0.32, 1.7], // gold into the pan
  ["sfx/s1486.mp3", 10.5, 0.16, 3.0], // to the map
  ["sfx/m476.mp3", 13.8, 0.1, 3.2], // 1948 meeting, applause
  ["sfx/m1993.mp3", 20.85, 0.4, 1.1], // jewellery dropping
  ["sfx/m1989.mp3", 21.8, 0.3, 1.3],
  ["sfx/m2003.mp3", 22.6, 0.3, 1.2],
  ["sfx/s1061.mp3", 24.0, 0.32, 0.9], // ±20 kg
  ["sfx/m2658.mp3", 27.2, 0.12, 6.9], // airfield wind
  ["sfx/s1061.mp3", 30.7, 0.32, 0.9], // SEULAWAH
  ["sfx/s1486.mp3", 34.0, 0.16, 3.0],
  ["sfx/m1579.mp3", 34.9, 0.2, 4.2], // flight to Calcutta
  ["sfx/m1568.mp3", 42.4, 0.16, 3.9], // attack on Yogyakarta
  ["sfx/m2658.mp3", 46.3, 0.16, 2.5],
  ["sfx/m2698.mp3", 49.4, 0.3, 1.9], // props start turning
  ["sfx/m1571.mp3", 50.2, 0.3, 2.6], // engines running
  ["sfx/m1590.mp3", 52.7, 0.34, 3.9], // take-off roll
  ["sfx/s1486.mp3", 56.4, 0.16, 3.0],
  ["sfx/m1579.mp3", 57.4, 0.18, 4.2],
  ["sfx/s1061.mp3", 61.1, 0.3, 0.9], // INDONESIAN AIRWAYS
  ["sfx/m1588.mp3", 64.5, 0.3, 4.7], // flying away
  ["sfx/s1061.mp3", 65.1, 0.3, 0.9],
  ["sfx/m2658.mp3", 69.2, 0.14, 7.0], // the monument today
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

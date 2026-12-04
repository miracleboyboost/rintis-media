import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { FPS, SCENES } from "./theme";
import { Captions, Grade, Header } from "./ui/Kit";
import { OVERLAYS } from "./Shots";
import { View } from "./k3d/scenes";

/** sound design: [file, at seconds, volume, seconds] */
export const SFX: [string, number, number, number][] = [
  ["sfx/m1177.mp3", 0.0, 0.22, 7.8], // wind at altitude, no engines
  ["sfx/s1486.mp3", 7.55, 0.2, 3.0], // to the globe
  ["sfx/s1486.mp3", 10.6, 0.16, 3.0], // down to the apron
  ["sfx/s1061.mp3", 18.5, 0.35, 0.9], // "rusak"
  ["sfx/s1490.mp3", 19.5, 0.25, 1.8], // dripstick drops
  ["sfx/s1061.mp3", 25.3, 0.3, 0.9],
  ["sfx/s1061.mp3", 26.6, 0.3, 0.9],
  ["sfx/s1061.mp3", 28.9, 0.3, 0.9],
  ["sfx/s1061.mp3", 33.95, 0.35, 0.9], // A
  ["sfx/s1061.mp3", 35.4, 0.35, 0.9], // B
  ["sfx/s1061.mp3", 36.6, 0.35, 0.9], // C
  ["sfx/m2650.mp3", 39.45, 0.4, 3.2], // left engine runs down
  ["sfx/m2650.mp3", 40.55, 0.35, 3.0], // right engine
  ["sfx/m1004.mp3", 40.9, 0.14, 3.2], // warning
  ["sfx/m990.mp3", 42.45, 0.12, 1.9],
  ["sfx/m1177.mp3", 44.3, 0.28, 5.2], // glide
  ["sfx/s1486.mp3", 49.3, 0.18, 3.0], // to the map
  ["sfx/m1177.mp3", 49.45, 0.12, 9.5],
  ["sfx/m368.mp3", 58.95, 0.3, 5.6], // drag-race family day
  ["sfx/m1561.mp3", 59.3, 0.12, 5.0],
  ["sfx/m1538.mp3", 61.2, 0.22, 3.3],
  ["sfx/m1177.mp3", 64.5, 0.3, 7.3], // silent glider slipping in
  ["sfx/m2980.mp3", 72.65, 0.55, 2.0], // nose gear snaps
  ["sfx/s1296.mp3", 72.8, 0.5, 5.2], // scraping
  ["sfx/m368.mp3", 76.6, 0.18, 2.3],
  ["sfx/s1486.mp3", 78.65, 0.18, 3.0],
  ["sfx/s1061.mp3", 80.0, 0.4, 0.9], // "Jawabannya C"
  ["sfx/m368.mp3", 82.85, 0.16, 3.2],
  ["sfx/s1486.mp3", 85.85, 0.18, 3.0],
  ["sfx/m1177.mp3", 90.25, 0.2, 8.4],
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

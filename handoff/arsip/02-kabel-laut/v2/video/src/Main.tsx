import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { SCENE_COMPONENTS } from "./scenes";
import { FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions, Grade, Header } from "./ui/Kit";

/** sound design: [file, at seconds, volume] */
export const SFX: [string, number, number][] = [
  ["sfx/s2951.mp3", 3.25, 0.28], // satelit crossed out
  ["sfx/s1492.mp3", 4.0, 0.4], // whoosh into the sea
  ["sfx/s1321.mp3", 4.2, 0.25], // bubbles
  ["sfx/s1490.mp3", 6.35, 0.25],
  ["sfx/s2589.mp3", 15.85, 0.3], // fibers light up
  ["sfx/s1486.mp3", 18.45, 0.28], // to the globe
  ["sfx/s1143.mp3", 27.6, 0.28], // 150-200
  ["sfx/s2951.mp3", 31.9, 0.28], // bukan hiu
  ["sfx/s1143.mp3", 33.3, 0.25], // anchor
  ["sfx/s1490.mp3", 34.4, 0.22],
  ["sfx/s1490.mp3", 37.45, 0.22],
  ["sfx/s1490.mp3", 43.25, 0.22],
  ["sfx/s1143.mp3", 50.8, 0.28], // 5 km
  ["sfx/s2951.mp3", 53.95, 0.28], // penyelam crossed out
  ["sfx/s1492.mp3", 59.15, 0.35], // back underwater
  ["sfx/s1321.mp3", 59.3, 0.2],
  ["sfx/s1490.mp3", 61.85, 0.22],
  ["sfx/s1486.mp3", 65.1, 0.22],
  ["sfx/s1490.mp3", 69.1, 0.22],
];

export const MainVideo: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    {SCENES.map((s) => {
      const Comp = SCENE_COMPONENTS[s.id];
      const from = Math.round(s.from * FPS);
      const dur = Math.round(s.to * FPS) - from;
      return (
        <Sequence key={s.id} name={s.id} from={from} durationInFrames={dur} premountFor={30}>
          {Comp ? <Comp /> : null}
          <Grade />
          <Header kicker={s.kicker} title={s.title} instant={s.from === 0} />
        </Sequence>
      );
    })}
    <Captions />
    <Audio src={staticFile("voice.mp3")} />
    <Audio
      src={staticFile("sfx/music.mp3")}
      volume={(f) => interpolate(f, [0, 10, TOTAL_FRAMES - 10, TOTAL_FRAMES], [0.07, 0.07, 0.07, 0.07], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
    />
    {SFX.map(([f, at, v], i) => (
      <Sequence key={i} from={Math.round(at * FPS)} durationInFrames={Math.round(3 * FPS)} name={`sfx-${i}`}>
        <Audio src={staticFile(f)} volume={(fr) => v * interpolate(fr, [0, 2, 2.4 * FPS, 3 * FPS], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      </Sequence>
    ))}
  </AbsoluteFill>
);

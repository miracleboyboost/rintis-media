import React from "react";
import { AbsoluteFill, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { SCENE_COMPONENTS } from "./scenes";
import { Grade } from "./scenes/Media";
import { C, FPS, SCENES, TOTAL_FRAMES } from "./theme";
import { Captions } from "./ui/Captions";
import { ChapterBar, Header } from "./ui/Template";

/** sound design: [file, at seconds, volume] */
const SFX: [string, number, number][] = [
  ["sfx/s1492.mp3", 2.15, 0.45], // whoosh into the sea
  ["sfx/s1321.mp3", 2.3, 0.5], // deep water bubbles
  ["sfx/s1143.mp3", 4.75, 0.35], // "bukan satelit" hit
  ["sfx/s1486.mp3", 5.75, 0.3], // tunnel whoosh to globe
  ["sfx/s1490.mp3", 19.05, 0.35],
  ["sfx/s2589.mp3", 25.6, 0.3], // light energy (fiber)
  ["sfx/s1490.mp3", 31.4, 0.3],
  ["sfx/s1492.mp3", 38.6, 0.35],
  ["sfx/s1321.mp3", 39.6, 0.3],
  ["sfx/s2951.mp3", 50.75, 0.4], // "bukan" glitch
  ["sfx/s1143.mp3", 53.0, 0.3], // anchor hit
  ["sfx/s1490.mp3", 54.2, 0.3],
  ["sfx/s1492.mp3", 58.45, 0.4],
  ["sfx/s2589.mp3", 58.6, 0.35], // light pulses
  ["sfx/s1486.mp3", 62.3, 0.3],
];

export const MainVideo: React.FC = () => (
  <AbsoluteFill style={{ background: C.ink }}>
    {SCENES.map((s, i) => {
      const Comp = SCENE_COMPONENTS[s.id];
      const from = Math.round(s.from * FPS);
      const dur = Math.round(s.to * FPS) - from;
      return (
        <Sequence key={s.id} name={s.id} from={from} durationInFrames={dur} premountFor={30}>
          {Comp ? <Comp /> : null}
          <Header index={i} kicker={s.kicker} title={s.title} />
        </Sequence>
      );
    })}
    <Grade />
    <ChapterBar />
    <Captions />
    <Audio src={staticFile("voice.mp3")} />
    <Audio
      src={staticFile("sfx/music.mp3")}
      volume={(f) => interpolate(f, [0, 20, TOTAL_FRAMES - 45, TOTAL_FRAMES], [0, 0.13, 0.13, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
    />
    {SFX.map(([f, at, v], i) => (
      <Sequence key={i} from={Math.round(at * FPS)} durationInFrames={Math.round(4 * FPS)} name={`sfx-${i}`}>
        <Audio src={staticFile(f)} volume={(fr) => v * interpolate(fr, [0, 2, 3.4 * FPS, 4 * FPS], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      </Sequence>
    ))}
  </AbsoluteFill>
);

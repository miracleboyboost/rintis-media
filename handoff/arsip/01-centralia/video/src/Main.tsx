import React from "react";
import { AbsoluteFill, Sequence, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { SCENE_COMPONENTS } from "./scenes";
import { C, FPS, SCENES } from "./theme";
import { Captions } from "./ui/Captions";
import { ChapterBar, Header } from "./ui/Template";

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
    <ChapterBar />
    <Captions />
    <Audio src={staticFile("voice.mp3")} />
  </AbsoluteFill>
);

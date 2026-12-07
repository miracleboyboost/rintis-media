import React from "react";
import { Composition, Folder } from "remotion";
import { FPS, HEIGHT, SCENES, TOTAL_FRAMES, WIDTH } from "./theme";
import { MainVideo } from "./Main";
import { OVERLAYS, View } from "./Shots";
import { Grade, Header } from "./ui/Kit";
import { THUMBS, Thumb } from "./Thumbs";

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Main" component={MainVideo} durationInFrames={TOTAL_FRAMES} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Folder name="Thumbs">
      {Object.keys(THUMBS).map((k) => {
        const W: React.FC = () => <Thumb k={k} />;
        return <Composition key={k} id={`T-${k}`} component={W} durationInFrames={1} fps={FPS} width={WIDTH} height={HEIGHT} />;
      })}
    </Folder>
    <Folder name="Scenes">
      {SCENES.map((s) => {
        const O = OVERLAYS[s.id];
        const W: React.FC = () => (
          <>
            <View id={s.id} />
            <Grade />
            {O ? <O t0={s.from} /> : null}
            <Header kicker={s.kicker} title={s.title} instant />
          </>
        );
        return <Composition key={s.id} id={`S-${s.id.replace("_", "-")}`} component={W} durationInFrames={s.n} fps={FPS} width={WIDTH} height={HEIGHT} />;
      })}
    </Folder>
  </>
);

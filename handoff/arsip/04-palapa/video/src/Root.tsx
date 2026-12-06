import React from "react";
import { Composition, Folder } from "remotion";
import { Thumb } from "./Thumb";
import { MainVideo } from "./Main";
import { FPS, HEIGHT, SCENES, TOTAL_FRAMES, WIDTH } from "./theme";
import { Grade, Header } from "./ui/Kit";
import { OVERLAYS } from "./Shots";
import { View } from "./k3d/scenes";

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Thumb" component={Thumb} durationInFrames={122} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Composition id="Main" component={MainVideo} durationInFrames={TOTAL_FRAMES} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Folder name="Scenes">
      {SCENES.map((s) => {
        const O = OVERLAYS[s.id];
        const W: React.FC = () => (
          <>
            <View id={s.id} />
            <Grade />
            {O ? <O t0={s.from} /> : null}
            <Header kicker={s.kicker} title={s.title} />
          </>
        );
        return <Composition key={s.id} id={`S-${s.id}`} component={W} durationInFrames={Math.round((s.to - s.from) * FPS)} fps={FPS} width={WIDTH} height={HEIGHT} />;
      })}
    </Folder>
  </>
);

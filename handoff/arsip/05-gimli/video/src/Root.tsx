import React from "react";
import { Composition, Folder } from "remotion";
import { FPS, HEIGHT, SCENES, TOTAL_FRAMES, WIDTH } from "./theme";
import { MainVideo } from "./Main";
import { Thumb } from "./Thumb";
import { View } from "./k3d/scenes";

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Main" component={MainVideo} durationInFrames={TOTAL_FRAMES} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Composition id="Thumb" component={Thumb} durationInFrames={1} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Composition id="Studio" component={() => <View id="Studio" />} durationInFrames={6} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Folder name="Scenes">
      {SCENES.map((s) => {
        const W: React.FC = () => <View id={s.id} />;
        return <Composition key={s.id} id={`S-${s.id}`} component={W} durationInFrames={Math.round((s.to - s.from) * FPS)} fps={FPS} width={WIDTH} height={HEIGHT} />;
      })}
    </Folder>
  </>
);

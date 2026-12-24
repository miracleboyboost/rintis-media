import React from "react";
import { Composition, Folder } from "remotion";
import { MainVideo } from "./Main";
import { SCENE_COMPONENTS } from "./scenes";
import { FPS, HEIGHT, SCENES, TOTAL_FRAMES, WIDTH } from "./theme";
import { Header } from "./ui/Template";

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Main" component={MainVideo} durationInFrames={TOTAL_FRAMES} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Folder name="Scenes">
      {SCENES.map((s, i) => {
        const Comp = SCENE_COMPONENTS[s.id];
        if (!Comp) return null;
        const W: React.FC = () => (
          <>
            <Comp />
            <Header index={i} kicker={s.kicker} title={s.title} />
          </>
        );
        return <Composition key={s.id} id={`S-${s.id}`} component={W} durationInFrames={Math.round((s.to - s.from) * FPS)} fps={FPS} width={WIDTH} height={HEIGHT} />;
      })}
    </Folder>
  </>
);

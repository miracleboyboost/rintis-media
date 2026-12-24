import React from "react";
import { Composition, Folder } from "remotion";
import { FPS, HEIGHT, TOTAL_FRAMES, WIDTH } from "./theme";
import { MainVideo } from "./Main";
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
  </>
);

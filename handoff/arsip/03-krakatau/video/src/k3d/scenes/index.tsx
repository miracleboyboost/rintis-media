import React from "react";
import { AbsoluteFill } from "remotion";
import { Anak, Collapse, Final, Hook, Plume } from "./landscape";
import { AshGlobe, MapScene, Rodrigues, Wave } from "./maps";
import { Baro, Gauge, Post, RedSky, Ship, Tsunami } from "./objects";

/** 3D view per scene id (theme.SCENES); missing ids render black */
export const VIEWS: Record<string, React.FC> = { Hook, Plume, Collapse, Anak, Final, Map: MapScene, Rodrigues, Wave, Ash: AshGlobe, Ship, Gauge, Baro, Tsunami, RedSky, Post };

export const View: React.FC<{ id: string }> = ({ id }) => {
  const V = VIEWS[id];
  return <AbsoluteFill style={{ background: "#000" }}>{V ? <V /> : null}</AbsoluteFill>;
};

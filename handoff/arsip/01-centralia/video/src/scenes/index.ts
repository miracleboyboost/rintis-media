import React from "react";
import { S01Yard, S02Shaft, S03Where, S04Fire, S05Then } from "./Part1";
import { S06Maze, S07Spark, S08Spread, S09Why, S10Fail, S11Rescue } from "./Part2";
import { S12Exodus, S13Empty, S14Graffiti, S15Five, S16Outro } from "./Part3";

export const SCENE_COMPONENTS: Record<string, React.FC> = {
  Yard: S01Yard,
  Shaft: S02Shaft,
  Where: S03Where,
  Fire: S04Fire,
  Then: S05Then,
  Maze: S06Maze,
  Spark: S07Spark,
  Spread: S08Spread,
  Why: S09Why,
  Fail: S10Fail,
  Rescue: S11Rescue,
  Exodus: S12Exodus,
  Empty: S13Empty,
  Graffiti: S14Graffiti,
  Five: S15Five,
  Outro: S16Outro,
};

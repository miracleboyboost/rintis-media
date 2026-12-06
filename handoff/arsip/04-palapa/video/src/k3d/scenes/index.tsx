import React from "react";
import { AbsoluteFill } from "remotion";
import { Detail, Final, Hook, Satria, Sep } from "./space";
import { Cover, Islands, Orbit, Quiz } from "./globe";
import { Ground, Pad } from "./ground";
import { Oath } from "./oath";

const VIEWS: Record<string, React.FC> = { Hook, Detail, Final, Satria, Islands, Quiz, Orbit, Cover, Pad, Ground, Sep, Oath };

export const View: React.FC<{ id: string }> = ({ id }) => {
  const V = VIEWS[id];
  return <AbsoluteFill style={{ background: "#000" }}>{V ? <V /> : null}</AbsoluteFill>;
};

import React from "react";
import { AbsoluteFill } from "remotion";
import { Studio } from "./studio";
import { Again, Final, Hook, Out, Rat } from "./air";
import { Answer, Apron, Calc, Drip, Quiz } from "./apron";
import { Dark, Gauge } from "./cockpit";
import { MapView } from "./map";
import { Route } from "./route";
import { Land, Safe, Slip, Strip } from "./gimli";

const VIEWS: Record<string, React.FC> = { Studio, Hook, Out, Rat, Again, Final, Apron, Drip, Calc, Quiz, Answer, Gauge, Dark, Map: MapView, Route, Strip, Slip, Land, Safe };

export const View: React.FC<{ id: string }> = ({ id }) => {
  const V = VIEWS[id];
  return <AbsoluteFill style={{ background: "#000" }}>{V ? <V /> : null}</AbsoluteFill>;
};

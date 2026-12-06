import React from "react";
import { OutroShot, PhoneShot } from "./PhoneScenes";
import { DiveShot, FiberShot, GlobeShot, SatShot, SizeShot } from "./Intro";
import { AnchorShot, BreakShot, BuryShot, DamageShot, DeepShot, DiverShot, NetShot, SharkShot } from "./Mid";
import { GrapnelShot, SpliceShot, WeeksShot } from "./Sea";

export const SCENE_COMPONENTS: Record<string, React.FC> = {
  Phone: PhoneShot,
  Sat: SatShot,
  Dive: DiveShot,
  Size: SizeShot,
  Fiber: FiberShot,
  Globe: GlobeShot,
  Damage: DamageShot,
  Shark: SharkShot,
  Anchor: AnchorShot,
  Net: NetShot,
  Bury: BuryShot,
  Deep: DeepShot,
  Break: BreakShot,
  Diver: DiverShot,
  Grapnel: GrapnelShot,
  Splice: SpliceShot,
  Weeks: WeeksShot,
  Outro: OutroShot,
};

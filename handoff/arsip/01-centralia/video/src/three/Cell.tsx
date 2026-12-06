import React from "react";
import { ArmPose, RobotArm, cyclePose } from "./RobotArm";
import { Conveyor, Crate, Fence, Floor, Hall, Realism, SafetyLines, Sun } from "./Factory";
import { rand } from "../theme";
import { Cabinet, CableTray, Forklift, HighBay, Pallet, Rack, Sign, Walkway } from "./Props";

export const WORK_POSES: ArmPose[] = [
  { j1: -0.9, j2: -0.55, j3: 0.15, j4: 0, j5: -1.1, j6: 0 },
  { j1: -0.9, j2: -0.75, j3: 0.35, j4: 0, j5: -1.2, j6: 0 },
  { j1: 0.2, j2: -0.3, j3: -0.2, j4: 0.6, j5: -0.8, j6: 1.2 },
  { j1: 0.9, j2: -0.7, j3: 0.3, j4: 0, j5: -1.2, j6: 0 },
  { j1: 0.9, j2: -0.45, j3: 0.05, j4: 0, j5: -1.0, j6: 0 },
];

/** Daylight factory hall with background robot cells working */
export const DayFactory: React.FC<{ t: number; bgRobots?: boolean; hallLength?: number }> = ({ t, bgRobots = true, hallLength = 64 }) => (
  <>
    <Realism bg="#a7b4c4" exposure={0.95} envIntensity={0.7} fogNear={30} fogFar={140} />
    <hemisphereLight args={["#e6efff", "#8c8576", 0.55]} />
    <Sun position={[10, 16, 8]} intensity={2.8} />
    <Floor />
    <Hall length={hallLength} />
    {bgRobots &&
      [-12, -6, 6, 12].map((x, i) => (
        <group key={x}>
          <RobotArm
            pose={cyclePose(WORK_POSES, t, 5 + rand(i) * 2, rand(i + 4) * 5)}
            position={[x, 0, -7]}
            yaw={Math.PI / 2}
            tool={i % 2 ? "torch" : "gripper"}
          />
          <SafetyLines x={x} z={-7} w={4} d={4} />
          <Conveyor position={[x, 0, -9.6]} length={5} t={t} />
        </group>
      ))}
    {bgRobots && (
      <>
        <Fence from={[-15, -4.5]} to={[15, -4.5]} />
        {[-12, -6, 6, 12].map((x) => (
          <group key={`s${x}`}>
            <Sign position={[x, 1.55, -4.47]} text="AREA ROBOT" />
            <Cabinet position={[x + 1.6, 0, -4.0]} rotY={Math.PI} status={x === 6 ? "yellow" : "green"} />
          </group>
        ))}
        {[-14, -13.4, 13.2, 14].map((x, i) => (
          <Crate key={x} position={[x, 0.15, 3 + i * 0.4]} size={0.6} rotY={i} />
        ))}
      </>
    )}
    <Walkway x={0} z={-3.6} length={hallLength} />
    <Rack position={[-9, 0, 9]} bays={4} seed={5} />
    <Rack position={[9, 0, 9]} bays={4} seed={9} />
    <Pallet position={[4.5, 0, 6.2]} rotY={0.3} load={2} seed={2} />
    <Pallet position={[-5, 0, 6.5]} rotY={-0.2} load={1} seed={7} />
    <Forklift position={[-3.2 + Math.sin(t * 0.3) * 0.5, 0, 6.4]} rotY={0.25} />
    <CableTray z={-6} />
    <CableTray z={5} />
    {[-24, -16, -8, 0, 8, 16, 24].map((x) =>
      [-6, 2].map((z) => <HighBay key={`${x}${z}`} position={[x, 8.4, z]} />),
    )}
  </>
);

/** Night "lights-out" factory: dim blue, only machine lights */
export const DarkFactory: React.FC = () => (
  <>
    <Realism bg="#05070d" exposure={0.9} envIntensity={0.12} fogNear={8} fogFar={48} />
    <hemisphereLight args={["#2a3d66", "#05060a", 0.25]} />
    <directionalLight position={[-6, 10, 4]} intensity={0.35} color="#7aa2ff" castShadow shadow-mapSize-width={1024} shadow-mapSize-height={1024} />
    <Floor dark />
    <Hall dark />
  </>
);

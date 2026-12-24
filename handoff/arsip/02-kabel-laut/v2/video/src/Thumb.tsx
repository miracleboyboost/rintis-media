import React from "react";
import { AbsoluteFill } from "remotion";
import { Stage } from "./three/Stage";
import { CameraRig } from "./three/Env";
import { Cable, MarineSnow, Rays, Rocks, Sand, SeabedEnv, cableZ, seabedLow } from "./three/Seabed";
import { Bubbles } from "./three/Creatures";
import { WaterSurfaceUnder } from "./scenes/Intro";
import { BRIGHT } from "./scenes/Mid";
import { CamT, proj } from "./scenes/common";
import { K, mono, sans } from "./theme";

const T = 12.4;
const cam: CamT = { pos: [-0.9, 1.05, cableZ(-0.9) + 1.7], look: [2.4, 0.85, cableZ(2.4) - 0.6], fov: 48 };

const stroke = (px: number) => ({ WebkitTextStroke: `${px}px #10201c`, paintOrder: "stroke fill" as const });

export const Thumb: React.FC = () => {
  const c = proj([0.9, seabedLow(0.9, cableZ(0.9)) + 0.05, cableZ(0.9)], cam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Stage bloom={0.35} threshold={0.75}>
        <SeabedEnv fog={0.055} exposure={1.3} palette={BRIGHT} />
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <WaterSurfaceUnder y={9} t={T} center={[cam.pos[0], cam.pos[2]]} />
        <Sand t={T} cx={0} cz={0} caus={1.1} color="#d3caa9" />
        <Rocks t={T} seed={4} n={50} area={[-20, 40, -30, -1.5]} avoidZ={[-2, 2]} />
        <Cable t={T} />
        <Rays t={T} center={[cam.pos[0] + 4, 0, cam.pos[2] - 6]} opacity={0.32} />
        <MarineSnow t={T} center={cam.pos} />
        <Bubbles t={T} center={[cam.pos[0] + 2.5, 2.5, cam.pos[2] - 3]} n={70} box={[3, 6, 2]} size={0.05} speed={2} />
      </Stage>

      {/* readability gradient behind the title */}
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(4,28,36,0.78) 0%, rgba(4,28,36,0.45) 38%, rgba(4,28,36,0) 58%)" }} />

      <div style={{ position: "absolute", top: 300, left: 0, right: 0, display: "flex", flexDirection: "column", alignItems: "center" }}>
        <div style={{ background: "white", color: K.ink, fontFamily: mono, fontWeight: 800, fontSize: 30, letterSpacing: 2, padding: "8px 22px", borderRadius: 10, border: "3px solid #10201c" }}>
          KISAH DARI BUMI #01
        </div>
        <div style={{ marginTop: 28, fontFamily: sans, fontWeight: 800, fontSize: 112, lineHeight: 1.0, color: "white", textAlign: "center", ...stroke(12) }}>
          INTERNETMU
          <br />
          LEWAT
        </div>
        <div style={{ marginTop: 6, fontFamily: sans, fontWeight: 800, fontSize: 150, lineHeight: 1.0, color: K.yellow, textAlign: "center", ...stroke(14) }}>
          DASAR LAUT
        </div>
        <div style={{ marginTop: 34, display: "flex", alignItems: "center", gap: 14, background: K.red, color: "white", fontFamily: sans, fontWeight: 800, fontSize: 46, padding: "10px 28px 10px 14px", borderRadius: 14, border: "4px solid white" }}>
          <svg width={50} height={50} viewBox="0 0 50 50">
            <circle cx={25} cy={25} r={23} fill="white" />
            <path d="M15 15 L35 35 M35 15 L15 35" stroke={K.red} strokeWidth={7} strokeLinecap="round" />
          </svg>
          <span style={{ textDecoration: "line-through", textDecorationThickness: 5 }}>BUKAN SATELIT</span>
        </div>
      </div>

      {/* pointer to the cable */}
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <line x1={c.x} y1={c.y} x2={c.x + 120} y2={c.y - 190} stroke="white" strokeWidth={5} />
        <circle cx={c.x} cy={c.y} r={13} fill={K.green} stroke="white" strokeWidth={5} />
      </svg>
      <div
        style={{
          position: "absolute",
          left: Math.max(40, Math.min(1080 - 380, c.x - 40)),
          top: c.y - 260,
          background: K.ink,
          color: "white",
          fontFamily: sans,
          fontWeight: 800,
          fontSize: 44,
          padding: "10px 24px",
          borderRadius: 14,
          border: "4px solid white",
        }}
      >
        KABEL ±2 CM
      </div>
    </AbsoluteFill>
  );
};

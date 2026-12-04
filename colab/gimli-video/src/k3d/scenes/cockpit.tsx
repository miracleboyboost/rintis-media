import React, { useMemo } from "react";
import * as THREE from "three";
import { Cam, CameraRig, Stage, V3, lerp, rnd, smooth, useT } from "../core";
import { canvasTex } from "../util";

/* 767 forward panel close-up (first-generation EFIS CRTs + fuel quantity indicators). Units: metres, panel in the x-y plane facing +z. */

const PANEL = "#4b5157";
const label = (g: CanvasRenderingContext2D, txt: string, x: number, y: number, size: number, color = "#e8e6de", align: CanvasTextAlign = "center") => {
  g.fillStyle = color;
  g.font = `600 ${size}px Helvetica, Arial, sans-serif`;
  g.textAlign = align;
  g.textBaseline = "middle";
  g.fillText(txt, x, y);
};

const panelTex = () =>
  canvasTex(
    2048,
    1536,
    (g) => {
      g.fillStyle = PANEL;
      g.fillRect(0, 0, 2048, 1536);
      for (let k = 0; k < 30000; k++) {
        g.fillStyle = rnd(k) > 0.5 ? "rgba(0,0,0,0.08)" : "rgba(255,255,255,0.05)";
        g.fillRect(rnd(k * 1.3) * 2048, rnd(k * 2.7) * 1536, 2, 2);
      }
      // panel seams + screws
      g.fillStyle = "rgba(0,0,0,0.5)";
      for (const x of [700, 1380]) g.fillRect(x, 0, 4, 1536);
      g.fillRect(0, 760, 2048, 4);
      for (let i = 0; i < 40; i++) {
        const x = [30, 670, 730, 1350, 1410, 2018][i % 6], y = 40 + Math.floor(i / 6) * 230;
        g.fillStyle = "#24282b";
        g.beginPath();
        g.arc(x, y, 9, 0, Math.PI * 2);
        g.fill();
        g.fillStyle = "#6b7076";
        g.fillRect(x - 6, y - 1, 12, 2);
      }
      label(g, "EFIS", 350, 60, 34);
      label(g, "FUEL QTY", 1700, 820, 46);
      label(g, "KG × 1000", 1700, 870, 30, "#bfbcb2");
      label(g, "LEFT", 1500, 1140, 32);
      label(g, "CTR", 1700, 1140, 32);
      label(g, "RIGHT", 1900, 1140, 32);
      label(g, "TOTAL", 1700, 1490, 30);
      label(g, "ALT", 1040, 120, 30);
      label(g, "IAS", 1040, 860, 30);
    },
    [1, 1],
  );

/** EADI: sky over ground, pitch ladder, aircraft symbol */
const adiTex = () =>
  canvasTex(
    1024,
    1024,
    (g) => {
      g.fillStyle = "#05070a";
      g.fillRect(0, 0, 1024, 1024);
      g.save();
      g.beginPath();
      g.roundRect(120, 140, 784, 744, 60);
      g.clip();
      g.translate(512, 512);
      g.rotate(-0.08);
      g.fillStyle = "#1f8fd6";
      g.fillRect(-800, -800, 1600, 820);
      g.fillStyle = "#9a5a2a";
      g.fillRect(-800, 20, 1600, 800);
      g.fillStyle = "#f2f2f2";
      g.fillRect(-800, 14, 1600, 8);
      for (let p = -3; p <= 3; p++) {
        if (!p) continue;
        const y = 20 - p * 70;
        const w = p % 2 ? 90 : 170;
        g.fillRect(-w / 2, y - 3, w, 6);
      }
      g.restore();
      g.fillStyle = "#f3d23a";
      g.fillRect(300, 505, 150, 16);
      g.fillRect(574, 505, 150, 16);
      g.fillRect(500, 500, 24, 24);
      g.strokeStyle = "#4fd36b";
      g.lineWidth = 6;
      g.strokeRect(150, 60, 724, 56);
      label(g, "SPD  268     LNAV     VNAV PTH", 512, 90, 34, "#4fd36b");
      label(g, "CMD", 512, 950, 40, "#4fd36b");
    },
    [1, 1],
  );

/** EHSI: map mode arc */
const hsiTex = () =>
  canvasTex(
    1024,
    1024,
    (g) => {
      g.fillStyle = "#05070a";
      g.fillRect(0, 0, 1024, 1024);
      g.strokeStyle = "#e9e9e9";
      g.lineWidth = 5;
      g.beginPath();
      g.arc(512, 860, 640, Math.PI * 1.22, Math.PI * 1.78);
      g.stroke();
      for (let i = -12; i <= 12; i++) {
        const a = -Math.PI / 2 + i * 0.05;
        const r0 = 640, r1 = i % 2 ? 615 : 590;
        g.beginPath();
        g.moveTo(512 + Math.cos(a) * r0, 860 + Math.sin(a) * r0);
        g.lineTo(512 + Math.cos(a) * r1, 860 + Math.sin(a) * r1);
        g.stroke();
      }
      label(g, "273", 512, 180, 48, "#e9e9e9");
      g.strokeStyle = "#e050e0";
      g.lineWidth = 6;
      g.beginPath();
      g.moveTo(512, 860);
      g.lineTo(560, 300);
      g.stroke();
      g.fillStyle = "#e9e9e9";
      g.beginPath();
      g.moveTo(512, 820);
      g.lineTo(480, 880);
      g.lineTo(544, 880);
      g.closePath();
      g.fill();
      label(g, "YWG", 640, 330, 34, "#4fd0e0");
      label(g, "GS 469   TAS 470", 300, 80, 30, "#e9e9e9");
    },
    [1, 1],
  );

/** round standby gauge face */
const dialTex = (kind: "alt" | "ias") =>
  canvasTex(
    512,
    512,
    (g) => {
      g.fillStyle = "#111315";
      g.fillRect(0, 0, 512, 512);
      g.strokeStyle = "#e8e6de";
      g.lineWidth = 4;
      for (let i = 0; i < 50; i++) {
        const a = (i / 50) * Math.PI * 2;
        const r1 = i % 5 ? 222 : 200;
        g.beginPath();
        g.moveTo(256 + Math.cos(a) * 236, 256 + Math.sin(a) * 236);
        g.lineTo(256 + Math.cos(a) * r1, 256 + Math.sin(a) * r1);
        g.stroke();
      }
      for (let i = 0; i < 10; i++) {
        const a = (i / 10) * Math.PI * 2 - Math.PI / 2;
        label(g, `${kind === "alt" ? i : i * 50}`, 256 + Math.cos(a) * 170, 256 + Math.sin(a) * 170, 34);
      }
      g.fillStyle = "#f2f0e8";
      g.save();
      g.translate(256, 256);
      g.rotate(kind === "alt" ? 0.6 : 2.4);
      g.fillRect(-6, -190, 12, 200);
      g.restore();
      g.beginPath();
      g.arc(256, 256, 16, 0, Math.PI * 2);
      g.fill();
    },
    [1, 1],
  );

const glassMat = new THREE.MeshPhysicalMaterial({ color: "#000000", roughness: 0.08, metalness: 0, transparent: true, opacity: 0.18, clearcoat: 1, depthWrite: false });

const Screen: React.FC<{ map: THREE.Texture; on: number; pos: V3; size: number }> = ({ map, on, pos, size }) => {
  const mat = useMemo(() => new THREE.MeshBasicMaterial({ map, toneMapped: false }), [map]);
  mat.color.setScalar(on * 0.92);
  return (
    <group position={pos}>
      {/* bezel */}
      <mesh position={[0, 0, 0.012]}>
        <boxGeometry args={[size + 0.05, size + 0.05, 0.025]} />
        <meshStandardMaterial color="#1b1d20" roughness={0.6} />
      </mesh>
      <mesh position={[0, 0, 0.026]} material={mat}>
        <planeGeometry args={[size, size]} />
      </mesh>
      <mesh position={[0, 0, 0.03]} material={glassMat}>
        <planeGeometry args={[size, size]} />
      </mesh>
    </group>
  );
};

/** fuel quantity indicator: three digit windows + total, blank (processor failed) */
const FuelQty: React.FC<{ pos: V3 }> = ({ pos }) => {
  const win = (x: number, y: number, w: number) => (
    <group key={`${x}${y}`} position={[x, y, 0]}>
      <mesh position={[0, 0, 0.008]}>
        <boxGeometry args={[w + 0.02, 0.055, 0.016]} />
        <meshStandardMaterial color="#17191b" roughness={0.5} />
      </mesh>
      <mesh position={[0, 0, 0.017]}>
        <planeGeometry args={[w, 0.038]} />
        <meshPhysicalMaterial color="#060708" roughness={0.1} clearcoat={1} />
      </mesh>
    </group>
  );
  return (
    <group position={pos}>
      {win(-0.09, 0, 0.075)}
      {win(0, 0, 0.075)}
      {win(0.09, 0, 0.075)}
      {win(0, -0.115, 0.11)}
    </group>
  );
};

const Dial: React.FC<{ kind: "alt" | "ias"; pos: V3 }> = ({ kind, pos }) => {
  const map = useMemo(() => dialTex(kind), [kind]);
  return (
    <group position={pos}>
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 0, 0.015]}>
        <cylinderGeometry args={[0.052, 0.056, 0.03, 48]} />
        <meshStandardMaterial color="#17191b" roughness={0.6} />
      </mesh>
      <mesh position={[0, 0, 0.031]}>
        <circleGeometry args={[0.046, 48]} />
        <meshBasicMaterial map={map} />
      </mesh>
      <mesh position={[0, 0, 0.034]} material={glassMat}>
        <circleGeometry args={[0.046, 48]} />
      </mesh>
    </group>
  );
};

/* panel layout (panel 0.9 x 0.675 m, centre at origin) */
const PW = 0.9, PH = 0.675;
const px = (u: number) => (u / 2048 - 0.5) * PW;
const py = (v: number) => (0.5 - v / 1536) * PH;

const Panel: React.FC<{ efis: number }> = ({ efis }) => {
  const m = useMemo(() => ({ panel: new THREE.MeshStandardMaterial({ map: panelTex(), roughness: 0.75, metalness: 0.15 }), adi: adiTex(), hsi: hsiTex() }), []);
  return (
    <group>
      <mesh position={[0, 0, 0]} material={m.panel} receiveShadow>
        <boxGeometry args={[PW, PH, 0.02]} />
      </mesh>
      <mesh position={[0, -0.3, -0.02]}>
        <boxGeometry args={[2.4, 1.6, 0.02]} />
        <meshStandardMaterial color="#3f4449" roughness={0.85} />
      </mesh>
      <Screen map={m.adi} on={efis} pos={[px(350), py(380), 0.01]} size={0.18} />
      <Screen map={m.hsi} on={efis} pos={[px(350), py(1120), 0.01]} size={0.18} />
      <Dial kind="alt" pos={[px(1040), py(330), 0.01]} />
      <Dial kind="ias" pos={[px(1040), py(1070), 0.01]} />
      <FuelQty pos={[px(1700), py(1060), 0.01]} />
      {/* glareshield above the panel */}
      <mesh position={[0, PH / 2 + 0.02, 0.09]} rotation={[0.15, 0, 0]}>
        <boxGeometry args={[PW + 0.2, 0.04, 0.22]} />
        <meshStandardMaterial color="#2a2d31" roughness={0.9} />
      </mesh>
    </group>
  );
};

const CockpitStage: React.FC<{ cam: Cam; efis: number; warm?: number }> = ({ cam, efis, warm = 1 }) => (
  <Stage exposure={1.0}>
    <CameraRig cam={cam} near={0.02} far={50} />
    <color attach="background" args={["#15181b"]} />
    <ambientLight intensity={0.55} color="#b8c4d0" />
    {/* evening sun through the side window, low and warm */}
    <directionalLight position={[2.5, 1.6, 1.8]} intensity={2.1 * warm} color="#ffd9a8" />
    <directionalLight position={[-1, 1.5, 2]} intensity={0.55} color="#c5d4e6" />
    <Panel efis={efis} />
  </Stage>
);

/* ------------------------------------------------------------------ shots */
export const gaugeCam = (t: number): Cam => {
  const k = smooth(t / 3);
  return { pos: [lerp(px(1700) - 0.09, px(1700) - 0.05, k), lerp(py(1020) + 0.06, py(1020) + 0.04, k), lerp(0.86, 0.74, k)], look: [px(1700), py(1060), 0], fov: 36 };
};
export const Gauge: React.FC = () => <CockpitStage cam={gaugeCam(useT())} efis={1} />;

export const darkCam = (t: number): Cam => {
  const k = smooth(t / 1.9);
  return { pos: [lerp(px(350) + 0.12, px(350) + 0.1, k), lerp(py(750), py(750) - 0.01, k), lerp(0.78, 0.7, k)], look: [px(350) + 0.02, py(750), 0], fov: 40 };
};
/** both screens flicker and die about half a second in */
export const Dark: React.FC = () => {
  const t = useT();
  const f = useT() * 24;
  const on = t < 0.45 ? 1 : t < 0.75 ? (Math.floor(f) % 2 ? 0.25 : 0.85) : 0;
  return <CockpitStage cam={darkCam(t)} efis={on} />;
};

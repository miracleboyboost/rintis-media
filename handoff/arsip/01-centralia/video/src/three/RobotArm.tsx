import React, { useMemo } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

/**
 * Detailed generic 6-axis industrial robot arm (procedural).
 * Units ≈ meters. Base sits on y=0. Faces +X at yaw 0.
 */
export const ARM = {
  shoulder: new THREE.Vector3(0.18, 0.78, 0),
  L1: 1.05,
  L2: 0.95,
  tool: 0.32,
};

export type ArmPose = { j1: number; j2: number; j3: number; j4: number; j5: number; j6: number };
export const POSE_HOME: ArmPose = { j1: 0, j2: -0.25, j3: -0.35, j4: 0, j5: -0.6, j6: 0 };
export type Part = "base" | "turret" | "upper" | "fore" | "wrist" | "tool" | "motor";

export type ArmProps = {
  pose: ArmPose;
  position?: [number, number, number];
  yaw?: number;
  scale?: number;
  color?: string;
  tool?: "gripper" | "torch" | "camera" | "none";
  grip?: number;
  /** joint indices (1..6) that show rotation arrows */
  highlight?: number[];
  highlightAmt?: number;
  /** parts painted with orange highlight */
  focus?: Part[];
  focusAmt?: number;
  led?: string;
  children?: React.ReactNode;
};

/* ---------- shared materials & textures ---------- */
const darkMat = new THREE.MeshStandardMaterial({ color: "#2a2e35", metalness: 0.55, roughness: 0.42 });
const blackMat = new THREE.MeshStandardMaterial({ color: "#16181c", metalness: 0.3, roughness: 0.55 });
const steelMat = new THREE.MeshStandardMaterial({ color: "#c9ced6", metalness: 0.95, roughness: 0.22 });
const boltMat = new THREE.MeshStandardMaterial({ color: "#8e959f", metalness: 0.9, roughness: 0.3 });
const rubberMat = new THREE.MeshStandardMaterial({ color: "#101114", roughness: 0.8 });
const focusMat = new THREE.MeshStandardMaterial({ color: "#ff7a1a", emissive: "#ff5a00", emissiveIntensity: 0.35, roughness: 0.45 });

const decal = (draw: (ctx: CanvasRenderingContext2D) => void, w = 256, h = 256) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
};
let _warn: THREE.Texture | null = null;
const warnTex = () =>
  (_warn ??= decal((ctx) => {
    ctx.clearRect(0, 0, 256, 256);
    ctx.fillStyle = "#ffd21a";
    ctx.strokeStyle = "#111";
    ctx.lineWidth = 14;
    ctx.beginPath();
    ctx.moveTo(128, 18);
    ctx.lineTo(240, 228);
    ctx.lineTo(16, 228);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#111";
    ctx.font = "bold 150px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("!", 128, 210);
  }));
const plateTexCache: Record<string, THREE.Texture> = {};
const plateTex = (text: string) =>
  (plateTexCache[text] ??= decal(
    (ctx) => {
      ctx.fillStyle = "#d9dde3";
      ctx.fillRect(0, 0, 256, 96);
      ctx.strokeStyle = "#7b818a";
      ctx.lineWidth = 6;
      ctx.strokeRect(4, 4, 248, 88);
      ctx.fillStyle = "#22252b";
      ctx.font = "bold 44px monospace";
      ctx.textAlign = "center";
      ctx.fillText(text, 128, 64);
    },
    256,
    96,
  ));

/* ---------- geometry builders ---------- */
const lathe = (pts: [number, number][], seg = 56) =>
  new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg);

/** cast "bone" link profile between two circles, extruded along Z */
const linkGeo = (len: number, r0: number, r1: number, depth: number) => {
  const s = new THREE.Shape();
  s.absarc(0, 0, r0, Math.PI, 0, true);
  s.lineTo(r1, len);
  s.absarc(0, len, r1, 0, Math.PI, false);
  s.lineTo(-r0, 0);
  const g = new THREE.ExtrudeGeometry(s, {
    depth,
    bevelEnabled: true,
    bevelThickness: 0.03,
    bevelSize: 0.03,
    bevelSegments: 4,
    curveSegments: 32,
  });
  g.translate(0, 0, -depth / 2);
  g.computeVertexNormals();
  return g;
};

const BoltCircle: React.FC<{ r: number; n: number; z: number; size?: number }> = ({ r, n, z, size = 0.016 }) => (
  <>
    {new Array(n).fill(0).map((_, i) => {
      const a = (i / n) * Math.PI * 2;
      return (
        <mesh key={i} position={[Math.cos(a) * r, Math.sin(a) * r, z]} rotation={[Math.PI / 2, 0, 0]} material={boltMat}>
          <cylinderGeometry args={[size, size, 0.02, 6]} />
        </mesh>
      );
    })}
  </>
);

/** motor cap on a joint axis (axis = +Z local) */
const MotorCap: React.FC<{ r: number; len: number; z: number; mat?: THREE.Material }> = ({ r, len, z, mat = darkMat }) => (
  <group position={[0, 0, z]}>
    <mesh rotation={[Math.PI / 2, 0, 0]} material={mat} castShadow>
      <cylinderGeometry args={[r, r, len, 40]} />
    </mesh>
    {[0.25, 0.5, 0.75].map((k) => (
      <mesh key={k} rotation={[Math.PI / 2, 0, 0]} position={[0, 0, (k - 0.5) * len * Math.sign(z || 1)]} material={blackMat}>
        <cylinderGeometry args={[r + 0.006, r + 0.006, 0.01, 40]} />
      </mesh>
    ))}
    <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 0, (len / 2 + 0.01) * Math.sign(z || 1)]} material={blackMat}>
      <cylinderGeometry args={[r * 0.75, r * 0.75, 0.02, 32]} />
    </mesh>
    <BoltCircle r={r * 0.6} n={6} z={(len / 2 + 0.02) * Math.sign(z || 1)} size={0.01} />
  </group>
);

/** curved arrow showing rotation around local axis */
export const RotArrow: React.FC<{ r: number; axis: "x" | "y" | "z"; amt: number; color?: string; spin?: number }> = ({
  r,
  axis,
  amt,
  color = "#ff7a1a",
  spin = 0,
}) => {
  if (amt <= 0.001) return null;
  const rot: [number, number, number] = axis === "y" ? [Math.PI / 2, 0, spin] : axis === "x" ? [spin, Math.PI / 2, 0] : [0, 0, spin];
  const arc = Math.PI * 1.4 * Math.min(1, amt * 1.2);
  return (
    <group rotation={rot}>
      <mesh>
        <torusGeometry args={[r, 0.018, 10, 64, arc]} />
        <meshBasicMaterial color={color} toneMapped={false} transparent opacity={Math.min(1, amt * 1.5)} depthTest={false} />
      </mesh>
      <mesh position={[Math.cos(arc) * r, Math.sin(arc) * r, 0]} rotation={[0, 0, arc]}>
        <coneGeometry args={[0.045, 0.1, 16]} />
        <meshBasicMaterial color={color} toneMapped={false} transparent opacity={Math.min(1, amt * 1.5)} depthTest={false} />
      </mesh>
    </group>
  );
};

/* ---------- component ---------- */
export const RobotArm: React.FC<ArmProps> = ({
  pose,
  position = [0, 0, 0],
  yaw = 0,
  scale = 1,
  color = "#f5b014",
  tool = "gripper",
  grip = 0,
  highlight = [],
  highlightAmt = 0,
  focus = [],
  focusAmt = 1,
  led = "#22ff88",
  children,
}) => {
  const paint = useMemo(
    () => new THREE.MeshPhysicalMaterial({ color, metalness: 0.2, roughness: 0.36, clearcoat: 0.7, clearcoatRoughness: 0.18 }),
    [color],
  );
  const geo = useMemo(
    () => ({
      base: lathe([
        [0, 0],
        [0.46, 0],
        [0.46, 0.05],
        [0.42, 0.07],
        [0.4, 0.16],
        [0.36, 0.24],
        [0.33, 0.27],
        [0, 0.27],
      ]),
      turret: lathe([
        [0, 0],
        [0.36, 0],
        [0.37, 0.03],
        [0.34, 0.1],
        [0.31, 0.32],
        [0.28, 0.4],
        [0, 0.42],
      ]),
      upper: linkGeo(ARM.L1, 0.21, 0.16, 0.24),
      fore: lathe([
        [0.15, 0],
        [0.15, 0.06],
        [0.13, 0.12],
        [0.11, 0.55],
        [0.095, ARM.L2 - 0.12],
        [0.08, ARM.L2 - 0.08],
        [0, ARM.L2 - 0.08],
      ]),
      plate: new RoundedBoxGeometry(1.0, 0.06, 1.0, 3, 0.02),
      side: new RoundedBoxGeometry(0.26, 0.3, 0.34, 4, 0.04),
      elbowBox: new RoundedBoxGeometry(0.42, 0.3, 0.3, 4, 0.06),
    }),
    [],
  );
  const cable = useMemo(() => {
    const mk = (dz: number, r: number) =>
      new THREE.TubeGeometry(
        new THREE.CatmullRomCurve3([
          new THREE.Vector3(-0.12, -0.05, 0.17 + dz),
          new THREE.Vector3(-0.28, 0.3, 0.19 + dz),
          new THREE.Vector3(-0.24, 0.7, 0.18 + dz),
          new THREE.Vector3(-0.12, ARM.L1 - 0.02, 0.17 + dz),
        ]),
        48,
        r,
        10,
        false,
      );
    return [mk(0, 0.028), mk(0.05, 0.02), mk(-0.045, 0.016)];
  }, []);
  const pm = (p: Part) => (focus.includes(p) && focusAmt > 0.5 ? focusMat : paint);
  const hl = (j: number) => (highlight.includes(j) ? highlightAmt : 0);

  return (
    <group position={position} rotation={[0, yaw, 0]} scale={scale}>
      {/* base plate & anchors */}
      <mesh geometry={geo.plate} material={darkMat} position={[0, 0.03, 0]} castShadow receiveShadow />
      {[-0.42, 0.42].map((x) =>
        [-0.42, 0.42].map((z) => (
          <group key={`${x}${z}`} position={[x, 0.075, z]}>
            <mesh material={boltMat}>
              <cylinderGeometry args={[0.035, 0.035, 0.03, 6]} />
            </mesh>
            <mesh material={steelMat} position={[0, 0.03, 0]}>
              <cylinderGeometry args={[0.012, 0.012, 0.05, 8]} />
            </mesh>
          </group>
        )),
      )}
      {/* connector box on base */}
      <mesh material={darkMat} position={[-0.42, 0.16, 0]} castShadow>
        <boxGeometry args={[0.12, 0.16, 0.26]} />
      </mesh>
      <mesh material={rubberMat} position={[-0.5, 0.12, 0]} rotation={[0, 0, Math.PI / 2]}>
        <cylinderGeometry args={[0.035, 0.035, 0.08, 16]} />
      </mesh>
      <mesh geometry={geo.base} material={pm("base")} position={[0, 0.06, 0]} castShadow receiveShadow />
      <mesh position={[0.37, 0.2, 0.12]}>
        <sphereGeometry args={[0.022, 12, 12]} />
        <meshBasicMaterial color={led} toneMapped={false} />
      </mesh>
      {/* J1 turret */}
      <group position={[0, 0.3, 0]} rotation={[0, pose.j1, 0]}>
        <RotArrow r={0.52} axis="y" amt={hl(1)} />
        <mesh geometry={geo.turret} material={pm("turret")} position={[0.03, 0.03, 0]} castShadow />
        <mesh geometry={geo.side} material={darkMat} position={[-0.24, 0.24, 0]} castShadow />
        {[0, 1, 2, 3, 4].map((i) => (
          <mesh key={i} material={blackMat} position={[-0.375, 0.13 + i * 0.05, 0]}>
            <boxGeometry args={[0.01, 0.02, 0.3]} />
          </mesh>
        ))}
        <mesh position={[0.29, 0.22, 0.12]} rotation={[0, 0.4, 0]}>
          <planeGeometry args={[0.12, 0.12]} />
          <meshBasicMaterial map={warnTex()} transparent />
        </mesh>
        {/* J2 shoulder */}
        <group position={[ARM.shoulder.x, ARM.shoulder.y - 0.3, 0]} rotation={[0, 0, pose.j2]}>
          <RotArrow r={0.34} axis="z" amt={hl(2)} spin={-pose.j2} />
          <mesh rotation={[Math.PI / 2, 0, 0]} material={pm("upper")} castShadow>
            <cylinderGeometry args={[0.24, 0.24, 0.42, 48]} />
          </mesh>
          <MotorCap r={0.15} len={0.16} z={0.29} mat={focus.includes("motor") && focusAmt > 0.5 ? focusMat : darkMat} />
          <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 0, -0.22]} material={darkMat}>
            <cylinderGeometry args={[0.18, 0.18, 0.03, 40]} />
          </mesh>
          <BoltCircle r={0.2} n={12} z={-0.24} />
          {/* upper arm (cast link) */}
          <mesh geometry={geo.upper} material={pm("upper")} castShadow />
          <mesh position={[0, ARM.L1 * 0.5, 0.155]}>
            <planeGeometry args={[0.2, 0.075]} />
            <meshStandardMaterial map={plateTex("J2 · AXIS")} metalness={0.6} roughness={0.35} />
          </mesh>
          {cable.map((g, i) => (
            <mesh key={i} geometry={g} material={rubberMat} castShadow />
          ))}
          {[0.25, 0.55, 0.85].map((y) => (
            <mesh key={y} material={darkMat} position={[-0.2 + (y > 0.5 ? 0.02 : -0.04), y * ARM.L1 - 0.05, 0.17]}>
              <boxGeometry args={[0.06, 0.04, 0.14]} />
            </mesh>
          ))}
          {/* J3 elbow */}
          <group position={[0, ARM.L1, 0]} rotation={[0, 0, pose.j3]}>
            <RotArrow r={0.28} axis="z" amt={hl(3)} spin={-pose.j3} />
            <mesh geometry={geo.elbowBox} material={pm("fore")} position={[-0.06, 0, 0]} castShadow />
            <mesh rotation={[Math.PI / 2, 0, 0]} material={pm("fore")} castShadow>
              <cylinderGeometry args={[0.19, 0.19, 0.36, 40]} />
            </mesh>
            <MotorCap r={0.12} len={0.12} z={-0.24} />
            <BoltCircle r={0.15} n={10} z={0.19} />
            {/* rear motors */}
            {[-0.07, 0.07].map((z) => (
              <group key={z} position={[-0.38, 0.04, z]}>
                <mesh rotation={[0, 0, Math.PI / 2]} material={darkMat} castShadow>
                  <cylinderGeometry args={[0.06, 0.06, 0.2, 24]} />
                </mesh>
                <mesh rotation={[0, 0, Math.PI / 2]} position={[-0.11, 0, 0]} material={blackMat}>
                  <cylinderGeometry args={[0.045, 0.045, 0.03, 20]} />
                </mesh>
              </group>
            ))}
            {/* J4 forearm roll */}
            <group rotation={[pose.j4, 0, 0]}>
              <RotArrow r={0.2} axis="x" amt={hl(4)} />
              <mesh geometry={geo.fore} material={pm("fore")} rotation={[0, 0, -Math.PI / 2]} position={[0.12, 0, 0]} castShadow />
              <mesh position={[0.5, 0.115, 0]} rotation={[-Math.PI / 2, 0, -Math.PI / 2]}>
                <planeGeometry args={[0.16, 0.06]} />
                <meshStandardMaterial map={plateTex("J4")} metalness={0.6} roughness={0.35} />
              </mesh>
              {/* J5 wrist */}
              <group position={[ARM.L2, 0, 0]} rotation={[0, 0, pose.j5]}>
                <RotArrow r={0.15} axis="z" amt={hl(5)} spin={-pose.j5} />
                <mesh rotation={[Math.PI / 2, 0, 0]} material={pm("wrist")} castShadow>
                  <cylinderGeometry args={[0.095, 0.095, 0.22, 32]} />
                </mesh>
                {[-1, 1].map((s) => (
                  <mesh key={s} rotation={[Math.PI / 2, 0, 0]} position={[0, 0, s * 0.115]} material={darkMat}>
                    <cylinderGeometry args={[0.06, 0.06, 0.02, 24]} />
                  </mesh>
                ))}
                {/* J6 flange */}
                <group position={[0.1, 0, 0]} rotation={[pose.j6, 0, 0]}>
                  <RotArrow r={0.11} axis="x" amt={hl(6)} />
                  <mesh material={steelMat} rotation={[0, 0, Math.PI / 2]} castShadow>
                    <cylinderGeometry args={[0.075, 0.075, 0.04, 32]} />
                  </mesh>
                  <group rotation={[0, Math.PI / 2, 0]} position={[0.021, 0, 0]}>
                    <BoltCircle r={0.05} n={6} z={0} size={0.008} />
                  </group>
                  <Tool kind={tool} grip={grip} focus={focus.includes("tool") && focusAmt > 0.5} />
                  <group position={[ARM.tool, 0, 0]}>{children}</group>
                </group>
              </group>
            </group>
          </group>
        </group>
      </group>
    </group>
  );
};

const Tool: React.FC<{ kind: ArmProps["tool"]; grip: number; focus?: boolean }> = ({ kind, grip, focus }) => {
  if (kind === "none") return null;
  const body = focus ? focusMat : darkMat;
  if (kind === "torch") {
    return (
      <group>
        <mesh material={body} position={[0.08, 0, 0]} rotation={[0, 0, Math.PI / 2]} castShadow>
          <cylinderGeometry args={[0.055, 0.06, 0.12, 24]} />
        </mesh>
        <mesh material={steelMat} position={[0.2, -0.015, 0]} rotation={[0, 0, Math.PI / 2 + 0.25]} castShadow>
          <cylinderGeometry args={[0.02, 0.032, 0.18, 20]} />
        </mesh>
        <mesh material={rubberMat} position={[0.05, 0.08, 0]} rotation={[0, 0, 0.6]}>
          <torusGeometry args={[0.07, 0.014, 8, 20, Math.PI]} />
        </mesh>
      </group>
    );
  }
  const open = 0.07 * (1 - grip) + 0.025;
  return (
    <group>
      <mesh material={body} position={[0.07, 0, 0]} castShadow>
        <boxGeometry args={[0.1, 0.1, 0.2]} />
      </mesh>
      <mesh material={steelMat} position={[0.07, 0.065, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.022, 0.022, 0.16, 16]} />
      </mesh>
      <mesh material={steelMat} position={[0.13, 0, 0]}>
        <boxGeometry args={[0.02, 0.05, 0.22]} />
      </mesh>
      {[-1, 1].map((s) => (
        <group key={s} position={[0.2, 0, s * open]}>
          <mesh material={steelMat} castShadow>
            <boxGeometry args={[0.14, 0.05, 0.02]} />
          </mesh>
          <mesh material={rubberMat} position={[0.04, 0, -s * 0.013]}>
            <boxGeometry args={[0.06, 0.045, 0.008]} />
          </mesh>
        </group>
      ))}
      {kind === "camera" && (
        <group position={[0.06, 0.11, 0]}>
          <mesh material={darkMat}>
            <boxGeometry args={[0.1, 0.06, 0.09]} />
          </mesh>
          <mesh position={[0.055, 0, 0]} rotation={[0, 0, Math.PI / 2]}>
            <cylinderGeometry args={[0.024, 0.024, 0.02, 20]} />
            <meshBasicMaterial color="#38bdf8" toneMapped={false} />
          </mesh>
          <mesh position={[0.058, 0.022, 0.03]}>
            <sphereGeometry args={[0.006, 8, 8]} />
            <meshBasicMaterial color="#ff3355" toneMapped={false} />
          </mesh>
        </group>
      )}
    </group>
  );
};

/** Forward kinematics (matches hierarchy above) */
export const armFK = (pose: ArmPose, position: [number, number, number] = [0, 0, 0], yaw = 0, scale = 1) => {
  const root = new THREE.Object3D();
  root.position.set(...position);
  root.rotation.set(0, yaw, 0);
  root.scale.setScalar(scale);
  const j1 = new THREE.Object3D();
  j1.position.set(0, 0.3, 0);
  j1.rotation.set(0, pose.j1, 0);
  root.add(j1);
  const j2 = new THREE.Object3D();
  j2.position.set(ARM.shoulder.x, ARM.shoulder.y - 0.3, 0);
  j2.rotation.set(0, 0, pose.j2);
  j1.add(j2);
  const j3 = new THREE.Object3D();
  j3.position.set(0, ARM.L1, 0);
  j3.rotation.set(0, 0, pose.j3);
  j2.add(j3);
  const j4 = new THREE.Object3D();
  j4.rotation.set(pose.j4, 0, 0);
  j3.add(j4);
  const j5 = new THREE.Object3D();
  j5.position.set(ARM.L2, 0, 0);
  j5.rotation.set(0, 0, pose.j5);
  j4.add(j5);
  const j6 = new THREE.Object3D();
  j6.position.set(0.1, 0, 0);
  j6.rotation.set(pose.j6, 0, 0);
  j5.add(j6);
  const tip = new THREE.Object3D();
  tip.position.set(ARM.tool, 0, 0);
  j6.add(tip);
  const motor = new THREE.Object3D();
  motor.position.set(0, 0, 0.33);
  j2.add(motor);
  const upperMid = new THREE.Object3D();
  upperMid.position.set(0, ARM.L1 / 2, 0);
  j2.add(upperMid);
  root.updateMatrixWorld(true);
  const w = (o: THREE.Object3D) => {
    const v = new THREE.Vector3();
    o.getWorldPosition(v);
    return [v.x, v.y, v.z] as [number, number, number];
  };
  return { base: w(root), j1: w(j1), j2: w(j2), j3: w(j3), j4: w(j4), j5: w(j5), j6: w(j6), tip: w(tip), motor: w(motor), upperMid: w(upperMid) };
};

export const lerpPose = (a: ArmPose, b: ArmPose, t: number): ArmPose => ({
  j1: a.j1 + (b.j1 - a.j1) * t,
  j2: a.j2 + (b.j2 - a.j2) * t,
  j3: a.j3 + (b.j3 - a.j3) * t,
  j4: a.j4 + (b.j4 - a.j4) * t,
  j5: a.j5 + (b.j5 - a.j5) * t,
  j6: a.j6 + (b.j6 - a.j6) * t,
});

export const cyclePose = (poses: ArmPose[], t: number, period: number, offset = 0): ArmPose => {
  const n = poses.length;
  const u = ((((t + offset) / period) % 1) + 1) % 1;
  const seg = u * n;
  const i = Math.floor(seg);
  let k = seg - i;
  k = k * k * (3 - 2 * k);
  return lerpPose(poses[i % n], poses[(i + 1) % n], k);
};

import React, { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill } from "remotion";
import { Stage } from "../three/Stage";
import { CameraRig } from "../three/Env";
import { Cable, MarineSnow, Rays, Rocks, Sand, SeabedEnv, Silt, cableZ, seabedH } from "../three/Seabed";
import { Grapnel } from "../three/Gear";
import { Person } from "../three/Creatures";
import { CableShip, Foam, SeaSky } from "../three/Ocean";
import { canvasTex, fbm } from "../three/texload";
import { ip, rand } from "../theme";
import { BigNum, DataTag, Label } from "../ui/Kit";
import { CamT, Layer, V3, camPath, lerp, proj, useT, win } from "./common";
import { BRIGHT } from "./Mid";

/** world-space rope/cable as a tube through points */
const Line3: React.FC<{ pts: V3[]; r: number; color: string; k?: string }> = ({ pts, r, color, k = "" }) => {
  const geo = useMemo(
    () => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p))), 80, r, 10, false),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [k, r],
  );
  return (
    <mesh geometry={geo} castShadow>
      <meshStandardMaterial color={color} roughness={0.8} />
    </mesh>
  );
};

/* ======================= 15. GRAPNEL ======================= */
const GA = 1.15; // grapnel pitch: shank forward (+z) and slightly up
export const GrapnelShot: React.FC = () => {
  const t = useT(); // 0..4.15
  // part 1: ship aerial
  const scam = camPath(t, [
    { t: 0, pos: [250, 62, 135], look: [42, 6, 0], fov: 32 },
    { t: 1.45, pos: [238, 56, 126], look: [46, 6, 0], fov: 32 },
  ]);
  const bridge = proj([33, 17, 0], scam);
  const entry = proj([77, 0.5, 0], scam);
  // part 2: underwater drag + hook + lift
  const u = t - 1.45;
  const z0 = cableZ(0);
  const zG = Math.min(z0 + 0.08, lerp(z0 - 3.4, z0 + 0.08, ip(u, [0, 1.25], [0, 1], (x) => x)));
  const rise = ip(u, [1.35, 2.7], [0, 1]);
  const yG = seabedH(0, zG) - 0.02 + rise * 1.25;
  const lift = (x: number): [number, number] => [0.12 * rise * Math.exp(-Math.pow(x / 3, 2)), rise * 1.28 * Math.exp(-Math.pow(x / 2.6, 2))];
  const ring: V3 = [0, yG + 1.0 * Math.cos(GA), zG + 1.0 * Math.sin(GA)];
  const ucam = camPath(u, [
    { t: 0, pos: [-6.4, 1.4, z0 - 0.6], look: [0, 0.45, z0 - 1.0], fov: 46 },
    { t: 1.3, pos: [-6.0, 1.5, z0 - 0.3], look: [0, 0.6, z0 - 0.2], fov: 46 },
    { t: 2.7, pos: [-5.6, 2.2, z0 + 0.1], look: [0, 1.25, z0 + 0.1], fov: 46 },
  ]);
  const gp = proj([0, yG + 0.4, zG + 0.2], ucam);
  const cp = proj([1.2, lift(1.2)[1] + 0.05, z0], ucam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Layer o={win(t, -1, 1.45, 0.08)}>
        <Stage bloom={0.15} threshold={0.9}>
          <SeaSky t={t + 10} sunElev={24} sunAz={62} exposure={0.5} />
          <CameraRig position={scam.pos} lookAt={scam.look} fov={scam.fov} />
          <CableShip roll={Math.sin(t * 0.9) * 0.01} />
          <Line3 pts={[[71, 10.5, 0], [75, 5, 0], [78, -2, 0], [80, -12, 0]]} r={0.35} color="#d8c58e" />
          <Foam position={[0, 0.05, 0]} length={160} width={34} opacity={0.35} />
        </Stage>
        <DataTag text="KAPAL KHUSUS · PERBAIKAN KABEL" at={0.05} />
        <Label text="KAPAL PERBAIKAN KABEL" at={0.15} x={bridge.x - 40} y={bridge.y - 220} to={bridge} tone="dark" />
        <Label text="TALI PENGAIT" at={0.55} x={entry.x - 60} y={entry.y + 220} to={entry} tone="orange" />
      </Layer>
      <Layer o={win(t, 1.45, 99, 0.08)}>
        <Stage bloom={0.2} threshold={0.85}>
          <SeabedEnv fog={0.06} exposure={1.2} palette={BRIGHT} />
          <CameraRig position={ucam.pos} lookAt={ucam.look} fov={ucam.fov} />
          <Sand t={t + 200} cx={0} cz={0} caus={1} color="#cfc6a8" />
          <Rocks t={t} seed={7} n={45} area={[-25, 30, -30, 6]} avoidZ={[-4, 1.5]} />
          <Cable t={t + 200} lift={lift} liftKey={rise.toFixed(3)} />
          <Grapnel position={[0, yG, zG]} rotation={[GA, 0, 0]} scale={0.8} />
          <Line3 pts={[ring, [0, ring[1] + 1.5, ring[2] + 2.0], [0, ring[1] + 5, ring[2] + 6], [0, ring[1] + 12, ring[2] + 12]]} r={0.03} color="#c9b37a" k={`${yG.toFixed(3)}_${zG.toFixed(3)}`} />
          <Silt t={u} at={[0, seabedH(0, zG - 0.5), zG - 0.5]} k={u < 1.4 ? 0.9 : 0.4} seed={5} />
          <MarineSnow t={t} center={ucam.pos} />
          <Rays t={t} center={[0, 0, z0 - 6]} opacity={0.24} />
        </Stage>
        <Label text="PENGAIT (GRAPNEL)" at={1.6} out={3.0} x={gp.x + 40} y={gp.y - 290} to={gp} tone="orange" />
        <Label text="KABEL DIANGKAT" at={3.05} x={cp.x + 60} y={cp.y - 230} to={cp} tone="green" />
      </Layer>
    </AbsoluteFill>
  );
};

/* ======================= 16. SPLICE ON DECK ======================= */
const deckTex = () =>
  canvasTex("deckplate", 1024, 1024, (ctx, w, h) => {
    const img = ctx.createImageData(w, h);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        const n = (fbm(x / 60, y / 60, 3) - 0.5) * 30 + (rand(x * 1.7 + y * 9.1) - 0.5) * 10;
        const rust = Math.max(0, fbm(x / 25 + 9, y / 25, 3) - 0.62) * 300;
        img.data[i] = 118 + n + rust * 0.5;
        img.data[i + 1] = 124 + n + rust * 0.2;
        img.data[i + 2] = 122 + n - rust * 0.2;
        img.data[i + 3] = 255;
      }
    ctx.putImageData(img, 0, 0);
    ctx.strokeStyle = "rgba(60,64,64,0.8)";
    ctx.lineWidth = 3;
    for (let k = 0; k <= 4; k++) {
      ctx.beginPath();
      ctx.moveTo(0, (k * h) / 4);
      ctx.lineTo(w, (k * h) / 4);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo((k * w) / 4, 0);
      ctx.lineTo((k * w) / 4, h);
      ctx.stroke();
    }
    ctx.fillStyle = "rgba(240,200,40,0.9)";
    ctx.fillRect(0, h * 0.86, w, 18);
  });

const DY = 8; // deck height above water
const DeckSet: React.FC<{ t: number }> = ({ t }) => {
  const mats = useMemo(() => {
    const d = deckTex().clone();
    d.needsUpdate = true;
    d.wrapS = d.wrapT = THREE.RepeatWrapping;
    d.repeat.set(4, 2.4);
    return {
      deck: new THREE.MeshStandardMaterial({ map: d, roughness: 0.75, metalness: 0.2 }),
      hull: new THREE.MeshStandardMaterial({ color: "#e9ecee", roughness: 0.6 }),
      rail: new THREE.MeshStandardMaterial({ color: "#f2f2ee", roughness: 0.5 }),
      table: new THREE.MeshStandardMaterial({ color: "#3a6e9a", roughness: 0.6 }),
      top: new THREE.MeshStandardMaterial({ color: "#c8ccce", roughness: 0.4, metalness: 0.5 }),
      joint: new THREE.MeshStandardMaterial({ color: "#c2c6c9", roughness: 0.25, metalness: 0.9 }),
      cable: new THREE.MeshStandardMaterial({ color: "#151617", roughness: 0.55 }),
      orange: new THREE.MeshStandardMaterial({ color: "#e66a1f", roughness: 0.5 }),
    };
  }, []);
  return (
    <group>
      {/* hull slab + deck */}
      <mesh position={[0, DY - 5.5, 0]} material={mats.hull}>
        <boxGeometry args={[40, 11, 22]} />
      </mesh>
      <mesh position={[0, DY + 0.01, 0]} rotation={[-Math.PI / 2, 0, 0]} material={mats.deck} receiveShadow>
        <planeGeometry args={[40, 22]} />
      </mesh>
      {/* railings on the sea side (z = -11) and the stern (x = -20) */}
      {[0.55, 1.1].map((h) => (
        <React.Fragment key={h}>
          <mesh position={[0, DY + h, -10.9]} rotation={[0, 0, Math.PI / 2]} material={mats.rail}>
            <cylinderGeometry args={[0.035, 0.035, 40, 8]} />
          </mesh>
          <mesh position={[-19.9, DY + h, 0]} rotation={[Math.PI / 2, 0, 0]} material={mats.rail}>
            <cylinderGeometry args={[0.035, 0.035, 22, 8]} />
          </mesh>
        </React.Fragment>
      ))}
      {Array.from({ length: 21 }).map((_, i) => (
        <mesh key={i} position={[-20 + i * 2, DY + 0.55, -10.9]} material={mats.rail}>
          <cylinderGeometry args={[0.03, 0.03, 1.1, 6]} />
        </mesh>
      ))}
      {/* jointing bench */}
      <mesh position={[0, DY + 0.42, 0]} material={mats.table} castShadow receiveShadow>
        <boxGeometry args={[3.4, 0.84, 1.1]} />
      </mesh>
      <mesh position={[0, DY + 0.86, 0]} material={mats.top} castShadow receiveShadow>
        <boxGeometry args={[3.5, 0.05, 1.2]} />
      </mesh>
      {/* joint housing + both cable ends */}
      <mesh position={[0, DY + 1.0, 0]} rotation={[0, 0, Math.PI / 2]} material={mats.joint} castShadow>
        <cylinderGeometry args={[0.11, 0.11, 0.9, 28]} />
      </mesh>
      {[-1, 1].map((s) => (
        <React.Fragment key={s}>
          <mesh position={[s * 0.5, DY + 1.0, 0]} rotation={[0, 0, Math.PI / 2]} material={mats.joint}>
            <cylinderGeometry args={[0.08, 0.11, 0.12, 24]} />
          </mesh>
          <Line3
            pts={[
              [s * 0.55, DY + 1.0, 0],
              [s * 1.4, DY + 0.99, 0],
              [s * 2.2, DY + 0.6, 0.3],
              [s * 3.2, DY + 0.05, 1.2],
              [s * 6, DY + 0.05, 3.5],
            ]}
            r={0.04}
            color="#141516"
          />
        </React.Fragment>
      ))}
      {/* toolbox + coil */}
      <mesh position={[1.1, DY + 0.98, 0.35]} material={mats.orange} castShadow>
        <boxGeometry args={[0.45, 0.2, 0.25]} />
      </mesh>
      <mesh position={[-6, DY + 0.35, 4]} rotation={[-Math.PI / 2, 0, 0]} material={mats.cable} castShadow>
        <torusGeometry args={[1.4, 0.25, 12, 40]} />
      </mesh>
      {/* workers */}
      <Person position={[-0.45, DY + 0.9, -0.85]} rotation={[0.35, 0.2, 0]} vest suit="#1f3f7a" helmet="#f4f4f0" armReach={0.9} kneeBend={0.2} />
      <Person position={[0.55, DY + 0.9, -0.85]} rotation={[0.3, -0.15, 0]} vest suit="#e8742a" helmet="#f2c21b" skin="#a8714f" armReach={0.85} armSwing={Math.sin(t * 3) * 0.08} kneeBend={0.2} />
    </group>
  );
};

export const SpliceShot: React.FC = () => {
  const t = useT(); // 0..3.3
  const cam = camPath(t, [
    { t: 0, pos: [1.6, DY + 3.9, 4.4], look: [0, DY + 0.8, -0.2], fov: 40 },
    { t: 1.75, pos: [1.1, DY + 3.3, 3.7], look: [0, DY + 0.85, -0.2], fov: 40 },
  ]);
  const jp = proj([0, DY + 1.02, 0], cam);
  // part 2: stern view, cable going back into the sea over the A-frame
  const acam = camPath(t - 1.75, [
    { t: 0, pos: [-150, 34, 70], look: [-62, 10, 0], fov: 36 },
    { t: 1.55, pos: [-142, 30, 64], look: [-62, 8, 0], fov: 36 },
  ]);
  const drop = ip(t, [1.75, 3.3], [0, 1], (x) => x);
  const jy = lerp(19.5, -4, drop);
  const jw = proj([-71.5, Math.max(jy, 0.5), 0], acam);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Layer o={win(t, -1, 1.75, 0.08)}>
        <Stage bloom={0.12} threshold={0.9}>
          <SeaSky t={t + 30} sunElev={32} sunAz={20} exposure={0.42} />
          <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
          <DeckSet t={t} />
        </Stage>
        <DataTag text="DISAMBUNG DI ATAS KAPAL" at={0.05} />
        <Label text="SAMBUNGAN (JOINT)" at={0.3} x={jp.x + 60} y={jp.y + 300} to={jp} tone="blue" />
      </Layer>
      <Layer o={win(t, 1.75, 99, 0.08)}>
        <Stage bloom={0.15} threshold={0.9}>
          <SeaSky t={t + 30} sunElev={26} sunAz={300} exposure={0.48} />
          <CameraRig position={acam.pos} lookAt={acam.look} fov={acam.fov} />
          <CableShip roll={Math.sin(t * 0.9) * 0.01} />
          <Line3 pts={[[-40, 9.2, 0], [-60, 10, 0], [-68.6, 21.9, 0], [-71.5, jy + 0.5, 0], [-72.5, -14, 0]]} r={0.3} color="#151617" k={jy.toFixed(2)} />
          {jy > -1.5 ? (
            <mesh position={[-71.5, jy, 0]}>
              <cylinderGeometry args={[0.7, 0.7, 2.6, 20]} />
              <meshStandardMaterial color="#c2c6c9" roughness={0.25} metalness={0.9} />
            </mesh>
          ) : null}
          <Foam position={[0, 0.05, 0]} length={160} width={34} opacity={0.35} />
        </Stage>
        <Label text="DITURUNKAN LAGI KE LAUT" at={1.95} x={jw.x + 80} y={jw.y + 260} to={jw} tone="green" />
      </Layer>
    </AbsoluteFill>
  );
};

/* ======================= 17. WEEKS ======================= */
export const WeeksShot: React.FC = () => {
  const t = useT(); // 0..3.95
  const k = ip(t, [0, 3.95], [0, 1], (x) => x);
  const cam: CamT = { pos: [lerp(-120, -150, k), lerp(26, 22, k), lerp(-210, -230, k)], look: [0, 10, 0], fov: 36 };
  const sunElev = lerp(14, 2.5, k);
  const day = Math.min(14, 1 + Math.floor(ip(t, [0.6, 3.6], [0, 13], (x) => x)));
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Stage bloom={0.25} threshold={0.8}>
        <SeaSky t={t + 60} sunElev={sunElev} sunAz={250} exposure={0.48} />
        <CameraRig position={cam.pos} lookAt={cam.look} fov={cam.fov} />
        <CableShip roll={Math.sin(t * 0.8) * 0.012} yaw={0.4} />
      </Stage>
      <DataTag text="TERGANTUNG CUACA & JARAK KAPAL" at={0.1} />
      <BigNum at={0.35} num="berminggu-minggu" sub="UNTUK SATU PERBAIKAN" top={470} size={104} />
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 1290,
          textAlign: "center",
          opacity: ip(t, [0.6, 0.85], [0, 1]),
        }}
      >
        <span style={{ background: "rgba(22,30,27,0.75)", color: "white", fontFamily: "JetBrains Mono", fontWeight: 800, fontSize: 40, padding: "10px 26px", borderRadius: 12 }}>
          HARI KE-{day}
        </span>
      </div>
    </AbsoluteFill>
  );
};

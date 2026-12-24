import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Cam, CameraRig, Stage, lerp, rnd, smooth, useT } from "../core";
import { javanese } from "../../theme";

/* ------------------------------------------------------------------ Latin -> Javanese script (simple, for the oath text) */
const CONS: Record<string, string> = { k: "ꦏ", g: "ꦒ", ng: "ꦔ", c: "ꦕ", j: "ꦗ", ny: "ꦚ", t: "ꦠ", d: "ꦢ", n: "ꦤ", p: "ꦥ", b: "ꦧ", m: "ꦩ", y: "ꦪ", r: "ꦫ", l: "ꦭ", w: "ꦮ", s: "ꦱ", h: "ꦲ" };
const VOW: Record<string, string> = { a: "", i: "ꦶ", u: "ꦸ", e: "ꦺ", "ê": "ꦼ", o: "ꦺꦴ" };
const FINAL: Record<string, string> = { ng: "ꦁ", r: "ꦂ", h: "ꦃ" };
const PANGKON = "꧀";
/** returns a list of syllable clusters (safe line-break points) */
export const toJavanese = (text: string): string[] => {
  const out: string[] = [];
  for (const tok of text.toLowerCase().match(/[a-zê]+|[,.]/g) ?? []) {
    if (tok === ",") {
      out.push("꧈");
      continue;
    }
    if (tok === ".") {
      out.push("꧉");
      continue;
    }
    const parts = tok.match(/ng|ny|[bcdghjklmnprstwy]|[aeiouê]/g) ?? [];
    let i = 0;
    let syl = "";
    while (i < parts.length) {
      const p = parts[i];
      if (p in VOW) {
        syl += "ꦲ" + VOW[p];
        out.push(syl);
        syl = "";
        i++;
        continue;
      }
      const nx = parts[i + 1];
      if (nx !== undefined && nx in VOW) {
        const v = VOW[nx];
        syl += nx === "o" ? CONS[p] + "ꦺꦴ" : CONS[p] + v;
        out.push(syl);
        syl = "";
        i += 2;
      } else {
        // closed syllable: attach the final consonant to the previous cluster
        const f = FINAL[p] ?? CONS[p] + PANGKON;
        if (out.length) out[out.length - 1] += f;
        else out.push(f);
        i++;
      }
    }
  }
  return out;
};

export const OATH_LATIN =
  "lamun huwus kalah nusantara isun amukti palapa, lamun kalah ring gurun, ring seran, tanjung pura, ring haru, ring pahang, dompo, ring bali, sunda, palêmbang, tumasik, samana isun amukti palapa.";

/* ------------------------------------------------------------------ textures */
const canvasTex = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 16;
  return t;
};

/** one lontar leaf: fibres, darkened edges, string hole, incised + blackened script */
const leafTex = (seed: number, offset: number) =>
  canvasTex(4096, 352, (g) => {
    const W = 4096, H = 352;
    g.fillStyle = "#bfa676";
    g.fillRect(0, 0, W, H);
    // lengthwise fibres
    for (let i = 0; i < 1600; i++) {
      const y = rnd(seed + i * 1.3) * H;
      const v = rnd(seed + i * 2.7);
      g.fillStyle = v > 0.5 ? `rgba(226,196,138,${0.10 + 0.12 * v})` : `rgba(120,88,44,${0.08 + 0.12 * v})`;
      g.fillRect(rnd(seed + i * 3.1) * W - 200, y, 300 + rnd(seed + i * 4.3) * 1600, 1 + rnd(seed + i * 5.9) * 2);
    }
    // stains
    for (let i = 0; i < 40; i++) {
      const gr = g.createRadialGradient(0, 0, 0, 0, 0, 1);
      gr.addColorStop(0, "rgba(96,64,28,0.20)");
      gr.addColorStop(1, "rgba(96,64,28,0)");
      g.save();
      g.translate(rnd(seed + i * 7.7) * W, rnd(seed + i * 8.3) * H);
      g.scale(60 + rnd(seed + i) * 220, 20 + rnd(seed + i * 2) * 60);
      g.fillStyle = gr;
      g.fillRect(-1, -1, 2, 2);
      g.restore();
    }
    // darker edges
    const e = g.createLinearGradient(0, 0, 0, H);
    e.addColorStop(0, "rgba(70,46,18,0.55)");
    e.addColorStop(0.06, "rgba(70,46,18,0)");
    e.addColorStop(0.94, "rgba(70,46,18,0)");
    e.addColorStop(1, "rgba(70,46,18,0.55)");
    g.fillStyle = e;
    g.fillRect(0, 0, W, H);
    // script: 4 lines, wrapped at syllable boundaries, starting at a different syllable per leaf
    const syl = toJavanese(OATH_LATIN);
    const n = syl.length;
    g.font = `700 40px "${javanese}"`;
    g.fillStyle = "#24160b";
    g.textBaseline = "middle";
    let k = offset;
    const margin = 170, hole = [W / 2 - 70, W / 2 + 70];
    for (let line = 0; line < 4; line++) {
      const y = 66 + line * 74;
      let x = margin;
      for (;;) {
        if (x > hole[0] - 40 && x < hole[1]) x = hole[1] + 10;
        const sy = syl[k % n];
        const w = g.measureText(sy).width;
        if (x + w > W - margin) break;
        g.fillText(sy, x, y + (rnd(seed + k) - 0.5) * 2);
        x += w;
        k++;
      }
    }
    // string hole
    g.fillStyle = "#1a120a";
    g.beginPath();
    g.arc(W / 2, H / 2, 16, 0, Math.PI * 2);
    g.fill();
  });

const woodTex = () =>
  canvasTex(2048, 2048, (g) => {
    g.fillStyle = "#3a2314";
    g.fillRect(0, 0, 2048, 2048);
    for (let i = 0; i < 2600; i++) {
      const y = rnd(i * 1.7) * 2048;
      const v = rnd(i * 2.9);
      g.strokeStyle = v > 0.5 ? `rgba(92,58,32,${0.15 + 0.2 * v})` : `rgba(22,12,6,${0.15 + 0.25 * v})`;
      g.lineWidth = 1 + rnd(i * 3.3) * 3;
      g.beginPath();
      g.moveTo(0, y);
      for (let x = 0; x <= 2048; x += 128) g.lineTo(x, y + 14 * Math.sin(x / 300 + i) + 6 * Math.sin(x / 70 + i * 2));
      g.stroke();
    }
    g.fillStyle = "rgba(10,6,3,0.7)";
    for (const y of [700, 1400]) g.fillRect(0, y, 2048, 5);
  });

/** slightly curled strip geometry (length along x, width along z) */
const leafGeo = (L: number, Wd: number, seed: number) => {
  const g = new THREE.PlaneGeometry(L, Wd, 160, 8);
  g.rotateX(-Math.PI / 2);
  const p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i);
    const curl = 0.0016 * Math.pow((2 * z) / Wd, 2) + 0.0012 * Math.sin((x / L) * Math.PI * 2 + seed) + 0.0008 * Math.pow((2 * x) / L, 4);
    p.setY(i, curl);
  }
  g.computeVertexNormals();
  return g;
};

const Key: React.FC = () => {
  const ref = useRef<THREE.DirectionalLight>(null);
  const { scene } = useThree();
  useLayoutEffect(() => {
    const l = ref.current!;
    l.position.set(-0.55, 0.42, -0.25);
    l.target.position.set(0, 0, 0);
    scene.add(l.target);
    Object.assign(l.shadow.camera, { left: -0.35, right: 0.35, top: 0.35, bottom: -0.35, near: 0.05, far: 3 });
    l.shadow.mapSize.set(4096, 4096);
    l.shadow.bias = -0.00005;
    l.shadow.normalBias = 0.0004;
    l.shadow.camera.updateProjectionMatrix();
  });
  return <directionalLight ref={ref} intensity={2.3} color="#ffe2bd" castShadow />;
};

const L = 0.42, WD = 0.036;
const LEAVES = [
  { z: -0.088, r: -0.012, off: 30 },
  { z: -0.046, r: 0.006, off: 52 },
  { z: -0.004, r: -0.004, off: 0 },
  { z: 0.039, r: 0.01, off: 74 },
  { z: 0.081, r: -0.008, off: 15 },
];
export const oathCam = (t: number): Cam => {
  const k = smooth(t / 8.3);
  return { pos: [lerp(-0.12, 0.07, k), lerp(0.36, 0.32, k), lerp(0.2, 0.17, k)], look: [lerp(-0.09, 0.08, k), 0, lerp(-0.01, -0.02, k)], fov: 36 };
};
export const Oath: React.FC = () => {
  const t = useT();
  return (
    <Stage exposure={1}>
      <CameraRig cam={oathCam(t)} near={0.01} far={10} />
      <color attach="background" args={["#120b06"]} />
      <OathInner />
    </Stage>
  );
};
const OathInner: React.FC = () => {
  const m = useMemo(() => {
    const leaves = LEAVES.map((l, i) => ({ geo: leafGeo(L, WD, i * 1.7), mat: new THREE.MeshStandardMaterial({ map: leafTex(i * 101 + 7, l.off), roughness: 0.62, metalness: 0, side: THREE.DoubleSide }) }));
    const wood = new THREE.MeshStandardMaterial({ map: woodTex(), roughness: 0.55 });
    const board = new THREE.MeshStandardMaterial({ color: "#5a3a1e", roughness: 0.5 });
    const cord = new THREE.MeshStandardMaterial({ color: "#6b2a1c", roughness: 0.8 });
    return { leaves, wood, board, cord };
  }, []);
  return (
    <>
      <Key />
      <hemisphereLight args={["#ffd9a8", "#1a0f08", 0.25]} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.002, 0]} material={m.wood} receiveShadow>
        <planeGeometry args={[1.6, 1.6]} />
      </mesh>
      {LEAVES.map((l, i) => (
        <group key={i} position={[0, 0.0015 + i * 0.0002, l.z]} rotation={[0, l.r, 0]}>
          <mesh geometry={m.leaves[i].geo} material={m.leaves[i].mat} castShadow receiveShadow />
        </group>
      ))}
      {/* wooden cover board (kropak) and the binding cord, at the far side */}
      <mesh position={[0, 0.008, -0.15]} material={m.board} castShadow receiveShadow>
        <boxGeometry args={[L + 0.02, 0.012, WD + 0.008]} />
      </mesh>
      <mesh position={[0, 0.003, 0.16]} rotation={[Math.PI / 2, 0, 0.4]} material={m.cord} castShadow>
        <torusGeometry args={[0.018, 0.0022, 8, 40]} />
      </mesh>
    </>
  );
};

import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { canvasTex, fbm } from "./texload";
import { rand } from "../theme";

/* ---------- image-based lighting from a neutral room (per GL context) ---------- */
const pmremCache = new WeakMap<THREE.WebGLRenderer, THREE.Texture>();
export const useRoomPmrem = () => {
  const { gl } = useThree();
  return useMemo(() => {
    const c = pmremCache.get(gl);
    if (c) return c;
    const pm = new THREE.PMREMGenerator(gl);
    const tex = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    pm.dispose();
    pmremCache.set(gl, tex);
    return tex;
  }, [gl]);
};

/** bright studio / interior setup */
export const RoomEnv: React.FC<{ bg?: string | null; exposure?: number; env?: number; fog?: [string, number, number] }> = ({ bg = "#dcd8cf", exposure = 1.0, env = 0.8, fog }) => {
  const { gl, scene } = useThree();
  const pm = useRoomPmrem();
  useLayoutEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = exposure;
    gl.shadowMap.enabled = true;
    gl.shadowMap.type = THREE.PCFSoftShadowMap;
    scene.environment = pm;
    scene.environmentIntensity = env;
    scene.background = bg ? new THREE.Color(bg) : null;
    scene.fog = fog ? new THREE.Fog(fog[0], fog[1], fog[2]) : null;
  }, [gl, scene, pm, bg, exposure, env, fog]);
  return null;
};

/* ---------- desk ---------- */
const woodTex = () =>
  canvasTex("wood", 2048, 1024, (ctx, w, h) => {
    const img = ctx.createImageData(w, h);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        const n = fbm(x / 420, y / 9, 4);
        const ring = 0.5 + 0.5 * Math.sin((y / 7 + n * 9) * 1.0);
        const fine = fbm(x / 30, y / 2.2, 2);
        const plank = Math.floor(y / 256) % 2 ? 0.94 : 1.0;
        const k = (0.72 + 0.18 * ring + 0.16 * (fine - 0.5)) * plank;
        img.data[i] = 168 * k;
        img.data[i + 1] = 118 * k;
        img.data[i + 2] = 78 * k;
        img.data[i + 3] = 255;
      }
    ctx.putImageData(img, 0, 0);
    ctx.fillStyle = "rgba(40,25,15,0.55)";
    for (let p = 1; p < 4; p++) ctx.fillRect(0, p * 256 - 1, w, 2);
  });

export const Desk: React.FC<{ size?: number }> = ({ size = 260 }) => {
  const mat = useMemo(() => {
    const t = woodTex().clone();
    t.needsUpdate = true;
    t.repeat.set(size / 120, size / 60);
    return new THREE.MeshStandardMaterial({ map: t, roughness: 0.48, metalness: 0 });
  }, [size]);
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0.12]} material={mat} receiveShadow>
      <planeGeometry args={[size, size]} />
    </mesh>
  );
};

/* ---------- a ceramic mug + notebook to sell the scale ---------- */
export const Mug: React.FC<{ position: [number, number, number] }> = ({ position }) => {
  const geo = useMemo(() => {
    const pts: THREE.Vector2[] = [];
    pts.push(new THREE.Vector2(0, 0));
    pts.push(new THREE.Vector2(3.6, 0));
    pts.push(new THREE.Vector2(3.9, 0.4));
    pts.push(new THREE.Vector2(4.1, 9.2));
    pts.push(new THREE.Vector2(3.75, 9.4));
    pts.push(new THREE.Vector2(3.6, 1.0));
    pts.push(new THREE.Vector2(0, 0.9));
    return new THREE.LatheGeometry(pts, 64);
  }, []);
  return (
    <group position={position}>
      <mesh geometry={geo} castShadow receiveShadow>
        <meshStandardMaterial color="#f1efe8" roughness={0.25} />
      </mesh>
      <mesh position={[0, 8.6, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[3.62, 48]} />
        <meshStandardMaterial color="#3a2414" roughness={0.15} />
      </mesh>
      <mesh position={[4.6, 5, 0]} rotation={[0, 0, Math.PI / 2]} castShadow>
        <torusGeometry args={[2.0, 0.42, 16, 32, Math.PI]} />
        <meshStandardMaterial color="#f1efe8" roughness={0.25} />
      </mesh>
    </group>
  );
};

export const Notebook: React.FC<{ position: [number, number, number]; rot?: number }> = ({ position, rot = 0 }) => (
  <group position={position} rotation={[0, rot, 0]}>
    <mesh position={[0, 0.6, 0]} castShadow receiveShadow>
      <boxGeometry args={[15, 1.2, 21]} />
      <meshStandardMaterial color="#2f5d4a" roughness={0.7} />
    </mesh>
    <mesh position={[0.25, 0.6, 0]}>
      <boxGeometry args={[14.8, 1.0, 20.6]} />
      <meshStandardMaterial color="#efeadd" roughness={0.9} />
    </mesh>
    <mesh position={[-2, 1.6, 4]} rotation={[0, 0, Math.PI / 2]} castShadow>
      <cylinderGeometry args={[0.4, 0.4, 14, 16]} />
      <meshStandardMaterial color="#1d1f22" roughness={0.3} metalness={0.4} />
    </mesh>
  </group>
);

/* ---------- smartphone with live screen ---------- */
const PW = 7.15;
const PH = 14.7;
const PD = 0.62;
const rr = (w: number, h: number, r: number) => {
  const s = new THREE.Shape();
  const x = -w / 2;
  const y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y);
  s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r);
  s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h);
  s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r);
  s.quadraticCurveTo(x, y, x + r, y);
  return s;
};
const uvNormalise = (g: THREE.BufferGeometry, w: number, h: number) => {
  const p = g.attributes.position;
  const uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    uv[i * 2] = (p.getX(i) + w / 2) / w;
    uv[i * 2 + 1] = (p.getY(i) + h / 2) / h;
  }
  g.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  return g;
};

/** draws a short-video app frame; scroll 0..1 moves to the next post */
const drawFeed = (ctx0: CanvasRenderingContext2D, W: number, H: number, t: number, scroll: number, progress: number) => {
  const k = W / 600;
  ctx0.setTransform(k, 0, 0, k, 0, 0);
  const ctx = ctx0;
  const w = 600;
  const h = H / k;
  const post = (oy: number, kind: number) => {
    ctx.save();
    ctx.translate(0, oy);
    if (kind === 0) {
      // sea at golden hour
      const sky = ctx.createLinearGradient(0, 0, 0, h * 0.52);
      sky.addColorStop(0, "#7cc4e8");
      sky.addColorStop(1, "#f6e3c4");
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, w, h * 0.52);
      const sea = ctx.createLinearGradient(0, h * 0.52, 0, h);
      sea.addColorStop(0, "#2d7fb0");
      sea.addColorStop(1, "#0b3557");
      ctx.fillStyle = sea;
      ctx.fillRect(0, h * 0.52, w, h * 0.48);
      const sun = ctx.createRadialGradient(w * 0.62, h * 0.47, 0, w * 0.62, h * 0.47, 110);
      sun.addColorStop(0, "rgba(255,250,230,1)");
      sun.addColorStop(1, "rgba(255,240,200,0)");
      ctx.fillStyle = sun;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 46; i++) {
        const y = h * 0.53 + Math.pow(i / 46, 1.6) * h * 0.47;
        const a = 0.12 + 0.25 * (1 - i / 46);
        ctx.strokeStyle = `rgba(235,248,255,${a})`;
        ctx.lineWidth = 1 + (i / 46) * 4;
        ctx.beginPath();
        for (let x = -10; x <= w + 10; x += 12) ctx.lineTo(x, y + Math.sin(x * 0.03 + t * 2.2 + i * 1.3) * (2 + i * 0.25));
        ctx.stroke();
      }
      ctx.fillStyle = "rgba(255,245,215,0.55)";
      for (let i = 0; i < 26; i++) ctx.fillRect(w * 0.62 - 50 + rand(i) * 100 + Math.sin(t * 3 + i) * 8, h * 0.55 + i * 9, 26 + rand(i + 3) * 40, 3);
    } else {
      // underwater cable
      const g = ctx.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, "#3fa8c4");
      g.addColorStop(0.6, "#14607a");
      g.addColorStop(1, "#c9b98e");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 7; i++) {
        ctx.fillStyle = "rgba(255,255,255,0.07)";
        ctx.beginPath();
        const x = (i / 7) * w + Math.sin(t + i) * 20;
        ctx.moveTo(x, 0);
        ctx.lineTo(x + 50, 0);
        ctx.lineTo(x + 160, h * 0.8);
        ctx.lineTo(x + 60, h * 0.8);
        ctx.fill();
      }
      ctx.strokeStyle = "#16181a";
      ctx.lineWidth = 16;
      ctx.beginPath();
      ctx.moveTo(-10, h * 0.86);
      ctx.bezierCurveTo(w * 0.3, h * 0.8, w * 0.6, h * 0.88, w + 10, h * 0.79);
      ctx.stroke();
    }
    // UI overlay
    ctx.fillStyle = "rgba(0,0,0,0.25)";
    ctx.fillRect(0, h - 330, w, 330);
    const icon = (y: number, label: string, draw: () => void) => {
      ctx.save();
      ctx.translate(w - 62, y);
      ctx.fillStyle = "white";
      draw();
      ctx.restore();
      ctx.fillStyle = "white";
      ctx.font = "600 21px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(label, w - 62, y + 50);
    };
    icon(h - 560, "128K", () => {
      ctx.beginPath();
      ctx.moveTo(0, 18);
      ctx.bezierCurveTo(-34, -6, -18, -34, 0, -14);
      ctx.bezierCurveTo(18, -34, 34, -6, 0, 18);
      ctx.fill();
    });
    icon(h - 450, "2.391", () => {
      ctx.beginPath();
      ctx.ellipse(0, -6, 26, 22, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(-14, 10);
      ctx.lineTo(-20, 24);
      ctx.lineTo(0, 14);
      ctx.fill();
    });
    icon(h - 340, "Bagikan", () => {
      ctx.beginPath();
      ctx.moveTo(-22, 14);
      ctx.lineTo(-22, -2);
      ctx.quadraticCurveTo(-18, -14, 4, -14);
      ctx.lineTo(4, -26);
      ctx.lineTo(26, -4);
      ctx.lineTo(4, 18);
      ctx.lineTo(4, 6);
      ctx.quadraticCurveTo(-12, 4, -22, 14);
      ctx.fill();
    });
    ctx.textAlign = "left";
    ctx.fillStyle = "white";
    ctx.font = "700 30px sans-serif";
    ctx.fillText(kind === 0 ? "@pantai.indah" : "@kisahdaribumi", 30, h - 180);
    ctx.font = "500 25px sans-serif";
    ctx.fillText(kind === 0 ? "Sunset hari ini cakep banget 🌅" : "Kabel di dasar laut 🌊", 30, h - 140);
    ctx.fillText("#fyp #laut", 30, h - 106);
    ctx.restore();
  };
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, w, h);
  post(-scroll * h, 0);
  if (scroll > 0) post((1 - scroll) * h, 1);
  // top bar + tabs + progress
  ctx.fillStyle = "white";
  ctx.font = "600 24px sans-serif";
  ctx.fillText("09.41", 46, 52);
  ctx.fillRect(w - 92, 34, 40, 18);
  ctx.textAlign = "center";
  ctx.font = "600 28px sans-serif";
  ctx.fillStyle = "rgba(255,255,255,0.7)";
  ctx.fillText("Mengikuti", w / 2 - 95, 118);
  ctx.fillStyle = "white";
  ctx.fillText("Untuk Anda", w / 2 + 95, 118);
  ctx.fillRect(w / 2 + 70, 132, 50, 4);
  ctx.textAlign = "left";
  ctx.fillStyle = "rgba(255,255,255,0.3)";
  ctx.fillRect(0, h - 62, w, 5);
  ctx.fillStyle = "white";
  ctx.fillRect(0, h - 62, w * progress, 5);
  // bottom nav
  ctx.fillStyle = "#000";
  ctx.fillRect(0, h - 56, w, 56);
  ctx.fillStyle = "white";
  ctx.font = "600 19px sans-serif";
  ["Beranda", "Teman", "", "Kotak", "Profil"].forEach((s, i) => {
    ctx.textAlign = "center";
    ctx.fillText(s, (w / 5) * (i + 0.5), h - 20);
  });
  ctx.fillStyle = "white";
  ctx.fillRect(w / 2 - 34, h - 50, 68, 40);
  ctx.fillStyle = "#000";
  ctx.font = "800 30px sans-serif";
  ctx.fillText("+", w / 2, h - 19);
  ctx.textAlign = "left";
};

export const Phone: React.FC<{ t: number; scroll?: number; progress?: number; position?: [number, number, number]; yaw?: number }> = ({ t, scroll = 0, progress = 0.3, position = [0, 0, 0], yaw = 0 }) => {
  const SW = PW - 0.66;
  const SH = PH - 0.66;
  const { body, glass, screen, island } = useMemo(() => {
    const body = new THREE.ExtrudeGeometry(rr(PW, PH, 1.12), { depth: PD, bevelEnabled: true, bevelThickness: 0.09, bevelSize: 0.09, bevelSegments: 5, curveSegments: 24 });
    const glass = new THREE.ShapeGeometry(rr(PW - 0.1, PH - 0.1, 1.06), 24);
    const screen = uvNormalise(new THREE.ShapeGeometry(rr(SW, SH, 0.86), 24), SW, SH);
    const island = new THREE.ShapeGeometry(rr(2.0, 0.6, 0.3), 12);
    return { body, glass, screen, island };
  }, [SW, SH]);
  const { tex, cv } = useMemo(() => {
    const cv = document.createElement("canvas");
    cv.width = 960;
    cv.height = Math.round((960 * SH) / SW);
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 8;
    return { tex, cv };
  }, [SW, SH]);
  useLayoutEffect(() => {
    drawFeed(cv.getContext("2d")!, cv.width, cv.height, t, scroll, progress);
    tex.needsUpdate = true;
  });
  const top = PD + 0.09;
  return (
    <group position={position} rotation={[0, yaw, 0]}>
      <group rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.09, 0]}>
        <mesh geometry={body} castShadow receiveShadow>
          <meshStandardMaterial color="#b9b5ad" metalness={1} roughness={0.3} />
        </mesh>
        <mesh geometry={glass} position={[0, 0, top + 0.002]}>
          <meshPhysicalMaterial color="#050607" roughness={0.04} clearcoat={1} clearcoatRoughness={0.02} metalness={0} />
        </mesh>
        <mesh geometry={screen} position={[0, 0, top + 0.006]}>
          <meshBasicMaterial map={tex} toneMapped={false} color="#f2f2f2" />
        </mesh>
        <mesh geometry={island} position={[0, PH / 2 - 0.95, top + 0.01]}>
          <meshBasicMaterial color="#000" />
        </mesh>
        {/* glass reflection layer over the screen */}
        <mesh geometry={glass} position={[0, 0, top + 0.012]}>
          <meshPhysicalMaterial color="#ffffff" transparent opacity={0.025} roughness={0.05} metalness={0} depthWrite={false} />
        </mesh>
      </group>
    </group>
  );
};

/** where the screen centre is (world), for labels */
export const PHONE_SCREEN_Y = PD + 0.2;

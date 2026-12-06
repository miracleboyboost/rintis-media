import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Cam, CameraRig, Stage, V3, lerp, path3, rnd, smooth, useT } from "../core";

/* ------------------------------------------------------------------ shared outdoor pieces */
const SKY_VS = `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const SKY_FS = `
uniform vec3 zen; uniform vec3 hor; uniform vec3 warm; uniform vec3 sun; varying vec3 vD;
void main(){
  vec3 d = normalize(vD);
  float h = max(d.y, 0.0);
  vec3 c = mix(hor, zen, pow(h, 0.55));
  // a little warmth low in the sun's direction (kept saturated - never white)
  float s = max(dot(normalize(vec3(d.x, 0.0, d.z)), normalize(vec3(sun.x, 0.0, sun.z))), 0.0);
  c = mix(c, warm, pow(s, 6.0) * pow(1.0 - h, 6.0) * 0.45);
  if (d.y < 0.0) c = hor * 0.6;
  gl_FragColor = vec4(c, 1.0);
}`;
const srgb = (h: string) => new THREE.Color(h);

/** gradient sky dome in deep, saturated blues (no white horizon) */
export const SkyDome: React.FC<{ zen?: string; hor?: string; warm?: string; sun: THREE.Vector3 }> = ({ zen = "#1b4f9c", hor = "#4f8bcc", warm = "#7f95b8", sun }) => {
  const mat = useMemo(
    () => new THREE.ShaderMaterial({ vertexShader: SKY_VS, fragmentShader: SKY_FS, side: THREE.BackSide, depthWrite: false, uniforms: { zen: { value: srgb(zen) }, hor: { value: srgb(hor) }, warm: { value: srgb(warm) }, sun: { value: sun.clone() } } }),
    [zen, hor, warm, sun],
  );
  return (
    <mesh material={mat} renderOrder={-1}>
      <sphereGeometry args={[20000, 64, 32]} />
    </mesh>
  );
};

/** environment map for metals: the same sky, plus a dark ground */
const useSkyEnv = (zen: string, hor: string, sun: THREE.Vector3) => {
  const { gl } = useThree();
  return useMemo(() => {
    const s = new THREE.Scene();
    const m = new THREE.ShaderMaterial({ vertexShader: SKY_VS, fragmentShader: SKY_FS, side: THREE.BackSide, uniforms: { zen: { value: srgb(zen) }, hor: { value: srgb(hor) }, warm: { value: srgb(hor) }, sun: { value: sun.clone() } } });
    s.add(new THREE.Mesh(new THREE.SphereGeometry(10, 64, 32), m));
    const g = new THREE.Mesh(new THREE.CircleGeometry(9.9, 48), new THREE.MeshBasicMaterial({ color: "#3a3d35" }));
    g.rotation.x = -Math.PI / 2;
    g.position.y = -0.5;
    s.add(g);
    const pm = new THREE.PMREMGenerator(gl);
    const rt = pm.fromScene(s, 0.02);
    pm.dispose();
    return rt.texture;
  }, [gl, zen, hor, sun]);
};

const Sun: React.FC<{ dir: THREE.Vector3; intensity: number; color: string; size: number; target?: V3 }> = ({ dir, intensity, color, size, target = [0, 0, 0] }) => {
  const ref = useRef<THREE.DirectionalLight>(null);
  const { scene } = useThree();
  useLayoutEffect(() => {
    const l = ref.current!;
    l.position.set(target[0] + dir.x * 200, target[1] + dir.y * 200, target[2] + dir.z * 200);
    l.target.position.set(...target);
    scene.add(l.target);
    Object.assign(l.shadow.camera, { left: -size, right: size, top: size, bottom: -size, near: 10, far: 500 });
    l.shadow.mapSize.set(4096, 4096);
    l.shadow.bias = -0.0003;
    l.shadow.normalBias = 0.03;
    l.shadow.camera.updateProjectionMatrix();
  });
  return <directionalLight ref={ref} intensity={intensity} color={color} castShadow />;
};

const canvasTex = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, rep: [number, number] = [1, 1]) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(...rep);
  t.anisotropy = 8;
  return t;
};

/** speckled surface (concrete, grass, paint) */
const speckle = (base: string, dark: string, light: string, n = 9000, rep: [number, number] = [1, 1]) =>
  canvasTex(
    1024,
    1024,
    (g) => {
      g.fillStyle = base;
      g.fillRect(0, 0, 1024, 1024);
      for (let i = 0; i < n; i++) {
        g.fillStyle = rnd(i * 1.3) > 0.5 ? dark : light;
        g.globalAlpha = 0.12 + 0.25 * rnd(i * 2.1);
        const s = 1 + rnd(i * 3.7) * 4;
        g.fillRect(rnd(i) * 1024, rnd(i * 7.9) * 1024, s, s);
      }
      g.globalAlpha = 1;
    },
    rep,
  );

/** vertical aluminium skin with ring joints and weld lines */
const skinTex = () =>
  canvasTex(1024, 2048, (g) => {
    g.fillStyle = "#9da3a7";
    g.fillRect(0, 0, 1024, 2048);
    for (let i = 0; i < 5000; i++) {
      g.fillStyle = rnd(i) > 0.5 ? "rgba(80,86,92,0.10)" : "rgba(200,205,210,0.10)";
      g.fillRect(rnd(i * 1.7) * 1024, rnd(i * 2.3) * 2048, 2 + rnd(i * 5.1) * 60, 1 + rnd(i * 6.7) * 3);
    }
    g.fillStyle = "rgba(60,64,68,0.55)";
    for (const y of [0.12, 0.31, 0.52, 0.74, 0.93]) g.fillRect(0, y * 2048, 1024, 5);
    g.fillStyle = "rgba(60,64,68,0.35)";
    for (const x of [0.25, 0.75]) g.fillRect(x * 1024, 0, 3, 2048);
  });

/** cladding panels for the umbilical tower */
const cladTex = () =>
  canvasTex(512, 2048, (g) => {
    g.fillStyle = "#8f9599";
    g.fillRect(0, 0, 512, 2048);
    for (let j = 0; j < 16; j++)
      for (let i = 0; i < 2; i++) {
        const v = 0.92 + 0.12 * rnd(i * 7 + j * 13);
        g.fillStyle = `rgb(${Math.round(143 * v)},${Math.round(149 * v)},${Math.round(153 * v)})`;
        g.fillRect(i * 256 + 2, j * 128 + 2, 252, 124);
      }
    g.fillStyle = "rgba(255,255,255,0.05)";
    for (let i = 0; i < 400; i++) g.fillRect(rnd(i) * 512, rnd(i * 3.1) * 2048, 1, 20 + rnd(i * 2) * 80);
  });

/** distant tree line: a ring textured with canopy silhouettes (dark, varied greens), alpha-tested */
const TreeLine: React.FC<{ radius: number; height: number; tone?: [number, number, number]; seed?: number }> = ({ radius, height, tone = [38, 54, 32], seed = 1 }) => {
  const mat = useMemo(() => {
    const t = canvasTex(4096, 256, (g) => {
      g.clearRect(0, 0, 4096, 256);
      for (let i = 0; i < 2600; i++) {
        const x = rnd(seed + i * 1.1) * 4096;
        const top = 256 - (60 + 150 * Math.pow(rnd(seed + i * 2.3), 1.6) + 30 * Math.sin(x / 300 + seed));
        const r = 10 + rnd(seed + i * 3.7) * 30;
        const v = 0.75 + 0.5 * rnd(seed + i * 4.9);
        g.fillStyle = `rgb(${Math.round(tone[0] * v)},${Math.round(tone[1] * v)},${Math.round(tone[2] * v)})`;
        g.beginPath();
        g.arc(x, top + r, r, 0, Math.PI * 2);
        g.fill();
        g.fillRect(x - r, top + r, 2 * r, 256);
      }
    });
    return new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, transparent: false, side: THREE.DoubleSide, roughness: 1 });
  }, [tone, seed]);
  return (
    <mesh position={[0, height / 2 - 1, 0]} material={mat}>
      <cylinderGeometry args={[radius, radius, height, 256, 1, true]} />
    </mesh>
  );
};

/* ------------------------------------------------------------------ Delta 2914 on its pad (after the NASA photo of a 2914 at LC-17) */
const Delta: React.FC<{ env: THREE.Texture }> = ({ env }) => {
  const m = useMemo(() => {
    const skin = new THREE.MeshStandardMaterial({ map: skinTex(), metalness: 0.7, roughness: 0.38, envMap: env, envMapIntensity: 0.9 });
    const white = new THREE.MeshStandardMaterial({ color: "#dcdad3", roughness: 0.55, envMap: env, envMapIntensity: 0.5 });
    const ring = new THREE.MeshStandardMaterial({ color: "#6d7276", metalness: 0.6, roughness: 0.5, envMap: env });
    const dark = new THREE.MeshStandardMaterial({ color: "#2c2d2e", roughness: 0.7 });
    return { skin, white, ring, dark };
  }, [env]);
  const r = 1.22;
  return (
    <group position={[0, 3.2, 0]}>
      {/* first stage + second stage section (bare aluminium) */}
      <mesh position={[0, 13, 0]} material={m.skin} castShadow receiveShadow>
        <cylinderGeometry args={[r, r, 26, 96]} />
      </mesh>
      {[21.3, 26].map((y) => (
        <mesh key={y} position={[0, y, 0]} material={m.ring}>
          <cylinderGeometry args={[r + 0.02, r + 0.02, 0.18, 96]} />
        </mesh>
      ))}
      {/* fairing: cylinder + rounded nose */}
      <mesh position={[0, 28.6, 0]} material={m.white} castShadow>
        <cylinderGeometry args={[r, r, 5.2, 96]} />
      </mesh>
      <mesh position={[0, 31.2, 0]} material={m.white} castShadow>
        <sphereGeometry args={[r, 96, 48, 0, Math.PI * 2, 0, Math.PI / 2]} />
      </mesh>
      <mesh position={[0, 31.2, 0]} scale={[1, 1.55, 1]} material={m.white} castShadow>
        <sphereGeometry args={[r * 0.999, 96, 48, 0, Math.PI * 2, 0, Math.PI / 2]} />
      </mesh>
      {/* nine Castor II strap-ons */}
      {Array.from({ length: 9 }, (_, i) => {
        const a = (i / 9) * Math.PI * 2 + 0.2;
        const br = 0.4;
        const x = Math.cos(a) * (r + br + 0.02), z = Math.sin(a) * (r + br + 0.02);
        return (
          <group key={i} position={[x, 0, z]}>
            <mesh position={[0, 3.6, 0]} material={m.white} castShadow receiveShadow>
              <cylinderGeometry args={[br, br, 7.2, 40]} />
            </mesh>
            <mesh position={[0, 7.2 + 0.75, 0]} material={m.white} castShadow>
              <coneGeometry args={[br, 1.5, 40]} />
            </mesh>
            <mesh position={[0, -0.25, 0]} material={m.dark}>
              <cylinderGeometry args={[br * 0.6, br * 0.8, 0.5, 24]} />
            </mesh>
          </group>
        );
      })}
      <mesh position={[0, -0.35, 0]} material={m.dark}>
        <cylinderGeometry args={[0.6, 0.9, 0.7, 32]} />
      </mesh>
    </group>
  );
};

const UmbilicalTower: React.FC<{ env: THREE.Texture }> = ({ env }) => {
  const m = useMemo(() => {
    const clad = new THREE.MeshStandardMaterial({ map: cladTex(), metalness: 0.5, roughness: 0.55, envMap: env, envMapIntensity: 0.6 });
    const steel = new THREE.MeshStandardMaterial({ color: "#8b9196", metalness: 0.6, roughness: 0.5, envMap: env });
    const hose = new THREE.MeshStandardMaterial({ color: "#c87a2a", roughness: 0.6 });
    return { clad, steel, hose };
  }, [env]);
  const H = 40, X = 7.4, W = 4.2, D = 4.2;
  const beams: React.ReactNode[] = [];
  // open lattice face on the rocket side: posts, horizontals, diagonals
  for (let y = 3; y < H; y += 3) {
    beams.push(
      <mesh key={`h${y}`} position={[X - W / 2 - 0.6, y, 0]} material={m.steel}>
        <boxGeometry args={[0.12, 0.12, D]} />
      </mesh>,
    );
    beams.push(
      <mesh key={`d${y}`} position={[X - W / 2 - 0.6, y + 1.5, 0]} rotation={[Math.atan2(3, D) * (y % 6 ? 1 : -1), 0, 0]} material={m.steel}>
        <boxGeometry args={[0.08, 0.08, Math.hypot(3, D)]} />
      </mesh>,
    );
  }
  const arm = (y: number, k: number) => (
    <group key={y} position={[0, y, 0]}>
      <mesh position={[(r1 + X - W / 2 - 0.6) / 2, 0, 0]} material={m.steel}>
        <boxGeometry args={[X - W / 2 - 0.6 - r1, 0.16, 0.7]} />
      </mesh>
      <mesh position={[(r1 + X - W / 2 - 0.6) / 2, -0.6, 0.35]} rotation={[0, 0, 0.12 * k]} material={m.steel}>
        <boxGeometry args={[X - W / 2 - 0.6 - r1, 0.08, 0.08]} />
      </mesh>
    </group>
  );
  const r1 = 1.3;
  const hoseCurve = useMemo(() => new THREE.CatmullRomCurve3([new THREE.Vector3(X - W / 2 - 0.6, 31.5, 0.3), new THREE.Vector3(3.2, 30.2, 0.4), new THREE.Vector3(1.25, 31.0, 0.2)]), [X, W]);
  return (
    <group>
      <mesh position={[X, H / 2, 0]} material={m.clad} castShadow receiveShadow>
        <boxGeometry args={[W, H, D]} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[X - W / 2 - 0.6, H / 2, (s * D) / 2]} material={m.steel} castShadow>
          <boxGeometry args={[0.22, H, 0.22]} />
        </mesh>
      ))}
      {beams}
      {arm(18.5, 1)}
      {arm(24.4, -1)}
      <mesh material={m.hose} castShadow>
        <tubeGeometry args={[hoseCurve, 40, 0.07, 10, false]} />
      </mesh>
      <mesh position={[X - 0.4, H + 3, 0.6]} material={m.steel}>
        <cylinderGeometry args={[0.05, 0.08, 6, 8]} />
      </mesh>
    </group>
  );
};

const PadDeck: React.FC<{ env: THREE.Texture }> = ({ env }) => {
  const m = useMemo(() => {
    const conc = new THREE.MeshStandardMaterial({ map: speckle("#a7a395", "#5f5c53", "#d0ccbf", 14000, [4, 4]), roughness: 0.9 });
    const grass = new THREE.MeshStandardMaterial({ map: speckle("#4d5a33", "#2f3a1f", "#6f7a48", 20000, [60, 60]), roughness: 1 });
    const rail = new THREE.MeshStandardMaterial({ color: "#b8bcbf", metalness: 0.6, roughness: 0.4, envMap: env });
    return { conc, grass, rail };
  }, [env]);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} material={m.grass} receiveShadow>
        <circleGeometry args={[3000, 64]} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]} material={m.conc} receiveShadow>
        <circleGeometry args={[45, 64]} />
      </mesh>
      <mesh position={[0, 1.5, 0]} material={m.conc} castShadow receiveShadow>
        <boxGeometry args={[13, 3, 11]} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[0, 3.9, s * 5.4]} material={m.rail}>
          <boxGeometry args={[13, 0.05, 0.05]} />
        </mesh>
      ))}
      {Array.from({ length: 14 }, (_, i) => (
        <mesh key={i} position={[-6.5 + i, 3.45, 5.4]} material={m.rail}>
          <boxGeometry args={[0.05, 0.9, 0.05]} />
        </mesh>
      ))}
      <TreeLine radius={1100} height={34} seed={3} />
    </group>
  );
};

/* evening of 8 July 1976 (local), sun low in the west-north-west */
const PAD_SUN = new THREE.Vector3(-0.62, 0.24, 0.62).normalize();
export const padCam = (t: number): Cam => {
  const pos = path3(
    [
      [0, [-34, 2.6, 62]],
      [5.44, [-31, 3.0, 57]],
    ],
    t,
  );
  const look = path3(
    [
      [0, [3.5, 15.5, 0]],
      [5.44, [3.5, 19.0, 0]],
    ],
    t,
  );
  return { pos, look, fov: 42 };
};
export const Pad: React.FC = () => {
  const t = useT();
  return (
    <Stage exposure={1.0}>
      <CameraRig cam={padCam(t)} near={0.3} far={30000} />
      <PadInner />
    </Stage>
  );
};
const PadInner: React.FC = () => {
  const env = useSkyEnv("#1b4f9c", "#4f8bcc", PAD_SUN);
  return (
    <>
      <SkyDome sun={PAD_SUN} />
      <Sun dir={PAD_SUN} intensity={2.6} color="#ffdcb0" size={30} target={[3, 14, 0]} />
      <hemisphereLight args={["#6f9fd8", "#4a4a3a", 0.55]} />
      <Delta env={env} />
      <UmbilicalTower env={env} />
      <PadDeck env={env} />
    </>
  );
};

/* ------------------------------------------------------------------ SKSD Palapa earth station: Cassegrain antenna + flag */
const dishGeo = (d: number, depth: number, seg = 96) => {
  const pts: THREE.Vector2[] = [];
  for (let i = 0; i <= 40; i++) {
    const rr = (i / 40) * (d / 2);
    pts.push(new THREE.Vector2(rr, (depth * rr * rr) / ((d / 2) * (d / 2))));
  }
  const g = new THREE.LatheGeometry(pts, seg);
  g.computeVertexNormals();
  return g;
};
const panelTex = () =>
  canvasTex(2048, 1024, (g) => {
    g.fillStyle = "#d8d6cf";
    g.fillRect(0, 0, 2048, 1024);
    g.strokeStyle = "rgba(110,110,104,0.55)";
    g.lineWidth = 3;
    for (let i = 0; i < 48; i++) {
      g.beginPath();
      g.moveTo((i / 48) * 2048, 0);
      g.lineTo((i / 48) * 2048, 1024);
      g.stroke();
    }
    for (const r of [0.22, 0.45, 0.7]) {
      g.beginPath();
      g.moveTo(0, r * 1024);
      g.lineTo(2048, r * 1024);
      g.stroke();
    }
    for (let i = 0; i < 6000; i++) {
      g.fillStyle = rnd(i) > 0.5 ? "rgba(120,118,110,0.08)" : "rgba(255,255,255,0.05)";
      g.fillRect(rnd(i * 1.3) * 2048, rnd(i * 2.9) * 1024, 2 + rnd(i * 4.4) * 8, 2 + rnd(i * 5.5) * 8);
    }
  });

const Antenna: React.FC<{ env: THREE.Texture; el: number; az: number }> = ({ env, el, az }) => {
  const m = useMemo(() => {
    const dish = new THREE.MeshStandardMaterial({ map: panelTex(), roughness: 0.6, metalness: 0.0, envMap: env, envMapIntensity: 0.4, side: THREE.DoubleSide });
    const paint = new THREE.MeshStandardMaterial({ color: "#d5d3cc", roughness: 0.6, envMap: env, envMapIntensity: 0.4 });
    const steel = new THREE.MeshStandardMaterial({ color: "#8e9295", metalness: 0.6, roughness: 0.45, envMap: env });
    const conc = new THREE.MeshStandardMaterial({ map: speckle("#b2ada0", "#6a665c", "#d6d2c6", 9000, [2, 2]), roughness: 0.9 });
    return { dish, paint, steel, conc };
  }, [env]);
  const D = 13, depth = 2.1, f = (D / 2) ** 2 / (4 * depth);
  const geo = useMemo(() => dishGeo(D, depth), []);
  return (
    <group>
      {/* pedestal */}
      <mesh position={[0, 3, 0]} material={m.conc} castShadow receiveShadow>
        <cylinderGeometry args={[2.6, 3.2, 6, 48]} />
      </mesh>
      <group position={[0, 6, 0]} rotation={[0, az, 0]}>
        <mesh position={[0, 1.2, 0]} material={m.paint} castShadow>
          <boxGeometry args={[3.6, 2.4, 3.2]} />
        </mesh>
        {[-1, 1].map((s) => (
          <mesh key={s} position={[s * 1.9, 3.2, 0]} material={m.paint} castShadow>
            <boxGeometry args={[0.5, 3.2, 1.6]} />
          </mesh>
        ))}
        {/* elevation axis at y=4.4 */}
        <group position={[0, 4.4, 0]} rotation={[-(Math.PI / 2 - el), 0, 0]}>
          <mesh position={[0, 1.0, 0]} material={m.steel} castShadow>
            <cylinderGeometry args={[1.6, 2.2, 1.6, 32]} />
          </mesh>
          <group position={[0, 1.6, 0]}>
            <mesh geometry={geo} material={m.dish} castShadow />
            {/* rim */}
            <mesh position={[0, depth, 0]} rotation={[Math.PI / 2, 0, 0]} material={m.paint}>
              <torusGeometry args={[D / 2, 0.08, 8, 128]} />
            </mesh>
            {/* feed cone at the vertex and quadripod holding the subreflector */}
            <mesh position={[0, 0.9, 0]} material={m.paint} castShadow>
              <coneGeometry args={[0.55, 1.8, 32]} />
            </mesh>
            {Array.from({ length: 4 }, (_, i) => {
              const a = (i / 4) * Math.PI * 2 + Math.PI / 4;
              const base = new THREE.Vector3(Math.cos(a) * D * 0.36, depth * 0.52, Math.sin(a) * D * 0.36);
              const top = new THREE.Vector3(0, f - 0.6, 0);
              const mid = base.clone().add(top).multiplyScalar(0.5);
              const dir = top.clone().sub(base);
              const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
              return (
                <mesh key={i} position={mid} quaternion={q} material={m.steel} castShadow>
                  <cylinderGeometry args={[0.07, 0.07, dir.length(), 8]} />
                </mesh>
              );
            })}
            <mesh position={[0, f - 0.55, 0]} rotation={[Math.PI, 0, 0]} material={m.paint} castShadow>
              <cylinderGeometry args={[0.85, 0.3, 0.35, 40]} />
            </mesh>
          </group>
        </group>
      </group>
    </group>
  );
};

export const Flag: React.FC<{ t: number; env: THREE.Texture }> = ({ t, env }) => {
  const geo = useMemo(() => new THREE.PlaneGeometry(3, 2, 40, 20), []);
  const base = useMemo(() => Float32Array.from(geo.attributes.position.array as Float32Array), [geo]);
  const tex = useMemo(
    () =>
      canvasTex(300, 200, (g) => {
        g.fillStyle = "#c8102e";
        g.fillRect(0, 0, 300, 100);
        g.fillStyle = "#e9e6df";
        g.fillRect(0, 100, 300, 100);
      }),
    [],
  );
  const pos = geo.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < pos.count; i++) {
    const x = base[i * 3] + 1.5, y = base[i * 3 + 1];
    const k = x / 3;
    pos.setXYZ(i, base[i * 3] - 0.06 * k * k, y - 0.08 * k, k * (0.22 * Math.sin(x * 2.1 - t * 6.5) + 0.07 * Math.sin(x * 4.3 + y * 1.4 - t * 9)));
  }
  pos.needsUpdate = true;
  geo.computeVertexNormals();
  return (
    <group position={[-4, 0, 7]}>
      <mesh position={[0, 7, 0]}>
        <cylinderGeometry args={[0.06, 0.09, 14, 12]} />
        <meshStandardMaterial color="#d0d2d3" metalness={0.6} roughness={0.35} envMap={env} />
      </mesh>
      <mesh geometry={geo} position={[1.55, 12.9, 0]}>
        <meshStandardMaterial map={tex} roughness={0.85} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
};

/* morning sun over West Java (Jatiluhur) */
const GS_SUN = new THREE.Vector3(0.55, 0.62, 0.56).normalize();
export const groundCam = (t: number): Cam => {
  const k = smooth(t / 6.9);
  return { pos: [lerp(30, 25, k), lerp(19, 21, k), lerp(16, 9, k)], look: [lerp(1.0, 0.5, k), lerp(9.5, 10.5, k), lerp(-1, -0.5, k)], fov: 44 };
};
export const Ground: React.FC = () => {
  const t = useT();
  return (
    <Stage exposure={1.0}>
      <CameraRig cam={groundCam(t)} near={0.3} far={30000} />
      <GroundInner t={t} />
    </Stage>
  );
};
const GroundInner: React.FC<{ t: number }> = ({ t }) => {
  const env = useSkyEnv("#1a52a3", "#4b8ad0", GS_SUN);
  const m = useMemo(() => ({ grass: new THREE.MeshStandardMaterial({ map: speckle("#4f6a2e", "#2d4018", "#7a8f45", 22000, [80, 80]), roughness: 1 }), }), []);
  return (
    <>
      <SkyDome sun={GS_SUN} zen="#1a52a3" hor="#4b8ad0" warm="#4b8ad0" />
      <Sun dir={GS_SUN} intensity={2.7} color="#fff1dc" size={24} target={[0, 6, 0]} />
      <hemisphereLight args={["#7aa8e0", "#4b5a33", 0.6]} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} material={m.grass} receiveShadow>
        <circleGeometry args={[3000, 64]} />
      </mesh>
      <TreeLine radius={650} height={40} tone={[34, 56, 30]} seed={7} />
      {/* antenna looks west-north-west and high, towards 83E from Java */}
      <Antenna env={env} el={(58 * Math.PI) / 180} az={-1.2} />
    </>
  );
};

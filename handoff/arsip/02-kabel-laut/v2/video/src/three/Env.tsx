import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame, useThree } from "@react-three/fiber";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { rand } from "../theme";

/** Sets the camera every render (driven by useCurrentFrame in the parent) */
export const CameraRig: React.FC<{
  position: [number, number, number];
  lookAt: [number, number, number];
  fov?: number;
  roll?: number;
}> = ({ position, lookAt, fov = 40, roll = 0 }) => {
  const { camera } = useThree();
  useLayoutEffect(() => {
    camera.position.set(...position);
    camera.up.set(Math.sin(roll), Math.cos(roll), 0);
    camera.lookAt(...lookAt);
    const cam = camera as THREE.PerspectiveCamera;
    // depth precision: push the near plane out with viewing distance (prevents layers flickering through each other)
    const dist = Math.hypot(position[0] - lookAt[0], position[1] - lookAt[1], position[2] - lookAt[2]);
    const near = Math.min(20, Math.max(0.2, dist / 250));
    if (Math.abs(cam.near - near) > 1e-3) {
      cam.near = near;
      cam.updateProjectionMatrix();
    }
    if (cam.fov !== fov) {
      cam.fov = fov;
      cam.updateProjectionMatrix();
    }
  });
  return null;
};

export const Fog: React.FC<{ color: string; near: number; far: number }> = ({
  color,
  near,
  far,
}) => {
  const { scene } = useThree();
  useLayoutEffect(() => {
    scene.fog = new THREE.Fog(color, near, far);
    scene.background = new THREE.Color(color);
  }, [scene, color, near, far]);
  return null;
};

export const FX: React.FC<{ bloom?: number; threshold?: number }> = ({
  bloom = 0.75,
  threshold = 0.82,
}) => {
  const { gl, scene, camera, size } = useThree();
  const composer = useMemo(() => {
    const rt = new THREE.WebGLRenderTarget(size.width, size.height, {
      type: THREE.UnsignedByteType,
      samples: 0,
    });
    const c = new EffectComposer(gl, rt);
    c.addPass(new RenderPass(scene, camera));
    const b = new UnrealBloomPass(new THREE.Vector2(size.width / 2, size.height / 2), bloom, 0.6, threshold);
    c.addPass(b);
    c.addPass(new OutputPass());
    return c;
  }, [gl, scene, camera, size.width, size.height, bloom, threshold]);
  useFrame(() => {
    composer.render();
  }, 1);
  return null;
};

export const Stars: React.FC<{ count?: number; radius?: number }> = ({
  count = 1400,
  radius = 220,
}) => {
  const geo = useMemo(() => {
    const p: number[] = [];
    for (let i = 0; i < count; i++) {
      const th = rand(i) * Math.PI * 2;
      const ph = Math.acos(rand(i + 999) * 0.9);
      p.push(
        radius * Math.sin(ph) * Math.cos(th),
        radius * Math.cos(ph) * 0.6 + 10,
        radius * Math.sin(ph) * Math.sin(th),
      );
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
    return g;
  }, [count, radius]);
  return (
    <points geometry={geo}>
      <pointsMaterial color="#cfe3ff" size={0.9} sizeAttenuation fog={false} />
    </points>
  );
};

const windowTexture = (() => {
  let tex: THREE.CanvasTexture | null = null;
  return () => {
    if (tex) return tex;
    const c = document.createElement("canvas");
    c.width = 64;
    c.height = 128;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#070b18";
    ctx.fillRect(0, 0, 64, 128);
    let s = 1;
    for (let y = 4; y < 124; y += 8) {
      for (let x = 4; x < 60; x += 8) {
        s++;
        const r = rand(s * 3.1);
        if (r > 0.45) {
          ctx.fillStyle = r > 0.9 ? "#ffd59a" : r > 0.7 ? "#9fd8ff" : "#5d7cb0";
          ctx.fillRect(x, y, 4, 5);
        }
      }
    }
    tex = new THREE.CanvasTexture(c);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  };
})();

/** City skyline made of instanced towers with lit windows. */
export const City: React.FC<{
  count?: number;
  zMin?: number;
  zMax?: number;
  span?: number;
  scroll?: number;
  seed?: number;
  heightScale?: number;
}> = ({ count = 160, zMin = 14, zMax = 70, span = 220, scroll = 0, seed = 1, heightScale = 1 }) => {
  const ref = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  const mat = useMemo(() => {
    const t = windowTexture();
    return new THREE.MeshStandardMaterial({
      color: "#0d1426",
      emissive: "#ffffff",
      emissiveMap: t,
      emissiveIntensity: 1.4,
      map: t,
      roughness: 0.6,
    });
  }, []);
  useLayoutEffect(() => {
    const m = ref.current;
    if (!m) return;
    for (let i = 0; i < count; i++) {
      const side = rand(i * 7 + seed) > 0.5 ? 1 : -1;
      const z = side * (zMin + rand(i * 13 + seed) * (zMax - zMin));
      let x = -span / 2 + rand(i * 17 + seed) * span - scroll;
      x = ((((x + span / 2) % span) + span) % span) - span / 2;
      const h = (3 + Math.pow(rand(i * 23 + seed), 2.2) * 26) * heightScale;
      const w = 2 + rand(i * 29 + seed) * 4;
      tmp.position.set(x, h / 2 - 3.5, z);
      tmp.scale.set(w, h, w);
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
    }
    m.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]} material={mat}>
      <boxGeometry args={[1, 1, 1]} />
    </instancedMesh>
  );
};

export const Ground: React.FC<{ y?: number; color?: string; grid?: boolean; scroll?: number }> = ({
  y = -3.5,
  color = "#060b18",
  grid = true,
  scroll = 0,
}) => (
  <group position={[0, y, 0]}>
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[600, 600]} />
      <meshStandardMaterial color={color} roughness={0.95} />
    </mesh>
    {grid && (
      <gridHelper
        args={[600, 150, "#1b3d6e", "#0f2445"]}
        position={[-(scroll % 4), 0.01, 0]}
      />
    )}
  </group>
);

export const Mountains: React.FC<{ seed?: number; z?: number; color?: string; scroll?: number; count?: number }> = ({
  seed = 3,
  z = -90,
  color = "#0b1530",
  scroll = 0,
  count = 22,
}) => (
  <group>
    {new Array(count).fill(0).map((_, i) => {
      const span = 400;
      let x = -span / 2 + (i / count) * span + rand(i + seed) * 12 - scroll;
      x = ((((x + span / 2) % span) + span) % span) - span / 2;
      const h = 18 + rand(i * 5 + seed) * 30;
      return (
        <mesh key={i} position={[x, h / 2 - 4, z - rand(i * 3 + seed) * 30]}>
          <coneGeometry args={[h * 0.9, h, 5]} />
          <meshStandardMaterial color={color} flatShading roughness={1} />
        </mesh>
      );
    })}
  </group>
);

/** fast streaks of light flying past along -X */
export const SpeedLines: React.FC<{ t: number; intensity?: number; count?: number; color?: string }> = ({
  t,
  intensity = 1,
  count = 70,
  color = "#7fe9ff",
}) => (
  <group>
    {new Array(count).fill(0).map((_, i) => {
      const span = 80;
      const speed = 60 + rand(i * 3) * 80;
      let x = 40 - ((t * speed + rand(i) * span) % span);
      const y = -1 + rand(i * 7) * 6;
      const side = rand(i * 11) > 0.5 ? 1 : -1;
      const z = side * (1.4 + rand(i * 5) * 6);
      const len = 3 + rand(i * 13) * 6;
      x = x + 0;
      return (
        <mesh key={i} position={[x, y, z]}>
          <boxGeometry args={[len, 0.025, 0.025]} />
          <meshBasicMaterial
            color={color}
            transparent
            opacity={0.55 * intensity}
            toneMapped={false}
          />
        </mesh>
      );
    })}
  </group>
);

/** Large background plane with a vertical gradient and optional sun */
export const SkyGradient: React.FC<{
  top: string;
  bottom: string;
  sun?: string;
  sunY?: number;
  position?: [number, number, number];
  rotationY?: number;
  size?: number;
}> = ({ top, bottom, sun, sunY = 0.62, position = [0, 30, -160], rotationY = 0, size = 600 }) => {
  const tex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 512;
    const ctx = c.getContext("2d")!;
    const g = ctx.createLinearGradient(0, 0, 0, 512);
    g.addColorStop(0, top);
    g.addColorStop(1, bottom);
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 512, 512);
    if (sun) {
      const cx = 256;
      const cy = 512 * sunY;
      const rg = ctx.createRadialGradient(cx, cy, 10, cx, cy, 160);
      rg.addColorStop(0, sun);
      rg.addColorStop(0.25, sun);
      rg.addColorStop(0.27, sun + "88");
      rg.addColorStop(1, sun + "00");
      ctx.fillStyle = rg;
      ctx.fillRect(0, 0, 512, 512);
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }, [top, bottom, sun, sunY]);
  return (
    <mesh position={position} rotation={[0, rotationY, 0]}>
      <planeGeometry args={[size, size]} />
      <meshBasicMaterial map={tex} fog={false} toneMapped={false} />
    </mesh>
  );
};

/** Glowing tube along a curve, revealed by `progress` (0..1) */
export const GlowCurve: React.FC<{
  points: [number, number, number][];
  color: string;
  radius?: number;
  progress?: number;
  opacity?: number;
}> = ({ points, color, radius = 0.03, progress = 1, opacity = 1 }) => {
  const curve = useMemo(
    () => new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p))),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [JSON.stringify(points)],
  );
  const geo = useMemo(() => new THREE.TubeGeometry(curve, 96, radius, 8, false), [curve, radius]);
  const total = geo.index ? geo.index.count : 0;
  useLayoutEffect(() => {
    geo.setDrawRange(0, Math.floor((total * Math.max(0, Math.min(1, progress))) / 6) * 6);
  });
  return (
    <mesh geometry={geo}>
      <meshBasicMaterial color={color} toneMapped={false} transparent opacity={opacity} />
    </mesh>
  );
};

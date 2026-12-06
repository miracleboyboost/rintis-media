import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Sky } from "three/examples/jsm/objects/Sky.js";
import { rand } from "../theme";

/** Physically based sky + matching sun + image-based lighting from the sky */
export const DesertSky: React.FC<{
  elevation?: number; // sun elevation in degrees
  azimuth?: number;
  turbidity?: number;
  fogColor?: string;
  fogNear?: number;
  fogFar?: number;
  exposure?: number;
  sunIntensity?: number;
  shadowSize?: number;
  shadowCenter?: [number, number, number];
  envGround?: string;
  sunColor?: string;
  hemi?: number;
  sunDist?: number;
  shadowFar?: number;
  normalBias?: number;
  envIntensity?: number;
}> = ({
  elevation = 18,
  azimuth = 200,
  turbidity = 8,
  fogColor = "#e3c9a2",
  fogNear = 400,
  fogFar = 5200,
  exposure = 0.55,
  sunIntensity = 3.2,
  shadowSize = 120,
  shadowCenter = [0, 0, 0],
  envGround = "#b9895a",
  sunColor = "#fff1dc",
  hemi = 0.55,
  sunDist = 800,
  shadowFar = 2000,
  normalBias = 0.5,
  envIntensity = 0.9,
}) => {
  const { gl, scene } = useThree();
  const sky = useMemo(() => {
    const s = new Sky();
    s.scale.setScalar(450000);
    return s;
  }, []);
  const sun = useMemo(() => {
    const phi = THREE.MathUtils.degToRad(90 - elevation);
    const theta = THREE.MathUtils.degToRad(azimuth);
    return new THREE.Vector3().setFromSphericalCoords(1, phi, theta);
  }, [elevation, azimuth]);
  useLayoutEffect(() => {
    const u = sky.material.uniforms;
    u.turbidity.value = turbidity;
    u.rayleigh.value = 1.6;
    u.mieCoefficient.value = 0.006;
    u.mieDirectionalG.value = 0.8;
    u.sunPosition.value.copy(sun);
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = exposure;
    gl.shadowMap.enabled = true;
    gl.shadowMap.type = THREE.PCFSoftShadowMap;
    // environment from the sky for realistic reflections
    const pmrem = new THREE.PMREMGenerator(gl);
    const envScene = new THREE.Scene();
    const skyCopy = new Sky();
    skyCopy.scale.setScalar(1000);
    Object.assign(skyCopy.material.uniforms.turbidity, { value: turbidity });
    skyCopy.material.uniforms.rayleigh.value = 1.6;
    skyCopy.material.uniforms.mieCoefficient.value = 0.006;
    skyCopy.material.uniforms.mieDirectionalG.value = 0.8;
    skyCopy.material.uniforms.sunPosition.value.copy(sun);
    envScene.add(skyCopy);
    // warm sand-coloured ground hemisphere in the env so reflections show desert below the horizon
    const ground = new THREE.Mesh(
      new THREE.SphereGeometry(900, 32, 16, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: envGround, side: THREE.BackSide }),
    );
    envScene.add(ground);
    const env = pmrem.fromScene(envScene, 0).texture;
    scene.environment = env;
    scene.environmentIntensity = envIntensity;
    scene.background = null;
    scene.fog = new THREE.Fog(fogColor, fogNear, fogFar);
    return () => {
      env.dispose();
      pmrem.dispose();
    };
  }, [gl, scene, sky, sun, turbidity, exposure, fogColor, fogNear, fogFar, envGround, envIntensity]);
  const sunPos = sun.clone().multiplyScalar(sunDist).add(new THREE.Vector3(...shadowCenter));
  return (
    <>
      <primitive object={sky} />
      <directionalLight
        position={[sunPos.x, sunPos.y, sunPos.z]}
        target-position={shadowCenter}
        intensity={sunIntensity}
        color={sunColor}
        castShadow
        shadow-mapSize-width={4096}
        shadow-mapSize-height={4096}
        shadow-camera-left={-shadowSize}
        shadow-camera-right={shadowSize}
        shadow-camera-top={shadowSize}
        shadow-camera-bottom={-shadowSize}
        shadow-camera-near={1}
        shadow-camera-far={shadowFar}
        shadow-bias={-0.0005}
        shadow-normalBias={normalBias}
      />
      <hemisphereLight args={["#bcd3f0", "#7a8a7a", hemi]} />
    </>
  );
};

/** dune height function (world units: 1 unit = 10 m) */
export const duneHeight = (x: number, z: number) => {
  const a = Math.sin(x * 0.012 + z * 0.004) * 6 + Math.sin(x * 0.005 - z * 0.011) * 9;
  const b = Math.sin(x * 0.03 + Math.sin(z * 0.02) * 2) * 2.2;
  const ridge = Math.pow(Math.abs(Math.sin(x * 0.008 + z * 0.006)), 3) * 10;
  return a + b + ridge - 6;
};

const sandTex = () => {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = "#cf9f68";
  ctx.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 30000; i++) {
    const v = rand(i) * 40 - 20;
    ctx.fillStyle = `rgba(${200 + v},${150 + v},${100 + v},0.5)`;
    ctx.fillRect(rand(i * 3) * 512, rand(i * 7) * 512, 2, 2);
  }
  // wind ripples
  ctx.strokeStyle = "rgba(120,80,40,0.10)";
  for (let y = 0; y < 512; y += 6) {
    ctx.beginPath();
    for (let x = 0; x <= 512; x += 8) ctx.lineTo(x, y + Math.sin(x * 0.05 + y) * 2);
    ctx.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(220, 220);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
};

/** Large dune terrain. flatten: corridor half-width around z=0 that is flattened (for the line) */
export const Dunes: React.FC<{ size?: number; seg?: number; flatten?: number; center?: [number, number] }> = ({
  size = 9000,
  seg = 360,
  flatten = 30,
  center = [0, 0],
}) => {
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(size, size, seg, seg);
    g.rotateX(-Math.PI / 2);
    const p = g.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i) + center[0];
      const z = p.getZ(i) + center[1];
      let h = duneHeight(x, z);
      const d = Math.abs(z);
      if (d < flatten) h *= 0;
      else if (d < flatten * 3) h *= (d - flatten) / (flatten * 2);
      p.setY(i, h);
    }
    g.computeVertexNormals();
    g.translate(center[0], 0, center[1]);
    return g;
  }, [size, seg, flatten, center]);
  const tex = useMemo(() => sandTex(), []);
  return (
    <mesh geometry={geo} receiveShadow castShadow>
      <meshStandardMaterial map={tex} color="#e7b98a" roughness={0.95} metalness={0} />
    </mesh>
  );
};

const mirrorMat = new THREE.MeshStandardMaterial({ color: "#a9bccf", metalness: 1, roughness: 0.03, envMapIntensity: 1.0 });
const frameMat = new THREE.MeshStandardMaterial({ color: "#8d949c", metalness: 0.8, roughness: 0.35 });

/**
 * The Line: two parallel mirrored walls along X. Units: 1 = 10 m.
 * width 20 (200 m), height 50 (500 m). from..to along X.
 * cutaway: hide the near (+z) wall between cutFrom..cutTo to show the interior.
 */
export const TheLine: React.FC<{
  from?: number;
  to?: number;
  height?: number;
  cut?: [number, number] | null;
  built?: number; // 0..1 fraction of length actually built (rest = ghost)
  ghost?: boolean;
}> = ({ from = -3000, to = 3000, height = 50, cut = null, built = 1, ghost = false }) => {
  const len = to - from;
  const builtTo = from + len * built;
  const wall = (z: number, a: number, b: number, key: string, mat: THREE.Material) =>
    b - a > 0.01 ? (
      <mesh key={key} position={[(a + b) / 2, height / 2, z]} material={mat} castShadow receiveShadow>
        <boxGeometry args={[b - a, height, 1.2]} />
      </mesh>
    ) : null;
  const ghostMat = useMemo(
    () => new THREE.MeshStandardMaterial({ color: "#9fb6d6", transparent: true, opacity: 0.16, depthWrite: false, roughness: 0.2, metalness: 0.5 }),
    [],
  );
  const parts: React.ReactNode[] = [];
  // far wall (z=-10)
  parts.push(wall(-10, from, builtTo, "far", mirrorMat));
  // near wall (z=+10) with optional cut
  if (cut) {
    parts.push(wall(10, from, Math.min(cut[0], builtTo), "nearA", mirrorMat));
    parts.push(wall(10, Math.max(cut[1], from), builtTo, "nearB", mirrorMat));
  } else parts.push(wall(10, from, builtTo, "near", mirrorMat));
  if (ghost && built < 1) {
    parts.push(wall(-10, builtTo, to, "gfar", ghostMat));
    parts.push(wall(10, builtTo, to, "gnear", ghostMat));
  }
  // horizontal frame lines every 50 m of height on the outer faces
  const frames = [10, 20, 30, 40].map((y) =>
    [-10.65, 10.65].map((z) => (
      <mesh key={`f${y}${z}`} position={[(from + builtTo) / 2, y, z]} material={frameMat}>
        <boxGeometry args={[builtTo - from, 0.25, 0.1]} />
      </mesh>
    )),
  );
  return (
    <group>
      {parts}
      {frames}
      {/* roof edge */}
      {[-10, 10].map((z) => (
        <mesh key={`top${z}`} position={[(from + builtTo) / 2, height + 0.3, z]} material={frameMat}>
          <boxGeometry args={[builtTo - from, 0.6, 1.4]} />
        </mesh>
      ))}
    </group>
  );
};

/** Interior of the line (for cutaway shots): terraced buildings + greenery between the walls */
export const LineInterior: React.FC<{ from: number; to: number; height?: number }> = ({ from, to, height = 50 }) => {
  const items = useMemo(() => {
    const arr: { x: number; z: number; w: number; h: number; d: number; y: number; c: string }[] = [];
    let i = 0;
    for (let x = from; x < to; x += 3.2) {
      for (const side of [-1, 1]) {
        let y = 0;
        while (y < height - 4) {
          const h = 3 + rand(i) * 6;
          const d = 2 + rand(i + 1) * 4.5;
          arr.push({ x: x + rand(i + 2) * 0.6, z: side * (9.4 - d / 2), w: 2.6 + rand(i + 3) * 0.5, h, d, y: y + h / 2, c: rand(i + 4) > 0.5 ? "#e9e4da" : "#d6d0c4" });
          y += h + 0.4;
          i++;
        }
      }
    }
    return arr;
  }, [from, to, height]);
  const trees = useMemo(
    () => new Array(Math.floor((to - from) / 1.6)).fill(0).map((_, i) => ({ x: from + i * 1.6 + rand(i) * 0.8, z: (rand(i + 9) - 0.5) * 6, s: 0.6 + rand(i + 5) * 0.7, y: rand(i + 11) > 0.7 ? 12 + rand(i) * 20 : 0 })),
    [from, to],
  );
  return (
    <group>
      {items.map((b, i) => (
        <mesh key={i} position={[b.x, b.y, b.z]} castShadow receiveShadow>
          <boxGeometry args={[b.w, b.h, b.d]} />
          <meshStandardMaterial color={b.c} roughness={0.7} />
        </mesh>
      ))}
      {/* hanging gardens on terraces */}
      {items
        .filter((_, i) => i % 3 === 0)
        .map((b, i) => (
          <mesh key={`g${i}`} position={[b.x, b.y + b.h / 2 + 0.25, b.z]}>
            <boxGeometry args={[b.w * 0.9, 0.5, b.d * 0.9]} />
            <meshStandardMaterial color="#4f8a3c" roughness={0.9} />
          </mesh>
        ))}
      {trees.map((t, i) => (
        <group key={`t${i}`} position={[t.x, t.y, t.z]}>
          <mesh position={[0, 0.8 * t.s, 0]}>
            <cylinderGeometry args={[0.08, 0.12, 1.6 * t.s, 6]} />
            <meshStandardMaterial color="#6b4f33" />
          </mesh>
          <mesh position={[0, 1.9 * t.s, 0]} castShadow>
            <sphereGeometry args={[0.9 * t.s, 12, 10]} />
            <meshStandardMaterial color="#3f7d34" roughness={0.9} />
          </mesh>
        </group>
      ))}
      {/* central walkway floor */}
      <mesh position={[(from + to) / 2, 0.05, 0]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[to - from, 9]} />
        <meshStandardMaterial color="#cfc6b6" roughness={0.8} />
      </mesh>
    </group>
  );
};

/** Wind turbine (height ~ 15 units = 150 m) */
export const Turbine: React.FC<{ position: [number, number, number]; spin: number; rotY?: number }> = ({ position, spin, rotY = 0 }) => (
  <group position={position} rotation={[0, rotY, 0]}>
    <mesh position={[0, 7.5, 0]} castShadow>
      <cylinderGeometry args={[0.18, 0.35, 15, 16]} />
      <meshStandardMaterial color="#f1f3f5" roughness={0.5} />
    </mesh>
    <mesh position={[0.4, 15, 0]} castShadow>
      <boxGeometry args={[1.4, 0.6, 0.6]} />
      <meshStandardMaterial color="#e5e7eb" roughness={0.5} />
    </mesh>
    <group position={[1.15, 15, 0]} rotation={[spin, 0, 0]}>
      {[0, 1, 2].map((i) => (
        <mesh key={i} rotation={[(i * Math.PI * 2) / 3, 0, 0]} position={[0, 0, 0]} castShadow>
          <boxGeometry args={[0.12, 7, 0.5]} />
          <meshStandardMaterial color="#f8fafc" roughness={0.45} />
        </mesh>
      ))}
    </group>
  </group>
);

/** Solar farm: instanced tilted panels */
export const SolarFarm: React.FC<{ x: number; z: number; rows?: number; cols?: number }> = ({ x, z, rows = 14, cols = 24 }) => {
  const ref = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  useLayoutEffect(() => {
    const m = ref.current;
    if (!m) return;
    let k = 0;
    for (let r = 0; r < rows; r++)
      for (let c = 0; c < cols; c++) {
        const px = x + c * 2.2;
        const pz = z + r * 2.0;
        tmp.position.set(px, duneHeight(px, pz) * 0 + 0.6, pz);
        tmp.rotation.set(-0.5, 0, 0);
        tmp.updateMatrix();
        m.setMatrixAt(k++, tmp.matrix);
      }
    m.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, rows * cols]} castShadow receiveShadow>
      <boxGeometry args={[2, 0.06, 1.2]} />
      <meshStandardMaterial color="#1e3a5f" metalness={0.6} roughness={0.2} />
    </instancedMesh>
  );
};

/** Simple landmarks for height comparison (units: 1 = 10 m) */
export const Monas: React.FC<{ position: [number, number, number] }> = ({ position }) => (
  <group position={position}>
    <mesh position={[0, 0.9, 0]} castShadow receiveShadow>
      <boxGeometry args={[5, 1.8, 5]} />
      <meshStandardMaterial color="#e8e2d6" roughness={0.6} />
    </mesh>
    <mesh position={[0, 7.4, 0]} castShadow>
      <cylinderGeometry args={[0.35, 0.8, 11.5, 4]} />
      <meshStandardMaterial color="#f2efe8" roughness={0.5} />
    </mesh>
    <mesh position={[0, 13.4, 0]} castShadow>
      <sphereGeometry args={[0.5, 16, 12]} />
      <meshStandardMaterial color="#d4a73a" metalness={1} roughness={0.25} />
    </mesh>
  </group>
);

export const Petronas: React.FC<{ position: [number, number, number] }> = ({ position }) => {
  const tower = (dx: number) => (
    <group position={[dx, 0, 0]}>
      {[
        [2.4, 0, 30],
        [2.0, 30, 8],
        [1.6, 38, 4],
        [1.2, 42, 2],
      ].map(([r, y, h], i) => (
        <mesh key={i} position={[0, y + h / 2, 0]} castShadow>
          <cylinderGeometry args={[r, r, h, 16]} />
          <meshStandardMaterial color="#c9d1da" metalness={0.85} roughness={0.25} />
        </mesh>
      ))}
      <mesh position={[0, 44 + 0.6, 0]} castShadow>
        <coneGeometry args={[0.3, 1.2, 8]} />
        <meshStandardMaterial color="#c9d1da" metalness={0.85} roughness={0.25} />
      </mesh>
    </group>
  );
  return (
    <group position={position}>
      {tower(-3.4)}
      {tower(3.4)}
      <mesh position={[0, 17.5, 0]}>
        <boxGeometry args={[4.4, 0.6, 1]} />
        <meshStandardMaterial color="#9aa3ad" metalness={0.8} roughness={0.3} />
      </mesh>
    </group>
  );
};

/** Desert village (low mud-brick houses + palms) */
export const Village: React.FC<{ position: [number, number, number]; fade?: number }> = ({ position, fade = 1 }) => (
  <group position={position}>
    {new Array(18).fill(0).map((_, i) => {
      const x = (rand(i) - 0.5) * 24;
      const z = (rand(i + 7) - 0.5) * 18;
      const w = 1.5 + rand(i + 2) * 1.5;
      return (
        <mesh key={i} position={[x, 0.5, z]} castShadow receiveShadow>
          <boxGeometry args={[w, 1, w * 0.8]} />
          <meshStandardMaterial color="#c9a57a" roughness={0.95} transparent opacity={fade} />
        </mesh>
      );
    })}
    {new Array(8).fill(0).map((_, i) => (
      <group key={`p${i}`} position={[(rand(i + 30) - 0.5) * 26, 0, (rand(i + 40) - 0.5) * 20]}>
        <mesh position={[0, 1.2, 0]}>
          <cylinderGeometry args={[0.08, 0.12, 2.4, 6]} />
          <meshStandardMaterial color="#7a5a3a" />
        </mesh>
        <mesh position={[0, 2.5, 0]} castShadow>
          <coneGeometry args={[1.0, 0.6, 7]} />
          <meshStandardMaterial color="#4c7a3a" roughness={0.9} />
        </mesh>
      </group>
    ))}
  </group>
);

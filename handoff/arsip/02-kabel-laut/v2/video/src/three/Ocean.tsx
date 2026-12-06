import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Water } from "three/examples/jsm/objects/Water.js";
import { Sky } from "three/examples/jsm/objects/Sky.js";
import { canvasTex } from "./texload";
import { rand } from "../theme";

/* ======================= open sea: physical sky + reflective water (metres) ======================= */

/** tileable normal map built from integer-frequency waves */
const waterNormals = () =>
  canvasTex(
    "waternormals",
    512,
    512,
    (ctx, w, h) => {
      const waves = Array.from({ length: 22 }, (_, i) => ({
        kx: Math.round((rand(i) - 0.5) * 18) || 1,
        ky: Math.round((rand(i + 40) - 0.5) * 18) || 2,
        a: 0.6 / (1 + i * 0.35),
        p: rand(i + 80) * Math.PI * 2,
      }));
      const img = ctx.createImageData(w, h);
      for (let y = 0; y < h; y++)
        for (let x = 0; x < w; x++) {
          let dx = 0;
          let dy = 0;
          for (const q of waves) {
            const ph = (2 * Math.PI * (q.kx * x + q.ky * y)) / w + q.p;
            const c = Math.cos(ph) * q.a;
            dx += c * q.kx * 0.06;
            dy += c * q.ky * 0.06;
          }
          const n = new THREE.Vector3(-dx, -dy, 1).normalize();
          const i = (y * w + x) * 4;
          img.data[i] = (n.x * 0.5 + 0.5) * 255;
          img.data[i + 1] = (n.y * 0.5 + 0.5) * 255;
          img.data[i + 2] = (n.z * 0.5 + 0.5) * 255;
          img.data[i + 3] = 255;
        }
      ctx.putImageData(img, 0, 0);
    },
    false,
  );

export const SeaSky: React.FC<{ t: number; sunElev?: number; sunAz?: number; exposure?: number; waterColor?: string; distortion?: number }> = ({ t, sunElev = 28, sunAz = 160, exposure = 0.55, waterColor = "#0b4a66", distortion = 3.2 }) => {
  const { gl, scene } = useThree();
  const sun = useMemo(() => {
    const phi = THREE.MathUtils.degToRad(90 - sunElev);
    const th = THREE.MathUtils.degToRad(sunAz);
    return new THREE.Vector3().setFromSphericalCoords(1, phi, th);
  }, [sunElev, sunAz]);
  const { sky, water } = useMemo(() => {
    const sky = new Sky();
    sky.scale.setScalar(20000);
    const water = new Water(new THREE.PlaneGeometry(20000, 20000), {
      textureWidth: 1024,
      textureHeight: 1024,
      waterNormals: waterNormals(),
      sunDirection: new THREE.Vector3(),
      sunColor: 0xffffff,
      waterColor: new THREE.Color(waterColor).getHex(),
      distortionScale: distortion,
      fog: false,
    });
    water.rotation.x = -Math.PI / 2;
    return { sky, water };
  }, [waterColor, distortion]);
  useLayoutEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = exposure;
    scene.fog = null;
    scene.background = null;
    const u = sky.material.uniforms;
    u.turbidity.value = 3;
    u.rayleigh.value = 1.2;
    u.mieCoefficient.value = 0.004;
    u.mieDirectionalG.value = 0.8;
    u.sunPosition.value.copy(sun);
    if (u.cloudCoverage) {
      u.cloudCoverage.value = 0.35;
      u.cloudDensity.value = 0.45;
      u.time.value = t * 30;
    }
    const wu = water.material.uniforms;
    wu.time.value = t * 0.6;
    wu.size.value = 2.2;
    wu.sunDirection.value.copy(sun).normalize();
  });
  return (
    <>
      <primitive object={sky} />
      <primitive object={water} />
      <directionalLight position={sun.clone().multiplyScalar(500).toArray()} intensity={2.6} color="#fff4e0" castShadow={false} />
      <hemisphereLight args={["#bfe3ff", "#24506a", 0.9]} />
    </>
  );
};

/* ======================= cable repair ship (bow at +x, waterline y = 0) ======================= */
const windowsTex = () =>
  canvasTex("shipwin", 512, 256, (ctx, w, h) => {
    ctx.fillStyle = "#f3f3ef";
    ctx.fillRect(0, 0, w, h);
    for (let r = 0; r < 4; r++)
      for (let c = 0; c < 16; c++) {
        ctx.fillStyle = "#26323d";
        ctx.fillRect(10 + c * 31, 22 + r * 60, 18, 22);
      }
    ctx.fillStyle = "rgba(0,0,0,0.06)";
    for (let r = 1; r < 4; r++) ctx.fillRect(0, r * 60 + 2, w, 4);
  });
const tankTex = () =>
  canvasTex("tankcoil", 512, 512, (ctx, w, h) => {
    ctx.fillStyle = "#1b1c1e";
    ctx.fillRect(0, 0, w, h);
    for (let r = 60; r < 250; r += 7) {
      ctx.strokeStyle = r % 14 ? "#2d2f31" : "#3a3c3f";
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.arc(w / 2, h / 2, r, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.fillStyle = "#6d7378";
    ctx.beginPath();
    ctx.arc(w / 2, h / 2, 56, 0, Math.PI * 2);
    ctx.fill();
  });

const hullShape = (L: number, B: number) => {
  const s = new THREE.Shape();
  const h = L / 2;
  s.moveTo(-h, -B / 2 + 1.5);
  s.quadraticCurveTo(-h, -B / 2, -h + 2, -B / 2);
  s.lineTo(h - 34, -B / 2);
  s.bezierCurveTo(h - 14, -B / 2, h - 4, -B * 0.22, h, 0);
  s.bezierCurveTo(h - 4, B * 0.22, h - 14, B / 2, h - 34, B / 2);
  s.lineTo(-h + 2, B / 2);
  s.quadraticCurveTo(-h, B / 2, -h, B / 2 - 1.5);
  s.closePath();
  return s;
};

export const CableShip: React.FC<{ position?: [number, number, number]; yaw?: number; roll?: number; pitch?: number }> = ({ position = [0, 0, 0], yaw = 0, roll = 0, pitch = 0 }) => {
  const L = 140;
  const B = 21;
  const geo = useMemo(() => {
    const shape = hullShape(L, B);
    const hull = new THREE.ExtrudeGeometry(shape, { depth: 15, bevelEnabled: false, curveSegments: 24 });
    hull.rotateX(-Math.PI / 2);
    hull.translate(0, -7, 0);
    const deck = new THREE.ShapeGeometry(shape, 24);
    deck.rotateX(-Math.PI / 2);
    const bulwark = new THREE.ExtrudeGeometry(shape, { depth: 1.3, bevelEnabled: false, curveSegments: 24 });
    bulwark.rotateX(-Math.PI / 2);
    return { hull, deck, bulwark };
  }, []);
  const m = useMemo(() => {
    const win = windowsTex().clone();
    win.needsUpdate = true;
    win.wrapS = win.wrapT = THREE.RepeatWrapping;
    const tank = tankTex().clone();
    tank.needsUpdate = true;
    return {
      hull: new THREE.MeshStandardMaterial({ color: "#1e3c5e", roughness: 0.55, metalness: 0.2 }),
      boot: new THREE.MeshStandardMaterial({ color: "#a4302a", roughness: 0.6 }),
      deck: new THREE.MeshStandardMaterial({ color: "#7a8476", roughness: 0.85 }),
      white: new THREE.MeshStandardMaterial({ color: "#f1f1ec", roughness: 0.5 }),
      win: new THREE.MeshStandardMaterial({ map: win, roughness: 0.4 }),
      dark: new THREE.MeshStandardMaterial({ color: "#22303a", roughness: 0.25, metalness: 0.4 }),
      orange: new THREE.MeshStandardMaterial({ color: "#ef7d1a", roughness: 0.5 }),
      blue: new THREE.MeshStandardMaterial({ color: "#1f5fa8", roughness: 0.5 }),
      steel: new THREE.MeshStandardMaterial({ color: "#8c9196", metalness: 0.8, roughness: 0.4 }),
      tank: new THREE.MeshStandardMaterial({ map: tank, roughness: 0.6 }),
    };
  }, []);
  const box = (p: [number, number, number], s: [number, number, number], mat: THREE.Material, key?: string) => (
    <mesh key={key} position={p} material={mat} castShadow receiveShadow>
      <boxGeometry args={s} />
    </mesh>
  );
  return (
    <group position={position} rotation={[roll, yaw, pitch]}>
      <mesh geometry={geo.hull} material={m.hull} castShadow receiveShadow />
      <mesh geometry={geo.hull} material={m.boot} scale={[1.001, 0.12, 1.001]} position={[0, -0.2, 0]} />
      <mesh geometry={geo.deck} material={m.deck} position={[0, 8.02, 0]} receiveShadow />
      <mesh geometry={geo.bulwark} material={m.hull} position={[0, 8, 0]} scale={[1, 1, 1]} />
      <mesh geometry={geo.deck} material={m.deck} position={[0, 8.05, 0]} scale={[0.985, 1, 0.9]} />
      {/* forward superstructure with bridge */}
      {box([30, 15, 0], [30, 14, 17], m.win)}
      {box([30, 22.3, 0], [30.4, 0.6, 17.4], m.white)}
      {box([36, 25.5, 0], [16, 6, 21], m.white)}
      {box([43.6, 25.7, 0], [0.4, 2.2, 20.6], m.dark)}
      {box([36, 28.8, 0], [16.4, 0.6, 21.4], m.white)}
      {/* mast + radar */}
      {box([34, 33, 0], [1, 8, 1], m.white)}
      {box([34, 35.5, 0], [0.6, 0.5, 7], m.dark)}
      {box([34, 31, 0], [4, 0.4, 0.4], m.white)}
      {/* funnel */}
      <mesh position={[14, 20, 0]} material={m.white} castShadow>
        <cylinderGeometry args={[2.6, 3.1, 10, 24]} />
      </mesh>
      <mesh position={[14, 22.8, 0]} material={m.blue}>
        <cylinderGeometry args={[2.66, 2.7, 1.6, 24]} />
      </mesh>
      <mesh position={[14, 25.1, 0]} material={m.dark}>
        <cylinderGeometry args={[2.62, 2.62, 0.3, 24]} />
      </mesh>
      {/* bow sheaves */}
      {[-2.6, 2.6].map((z, i) => (
        <group key={i} position={[69.5, 10.5, z]}>
          <mesh rotation={[Math.PI / 2, 0, 0]} material={m.orange} castShadow>
            <cylinderGeometry args={[2.3, 2.3, 1.0, 32]} />
          </mesh>
          {box([-2.6, -1.5, 0], [4, 3, 1.4], m.orange)}
        </group>
      ))}
      {/* cable tanks on the aft deck */}
      {[-14, -36].map((x, i) => (
        <group key={i} position={[x, 8.1, 0]}>
          <mesh material={m.white} castShadow>
            <cylinderGeometry args={[7.4, 7.4, 2.2, 48, 1, true]} />
          </mesh>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.4, 0]} material={m.tank}>
            <circleGeometry args={[7.3, 48]} />
          </mesh>
        </group>
      ))}
      {/* cable highway along the deck */}
      {box([18, 9.0, 4.5], [104, 0.5, 1.2], m.steel)}
      {/* stern A-frame */}
      <group position={[-66, 8, 0]}>
        {[-7, 7].map((z, i) => (
          <mesh key={i} position={[-1, 7, z]} rotation={[0, 0, 0.22]} material={m.orange} castShadow>
            <boxGeometry args={[1.2, 15, 1.2]} />
          </mesh>
        ))}
        {box([-2.6, 14.2, 0], [1.4, 1.4, 15.4], m.orange)}
        <mesh position={[-2.6, 12.6, 0]} rotation={[Math.PI / 2, 0, 0]} material={m.steel}>
          <cylinderGeometry args={[1.4, 1.4, 0.8, 24]} />
        </mesh>
      </group>
      {/* crane */}
      <group position={[-2, 8, -7]}>
        <mesh position={[0, 2.5, 0]} material={m.orange} castShadow>
          <cylinderGeometry args={[1.4, 1.6, 5, 16]} />
        </mesh>
        <mesh position={[-6, 8, 0]} rotation={[0, 0, 0.75]} material={m.orange} castShadow>
          <boxGeometry args={[1.1, 17, 1.1]} />
        </mesh>
      </group>
      {/* lifeboats */}
      {[-1, 1].map((s) => (
        <mesh key={s} position={[22, 12, s * 9.2]} rotation={[Math.PI / 2, 0, 0]} scale={[1, 1, 0.55]} material={m.orange} castShadow>
          <capsuleGeometry args={[1.2, 5, 6, 12]} />
        </mesh>
      ))}
    </group>
  );
};

/** soft foam around/behind the hull (additive sprite on the water) */
export const Foam: React.FC<{ position: [number, number, number]; length?: number; width?: number; yaw?: number; opacity?: number }> = ({ position, length = 160, width = 40, yaw = 0, opacity = 0.7 }) => {
  const tex = useMemo(
    () =>
      canvasTex("foam", 512, 256, (ctx, w, h) => {
        ctx.clearRect(0, 0, w, h);
        for (let i = 0; i < 2600; i++) {
          const u = rand(i) ** 0.7;
          const spread = 0.12 + u * 0.4;
          const y = h / 2 + (rand(i + 9) - 0.5) * h * spread * 2;
          const x = w * (1 - u);
          const a = (1 - u) * 0.35 * (1 - Math.abs(y - h / 2) / (h * spread + 1));
          ctx.fillStyle = `rgba(255,255,255,${Math.max(0, a)})`;
          ctx.beginPath();
          ctx.ellipse(x, y, 6 + rand(i + 3) * 18, 2 + rand(i + 4) * 4, 0, 0, Math.PI * 2);
          ctx.fill();
        }
      }),
    [],
  );
  return (
    <mesh position={position} rotation={[-Math.PI / 2, 0, yaw]}>
      <planeGeometry args={[length, width]} />
      <meshBasicMaterial map={tex} transparent opacity={opacity} depthWrite={false} />
    </mesh>
  );
};

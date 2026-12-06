import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { useImgTex } from "./DamWorld";
import { rand } from "../theme";

/** black space, soft stars baked in a mip-mapped texture (no shimmering points) */
export const SpaceEnv: React.FC<{ exposure?: number }> = ({ exposure = 1.0 }) => {
  const { gl, scene } = useThree();
  useLayoutEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = exposure;
    scene.environment = null;
    scene.fog = null;
    scene.background = new THREE.Color("#020308");
  }, [gl, scene, exposure]);
  const tex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 4096;
    c.height = 2048;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#020308";
    ctx.fillRect(0, 0, 4096, 2048);
    for (let i = 0; i < 3200; i++) {
      const x = rand(i) * 4096;
      const y = rand(i + 7777) * 2048;
      const b = rand(i + 333) ** 2;
      const r = 0.5 + b * 1.0;
      const g = ctx.createRadialGradient(x, y, 0, x, y, r * 2);
      const a = 0.25 + b * 0.75;
      g.addColorStop(0, `rgba(235,240,255,${a})`);
      g.addColorStop(1, "rgba(235,240,255,0)");
      ctx.fillStyle = g;
      ctx.fillRect(x - r * 2, y - r * 2, r * 4, r * 4);
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    return t;
  }, []);
  return (
    <mesh>
      <sphereGeometry args={[5000, 48, 24]} />
      <meshBasicMaterial map={tex} side={THREE.BackSide} fog={false} toneMapped={false} />
    </mesh>
  );
};

export const latLon = (lat: number, lon: number, r: number) => {
  const phi = THREE.MathUtils.degToRad(lon + 180);
  const th = THREE.MathUtils.degToRad(90 - lat);
  return new THREE.Vector3(-Math.cos(phi) * Math.sin(th) * r, Math.cos(th) * r, Math.sin(phi) * Math.sin(th) * r);
};
export const DAM_LL: [number, number] = [30.82, 111.0];

const atmoMat = () =>
  new THREE.ShaderMaterial({
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.FrontSide,
    uniforms: { c: { value: new THREE.Color("#6fa8ff") } },
    vertexShader: `varying vec3 vN; varying vec3 vP;
      void main(){ vN = normalize(normalMatrix*normal); vec4 mv = modelViewMatrix*vec4(position,1.0); vP = mv.xyz; gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `uniform vec3 c; varying vec3 vN; varying vec3 vP;
      void main(){ float f = 1.0 - abs(dot(normalize(-vP), vN)); f = pow(f, 2.6); gl_FragColor = vec4(c * f * 1.3, f); }`,
  });

/**
 * Earth of radius R. `spin` in radians about its own axis, tilt 23.4deg.
 * children are placed in the spinning frame (so markers stick to the surface).
 */
export const Earth: React.FC<{ R?: number; spin: number; tilt?: boolean; children?: React.ReactNode; axis?: number; axisChildren?: React.ReactNode }> = ({
  R = 100,
  spin,
  tilt = true,
  children,
  axis = 0,
  axisChildren,
}) => {
  const day = useImgTex("tex/earth_atmos_2048.jpg", (t) => {
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 16;
  });
  const nrm = useImgTex("tex/earth_normal_2048.jpg", (t) => (t.anisotropy = 16));
  const spec = useImgTex("tex/earth_specular_2048.jpg");
  const clouds = useImgTex("tex/earth_clouds_1024.png", (t) => {
    t.colorSpace = THREE.SRGBColorSpace;
  });
  const atmo = useMemo(() => atmoMat(), []);
  return (
    <group rotation={[0, 0, tilt ? THREE.MathUtils.degToRad(-23.4) : 0]}>
      {/* axis */}
      {axis > 0 && (
        <mesh>
          <cylinderGeometry args={[R * 0.009, R * 0.009, R * 2.7, 16]} />
          <meshBasicMaterial color="#ffffff" transparent opacity={axis} toneMapped={false} />
        </mesh>
      )}
      {axisChildren}
      <group rotation={[0, spin, 0]}>
        <mesh>
          <sphereGeometry args={[R, 128, 64]} />
          {day && nrm && spec && (
            <meshPhongMaterial map={day} normalMap={nrm} normalScale={new THREE.Vector2(0.85, -0.85)} specularMap={spec} specular={new THREE.Color("#4a5a6a")} shininess={18} />
          )}
        </mesh>
        <mesh rotation={[0, 0.4, 0]}>
          <sphereGeometry args={[R * 1.008, 96, 48]} />
          {clouds && <meshLambertMaterial map={clouds} transparent opacity={0.75} depthWrite={false} />}
        </mesh>
        {children}
      </group>
      <mesh material={atmo}>
        <sphereGeometry args={[R * 1.035, 96, 48]} />
      </mesh>
    </group>
  );
};

/** pulsing ring marker sitting on the globe surface */
export const SurfaceMarker: React.FC<{ R?: number; lat: number; lon: number; t: number; color?: string; size?: number }> = ({
  R = 100,
  lat,
  lon,
  t,
  color = "#ffc21a",
  size = 3,
}) => {
  const p = latLon(lat, lon, R * 1.012);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), p.clone().normalize());
  const pulse = (t * 0.8) % 1;
  return (
    <group position={p} quaternion={q}>
      <mesh>
        <circleGeometry args={[size * 0.45, 32]} />
        <meshBasicMaterial color={color} toneMapped={false} />
      </mesh>
      <mesh>
        <ringGeometry args={[size * (0.8 + pulse * 1.6), size * (1.05 + pulse * 1.6), 48]} />
        <meshBasicMaterial color={color} transparent opacity={1 - pulse} toneMapped={false} depthWrite={false} />
      </mesh>
    </group>
  );
};

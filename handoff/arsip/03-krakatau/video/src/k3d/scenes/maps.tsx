import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Cam, CameraRig, Stage, V3, bin, json, lensFov, path3, project, rnd, smooth, sunDir, tex, usePreload, useT } from "../core";
import { SkySea } from "../sea";

/* ======================================================================= S2 Sunda Strait map (1 u = 100 m) */
type SundaMeta = { grid: [number, number]; size_u: [number, number]; places: Record<string, [number, number]> };
const SUNDA_FILES = ["k3d/sunda_meta.json", "k3d/sunda_h.bin", "k3d/sunda_c.jpg"];
const sm = () => json<SundaMeta>("k3d/sunda_meta.json");
const SZ = 2.5 / 100; // metres -> u with 2.5x vertical exaggeration

let _sea: THREE.DataTexture | null = null;
/** sea colour by depth (satellite look): shallow turquoise -> deep navy */
const sundaSea = () => {
  if (_sea) return _sea;
  const m = sm();
  const h = bin("k3d/sunda_h.bin");
  const [gx, gz] = m.grid;
  const d = new Uint8Array(gx * gz * 4);
  const deep = [10, 38, 62], mid = [18, 70, 96], sh = [40, 122, 128];
  for (let j = 0; j < gz; j++)
    for (let i = 0; i < gx; i++) {
      const v = Math.min(0, h[j * gx + i]);
      const k1 = Math.min(1, -v / 60), k2 = Math.min(1, Math.max(0, (-v - 60) / 900));
      const c = [0, 1, 2].map((q) => (sh[q] + (mid[q] - sh[q]) * k1) * (1 - k2) + deep[q] * k2);
      const o = ((gz - 1 - j) * gx + i) * 4; // plane uv: v = 1 at north (row 0)
      d[o] = c[0];
      d[o + 1] = c[1];
      d[o + 2] = c[2];
      d[o + 3] = 255;
    }
  _sea = new THREE.DataTexture(d, gx, gz);
  _sea.colorSpace = THREE.SRGBColorSpace;
  _sea.magFilter = _sea.minFilter = THREE.LinearFilter;
  _sea.needsUpdate = true;
  return _sea;
};
const SundaSea: React.FC = () => {
  const m = sm();
  return (
    <>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.3, 0]} receiveShadow>
        <planeGeometry args={[m.size_u[0], m.size_u[1]]} />
        <meshStandardMaterial map={sundaSea()} roughness={0.55} metalness={0} envMapIntensity={0.25} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.6, 0]}>
        <planeGeometry args={[60000, 60000]} />
        <meshStandardMaterial color="#0a263e" roughness={0.55} metalness={0} envMapIntensity={0.25} />
      </mesh>
    </>
  );
};

const SundaTerrain: React.FC = () => {
  const m = sm();
  const geo = useMemo(() => {
    const step = 2;
    const [gx, gz] = m.grid;
    const nx = Math.floor((gx - 1) / step) + 1, nz = Math.floor((gz - 1) / step) + 1;
    const g = new THREE.PlaneGeometry((m.size_u[0] * (nx - 1) * step) / (gx - 1), (m.size_u[1] * (nz - 1) * step) / (gz - 1), nx - 1, nz - 1);
    g.rotateX(-Math.PI / 2);
    const h = bin("k3d/sunda_h.bin");
    const pos = g.attributes.position.array as Float32Array;
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) pos[(j * nx + i) * 3 + 1] = Math.max(-6, h[j * step * gx + i * step] * SZ);
    g.computeVertexNormals();
    return g;
  }, [m]);
  return (
    <mesh geometry={geo} receiveShadow castShadow>
      <meshStandardMaterial map={tex("k3d/sunda_c.jpg")} roughness={0.9} metalness={0} envMapIntensity={0.3} />
    </mesh>
  );
};

export const mapCam = (t: number): Cam => {
  const k = sm().places.krakatau;
  const u = smooth(t / 3.75);
  return {
    pos: [k[0] + 120 - 60 * u, 1500 - 1200 * u, k[1] + 900 - 570 * u],
    look: [k[0] + 160 - 160 * u, 0, k[1] + 200 - 200 * u],
    fov: lensFov(30),
  };
};
export const mapPoints = (t: number) => {
  const p = sm().places;
  const c = mapCam(t);
  return {
    krakatau: project([p.krakatau[0], 2, p.krakatau[1]], c),
    sumatra: project([p.telukbetung[0] - 150, 5, p.telukbetung[1] + 120], c),
    jawa: project([p.anyer[0] + 260, 5, p.anyer[1] + 260], c),
  };
};
export const MapScene: React.FC = () => {
  const ok = usePreload(SUNDA_FILES);
  const t = useT();
  if (!ok) return null;
  const cam = mapCam(t);
  const sun = sunDir(45, 90 + 125);
  return (
    <Stage exposure={0.6}>
      <CameraRig cam={cam} near={2} far={90000} />
      <SkySea t={t} sun={sun} water={false} turbidity={2.2} rayleigh={1.1} />
      <SundaSea />
      <SundaTerrain />
    </Stage>
  );
};
/* ======================================================================= globe (R = 100) */
export const R = 100;
export type LL = [number, number];
export const KRA: LL = [105.42, -6.1];
export const ROD: LL = [63.42, -19.72];
export const ll2v = (ll: LL, r = R): THREE.Vector3 => {
  const lo = (ll[0] * Math.PI) / 180, la = (ll[1] * Math.PI) / 180;
  return new THREE.Vector3(Math.cos(la) * Math.cos(lo) * r, Math.sin(la) * r, -Math.cos(la) * Math.sin(lo) * r);
};
const v3 = (v: THREE.Vector3): V3 => [v.x, v.y, v.z];
export const greatCircle = (a: LL, b: LL, n: number) => {
  const A = ll2v(a, 1), B = ll2v(b, 1);
  const w = A.angleTo(B);
  return Array.from({ length: n + 1 }, (_, i) => {
    const s = i / n;
    const p = A.clone().multiplyScalar(Math.sin((1 - s) * w)).add(B.clone().multiplyScalar(Math.sin(s * w))).divideScalar(Math.sin(w));
    return p.normalize();
  });
};
export const smallCircle = (c: LL, ang: number, n: number) => {
  const C = ll2v(c, 1);
  const e1 = new THREE.Vector3(0, 1, 0).cross(C).normalize();
  const e2 = C.clone().cross(e1).normalize();
  return Array.from({ length: n + 1 }, (_, i) => {
    const a = (i / n) * Math.PI * 2;
    return C.clone().multiplyScalar(Math.cos(ang)).add(e1.clone().multiplyScalar(Math.sin(ang) * Math.cos(a))).add(e2.clone().multiplyScalar(Math.sin(ang) * Math.sin(a)));
  });
};
/** project unit-sphere points (lifted slightly) to screen with horizon occlusion: [x, y, visible] */
export const projGlobe = (pts: THREE.Vector3[], cam: Cam, lift = 1.004) =>
  pts.map((p) => {
    const w = p.clone().multiplyScalar(R * lift);
    const toCam = new THREE.Vector3(...cam.pos).sub(w);
    const vis = toCam.dot(p) > 0 ? 1 : 0;
    const s = project(v3(w), cam);
    return [s[0], s[1], vis && s[2] ? 1 : 0] as [number, number, number];
  });

const GLOBE_FILES = ["k3d/earth_c.jpg", "k3d/earth_r.png", "k3d/clouds.png"];

const Space: React.FC = () => {
  const { scene } = useThree();
  useLayoutEffect(() => {
    scene.background = new THREE.Color("#010205");
    scene.environment = null;
    scene.fog = null;
  }, [scene]);
  const geo = useMemo(() => {
    const p: number[] = [];
    for (let i = 0; i < 2500; i++) {
      const th = rnd(i) * Math.PI * 2, ph = Math.acos(2 * rnd(i + 999) - 1);
      p.push(4000 * Math.sin(ph) * Math.cos(th), 4000 * Math.cos(ph), 4000 * Math.sin(ph) * Math.sin(th));
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
    return g;
  }, []);
  return (
    <points geometry={geo}>
      <pointsMaterial color="#a9b4c8" size={1.6} sizeAttenuation={false} />
    </points>
  );
};

const atmoMat = () =>
  new THREE.ShaderMaterial({
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.BackSide,
    uniforms: { c: { value: new THREE.Color("#4f86d9") }, sun: { value: new THREE.Vector3(1, 0, 0) } },
    vertexShader: `varying vec3 vN; varying vec3 vP; varying vec3 vW;
      void main(){ vN = normalize(normalMatrix*normal); vW = normalize((modelMatrix*vec4(position,1.0)).xyz); vec4 mv = modelViewMatrix*vec4(position,1.0); vP = mv.xyz; gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `uniform vec3 c; uniform vec3 sun; varying vec3 vN; varying vec3 vP; varying vec3 vW;
      void main(){ float f = 1.0 - abs(dot(normalize(-vP), vN)); f = pow(f, 4.0); float lit = clamp(dot(vW, sun) * 1.5 + 0.3, 0.0, 1.0);
        gl_FragColor = vec4(c * f * 0.55 * lit, 1.0); }`,
  });

/** ash veil spreading west from Krakatau along the equatorial belt (front in degrees west) */
const veilMat = () =>
  new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { front: { value: 0.1 }, sun: { value: new THREE.Vector3(1, 0, 0) }, kraLon: { value: (KRA[0] * Math.PI) / 180 } },
    vertexShader: `varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `uniform float front; uniform vec3 sun; uniform float kraLon; varying vec3 vP;
      float h(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7))) * 43758.5453); }
      float vn(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
        return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),
                   mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z); }
      void main(){
        float lat = vP.y; float lon = atan(-vP.z, vP.x);
        float west = mod(kraLon - lon + 0.3, 6.28318) - 0.3;
        float edge = 1.0 - smoothstep(front - 0.06, front, west);
        float wob = vn(vec3(vP.x * 5.0, vP.y * 5.0, vP.z * 5.0)) * 0.12;
        float band = 1.0 - smoothstep(0.22 + wob, 0.3 + wob, abs(lat));
        vec3 q = vec3(vP.x * 7.0, vP.y * 16.0, vP.z * 7.0) + vec3(0.0, 0.0, 3.1);
        float n = vn(q) * 0.55 + vn(q * 2.3) * 0.3 + vn(q * 5.1) * 0.15;
        float a = edge * band * mix(0.12, 0.5, smoothstep(0.35, 0.75, n));
        float lit = clamp(dot(vP, sun) * 1.6 + 0.05, 0.0, 1.0);
        gl_FragColor = vec4(vec3(0.55, 0.42, 0.26) * lit, a);
      }`,
  });

const Globe: React.FC<{ t: number; sunLL: LL; veil?: number }> = ({ t, sunLL, veil }) => {
  const sun = ll2v(sunLL, 1).normalize();
  const atmo = useMemo(atmoMat, []);
  const vm = useMemo(veilMat, []);
  useLayoutEffect(() => {
    atmo.uniforms.sun.value.copy(sun);
    vm.uniforms.sun.value.copy(sun);
    if (veil !== undefined) vm.uniforms.front.value = veil;
  });
  return (
    <>
      <directionalLight position={sun.clone().multiplyScalar(1000).toArray()} intensity={3.2} color="#fff6ea" />
      <ambientLight intensity={0.05} color="#8899bb" />
      <mesh>
        <sphereGeometry args={[R, 256, 128]} />
        <meshStandardMaterial map={tex("k3d/earth_c.jpg")} roughnessMap={tex("k3d/earth_r.png", false)} roughness={1} metalness={0} />
      </mesh>
      <mesh rotation={[0, t * 0.004, 0]}>
        <sphereGeometry args={[R * 1.006, 192, 96]} />
        <meshStandardMaterial map={tex("k3d/clouds.png")} transparent depthWrite={false} roughness={1} metalness={0} opacity={0.5} color="#d9dde2" />
      </mesh>
      {veil !== undefined ? (
        <mesh material={vm}>
          <sphereGeometry args={[R * 1.012, 192, 96]} />
        </mesh>
      ) : null}
      <mesh material={atmo}>
        <sphereGeometry args={[R * 1.06, 128, 64]} />
      </mesh>
    </>
  );
};

const camAt = (ll: LL, alt: number): V3 => v3(ll2v(ll, R + alt));
const globeCam = (keys: [number, V3][], look: [number, V3][], t: number): Cam => ({ pos: path3(keys, t), look: path3(look, t), fov: lensFov(70) });

export const rodCam = (t: number) =>
  globeCam(
    [
      [0, camAt([102, -9], 230)],
      [89 / 24, camAt([88, -12], 400)],
      [237 / 24, camAt([84, -13], 430)],
    ],
    [
      [0, v3(ll2v([103, -7]))],
      [89 / 24, v3(ll2v([85, -13]))],
      [237 / 24, v3(ll2v([84, -13]))],
    ],
    t,
  );
export const rodPoints = (t: number) => {
  const c = rodCam(t);
  return {
    krakatau: projGlobe([ll2v(KRA, 1)], c)[0],
    rodrigues: projGlobe([ll2v(ROD, 1)], c)[0],
    arc: projGlobe(greatCircle(KRA, ROD, 96), c),
    reach: projGlobe(smallCircle(KRA, 4780 / 6371, 160), c),
  };
};
export const Rodrigues: React.FC = () => {
  const ok = usePreload(GLOBE_FILES);
  const t = useT();
  if (!ok) return null;
  return (
    <Stage exposure={0.85}>
      <Space />
      <CameraRig cam={rodCam(t)} near={1} far={10000} />
      <Globe t={t} sunLL={[150, 10]} />
    </Stage>
  );
};

export const waveCam = (t: number) =>
  globeCam(
    [
      [0, camAt([108, -4], 600)],
      [112 / 24, camAt([40, 8], 680)],
    ],
    [
      [0, [0, 0, 0]],
      [112 / 24, [0, 0, 0]],
    ],
    t,
  );
export const wavePoints = (t: number) => {
  const u = (t / (112 / 24)) * 1.6;
  const k = u % 2;
  const ang = Math.min(Math.PI - 0.02, Math.max(0.02, (k <= 1 ? k : 2 - k) * Math.PI));
  return { ring: projGlobe(smallCircle(KRA, ang, 180), waveCam(t)) };
};
export const Wave: React.FC = () => {
  const ok = usePreload(GLOBE_FILES);
  const t = useT();
  if (!ok) return null;
  return (
    <Stage exposure={0.85}>
      <Space />
      <CameraRig cam={waveCam(t)} near={1} far={10000} />
      <Globe t={t + 10} sunLL={[130, 15]} />
    </Stage>
  );
};

export const ashCam = (t: number) =>
  globeCam(
    [
      [0, camAt([95, -2], 560)],
      [92 / 24, camAt([60, 2], 580)],
    ],
    [
      [0, [0, 0, 0]],
      [92 / 24, [0, 0, 0]],
    ],
    t,
  );
export const AshGlobe: React.FC = () => {
  const ok = usePreload(GLOBE_FILES);
  const t = useT();
  if (!ok) return null;
  const front = 0.15 + (150 * Math.PI) / 180 * smooth(t / (92 / 24));
  return (
    <Stage exposure={0.85}>
      <Space />
      <CameraRig cam={ashCam(t)} near={1} far={10000} />
      <Globe t={t + 20} sunLL={[125, 10]} veil={front} />
    </Stage>
  );
};

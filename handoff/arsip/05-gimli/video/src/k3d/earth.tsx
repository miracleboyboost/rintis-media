import React, { useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { tex, V3 } from "./core";

export const EARTH_FILES = ["k3d/earth_day.jpg", "k3d/earth_mask.png", "k3d/indo_day.jpg", "k3d/indo_mask.png"];
/** high-detail Indonesia window (deg) */
export const INDO = { lon0: 92, lon1: 144, lat0: -14, lat1: 10 };

/** lon/lat (deg) -> unit vector. +y = north pole, lon 0 on +x, lon 90E on -z (right-handed, east = counter-clockwise seen from north) */
export const ll2v = (lon: number, lat: number, r = 1): V3 => {
  const lo = (lon * Math.PI) / 180, la = (lat * Math.PI) / 180;
  return [r * Math.cos(la) * Math.cos(lo), r * Math.sin(la), -r * Math.cos(la) * Math.sin(lo)];
};

const VS = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
varying vec3 vObj; varying vec3 vN; varying vec3 vW;
void main(){
  vObj = normalize(position);
  vN = normalize(mat3(modelMatrix) * normal);
  vec4 w = modelMatrix * vec4(position, 1.0);
  vW = w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
  #include <logdepthbuf_vertex>
}`;

const FS = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
uniform sampler2D day; uniform sampler2D mask; uniform sampler2D indo; uniform sampler2D indoMask;
uniform vec3 sun; uniform vec4 box; uniform float ambient; uniform float spec;
varying vec3 vObj; varying vec3 vN; varying vec3 vW;
vec3 toLin(vec3 c){ return pow(c, vec3(2.2)); }
void main(){
  #include <logdepthbuf_fragment>
  float lat = asin(clamp(vObj.y, -1.0, 1.0));
  float lon = atan(-vObj.z, vObj.x);
  vec2 uv = vec2(lon / (2.0 * PI) + 0.5, 0.5 + lat / PI);
  vec3 col = toLin(texture2D(day, uv).rgb);
  float water = texture2D(mask, uv).r;
  // detailed Indonesia window, blended in over 1 degree at its edges
  float lonD = degrees(lon), latD = degrees(lat);
  vec2 iuv = vec2((lonD - box.x) / (box.y - box.x), (latD - box.z) / (box.w - box.z));
  float e = min(min(iuv.x, 1.0 - iuv.x) * (box.y - box.x), min(iuv.y, 1.0 - iuv.y) * (box.w - box.z));
  float kI = smoothstep(0.0, 1.0, e);
  if (kI > 0.0) {
    col = mix(col, toLin(texture2D(indo, iuv).rgb), kI);
    water = mix(water, texture2D(indoMask, iuv).r, kI);
  }
  // land grade towards real full-disc imagery (muted olive/brown, not map-green)
  float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
  vec3 land = mix(vec3(lum), col, 0.62) * vec3(0.92, 0.88, 0.80) * 0.85;
  col = mix(land, col, water);
  vec3 N = normalize(vN);
  vec3 V = normalize(cameraPosition - vW);
  float nl = dot(N, sun);
  float lit = smoothstep(-0.06, 0.25, nl) * max(nl, 0.0) + 0.0;
  lit = max(nl, 0.0) * smoothstep(-0.05, 0.12, nl);
  vec3 c = col * (lit * 1.7 + ambient);
  // sun glint on water (sharp, small - no haze)
  vec3 H = normalize(sun + V);
  float g = pow(max(dot(N, H), 0.0), 220.0) * spec * water * step(0.0, nl);
  c += vec3(1.0, 0.97, 0.9) * g;
  gl_FragColor = vec4(c, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/** thin atmosphere rim: blue, only at the very limb, only on the day side (no veil over the surface) */
const AVS = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
varying vec3 vN; varying vec3 vW;
void main(){
  vN = normalize(mat3(modelMatrix) * normal);
  vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
  #include <logdepthbuf_vertex>
}`;
const AFS = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
uniform vec3 sun; uniform float strength;
varying vec3 vN; varying vec3 vW;
void main(){
  #include <logdepthbuf_fragment>
  vec3 N = normalize(vN); vec3 V = normalize(cameraPosition - vW);
  float f = 1.0 - abs(dot(N, V));
  float rim = pow(f, 6.0);
  float day = smoothstep(-0.15, 0.35, dot(N, sun));
  vec3 c = vec3(0.10, 0.30, 0.85) * rim * day * strength;
  gl_FragColor = vec4(c, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export const Earth: React.FC<{
  radius: number;
  pos?: V3;
  /** rotation (rad) about the polar axis, then tilt */
  spin?: number;
  quat?: THREE.Quaternion;
  sun: THREE.Vector3;
  ambient?: number;
  spec?: number;
  atmo?: number;
  segments?: number;
}> = ({ radius, pos = [0, 0, 0], spin = 0, quat, sun, ambient = 0.004, spec = 0.0, atmo = 1, segments = 256 }) => {
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: VS,
        fragmentShader: FS,
        uniforms: {
          day: { value: tex("k3d/earth_day.jpg", false) },
          mask: { value: tex("k3d/earth_mask.png", false) },
          indo: { value: tex("k3d/indo_day.jpg", false) },
          indoMask: { value: tex("k3d/indo_mask.png", false) },
          sun: { value: new THREE.Vector3() },
          box: { value: new THREE.Vector4(INDO.lon0, INDO.lon1, INDO.lat0, INDO.lat1) },
          ambient: { value: 0 },
          spec: { value: 0 },
        },
      }),
    [],
  );
  const amat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: AVS,
        fragmentShader: AFS,
        uniforms: { sun: { value: new THREE.Vector3() }, strength: { value: 1 } },
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        side: THREE.BackSide,
      }),
    [],
  );
  mat.uniforms.sun.value.copy(sun).normalize();
  mat.uniforms.ambient.value = ambient;
  mat.uniforms.spec.value = spec;
  amat.uniforms.sun.value.copy(sun).normalize();
  amat.uniforms.strength.value = atmo;
  const q = quat ?? new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), spin);
  return (
    <group position={pos} quaternion={q}>
      <mesh material={mat}>
        <sphereGeometry args={[radius, segments, segments / 2]} />
      </mesh>
      {atmo > 0 ? (
        <mesh material={amat}>
          <sphereGeometry args={[radius * 1.018, 128, 64]} />
        </mesh>
      ) : null}
    </group>
  );
};

/** quaternion that rotates the globe so that (lon, lat) faces the direction `dir` (world) with north up-ish */
export const faceQuat = (lon: number, lat: number, dir: THREE.Vector3, up = new THREE.Vector3(0, 1, 0)) => {
  const p = new THREE.Vector3(...ll2v(lon, lat)).normalize();
  const n = new THREE.Vector3(0, 1, 0);
  // local frame at the point
  const eastL = new THREE.Vector3().crossVectors(n, p).normalize();
  const northL = new THREE.Vector3().crossVectors(p, eastL).normalize();
  const mL = new THREE.Matrix4().makeBasis(eastL, northL, p);
  const d = dir.clone().normalize();
  const eastW = new THREE.Vector3().crossVectors(up, d).normalize();
  const northW = new THREE.Vector3().crossVectors(d, eastW).normalize();
  const mW = new THREE.Matrix4().makeBasis(eastW, northW, d);
  const r = mW.multiply(mL.transpose());
  return new THREE.Quaternion().setFromRotationMatrix(r);
};

/** black space environment with a faint earth-coloured lower hemisphere, for reflections on spacecraft */
export const useSpaceEnv = (earthDir: THREE.Vector3, earthSize = 0.35, strength = 0.35) => {
  const { gl } = useThree();
  return useMemo(() => {
    const s = new THREE.Scene();
    const m = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      uniforms: { ed: { value: earthDir.clone().normalize() }, sz: { value: earthSize }, k: { value: strength } },
      vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
      fragmentShader: `uniform vec3 ed; uniform float sz; uniform float k; varying vec3 vD;
        void main(){ float a = dot(normalize(vD), ed); float e = smoothstep(1.0 - sz, 1.0 - sz * 0.8, a);
        vec3 c = mix(vec3(0.0), vec3(0.05, 0.11, 0.22), e) * k; gl_FragColor = vec4(c, 1.0); }`,
    });
    s.add(new THREE.Mesh(new THREE.SphereGeometry(10, 64, 32), m));
    const pm = new THREE.PMREMGenerator(gl);
    const rt = pm.fromScene(s, 0);
    pm.dispose();
    return rt.texture;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gl, earthDir.x, earthDir.y, earthDir.z, earthSize, strength]);
};

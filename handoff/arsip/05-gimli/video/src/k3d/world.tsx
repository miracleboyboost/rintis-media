import React, { useMemo } from "react";
import * as THREE from "three";
import { tex } from "./core";

/**
 * Textured ground for the aerial shots. World units: metres, north = -z, east = +x.
 * The texture covers [-half, half] km around its centre; `center` places that centre in the world.
 * Earth curvature is applied in the vertex shader (drop = d^2 / 2R), so the horizon dips like it really does at altitude.
 * Aerial perspective tints distance toward a saturated sky blue (never white).
 */
const VS = `
#include <common>
#include <logdepthbuf_pars_vertex>
uniform vec3 camPos; uniform float curv;
varying vec3 vW; varying float vDist;
void main(){
  vec4 w = modelMatrix * vec4(position, 1.0);
  vec2 d = w.xz - camPos.xz;
  w.y -= curv * dot(d, d) / (2.0 * 6371000.0);
  vW = w.xyz;
  vDist = length(w.xyz - camPos);
  gl_Position = projectionMatrix * viewMatrix * w;
#include <logdepthbuf_vertex>
}`;
const FS = `
#include <logdepthbuf_pars_fragment>
uniform sampler2D map; uniform vec3 center; uniform float halfSize; uniform vec3 haze; uniform float hazeDist; uniform float light;
uniform vec3 tint; uniform float detail; uniform float hazeMax;
varying vec3 vW; varying float vDist;
float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
void main(){
#include <logdepthbuf_fragment>
  vec2 q = vW.xz - center.xz;
  vec2 uv = vec2(0.5 + q.x / (2.0 * halfSize), 0.5 + q.y / (2.0 * halfSize));
  uv.y = 1.0 - uv.y;
  vec3 c = texture2D(map, uv).rgb;
  // fine detail so the texture never looks smeared up close; fades with distance (no shimmer)
  float px = vDist * 0.0012;
  float fade = clamp(1.0 - px / 40.0, 0.0, 1.0);
  float n = vn(vW.xz / 38.0) * 0.55 + vn(vW.xz / 9.0) * 0.45;
  c *= mix(1.0, 0.82 + 0.36 * n, detail * fade);
  c *= light * tint;
  float a = 1.0 - exp(-vDist / hazeDist);
  c = mix(c, haze, clamp(a, 0.0, hazeMax));
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

export const Ground: React.FC<{
  file: string;
  half: number; // km
  center: [number, number, number]; // world position of the texture centre (m)
  camPos: [number, number, number];
  haze: string;
  hazeDist: number;
  hazeMax?: number;
  light?: number;
  tint?: string;
  size?: number; // m
  curv?: number;
  detail?: number;
}> = ({ file, half, center, camPos, haze, hazeDist, hazeMax = 0.9, light = 1, tint = "#ffffff", size = 1.2e6, curv = 1, detail = 1 }) => {
  const mat = useMemo(() => {
    const t = tex(file);
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    t.anisotropy = 16;
    t.needsUpdate = true;
    return new THREE.ShaderMaterial({
      vertexShader: VS,
      fragmentShader: FS,
      uniforms: {
        map: { value: t },
        center: { value: new THREE.Vector3() },
        halfSize: { value: half * 1000 },
        haze: { value: new THREE.Color(haze) },
        hazeDist: { value: hazeDist },
        hazeMax: { value: hazeMax },
        light: { value: light },
        tint: { value: new THREE.Color(tint) },
        camPos: { value: new THREE.Vector3() },
        curv: { value: curv },
        detail: { value: detail },
      },
    });
  }, [file, half, haze, hazeDist, hazeMax, light, tint, curv, detail]);
  mat.uniforms.center.value.set(...center);
  mat.uniforms.camPos.value.set(...camPos);
  return (
    <mesh material={mat} rotation={[-Math.PI / 2, 0, 0]} position={[camPos[0], center[1], camPos[2]]} frustumCulled={false} renderOrder={0}>
      <planeGeometry args={[size, size, 256, 256]} />
    </mesh>
  );
};

import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { V3, clamp01, rnd, smooth, tex } from "./core";

export const SMOKE_FILES = ["F", "T", "L", "R", "B"].map((k) => `k3d/smoke_${k}.png`);

/** one billboard puff (world units). dark 0 = light grey ash, 1 = dark ash. glow = inner fire glow */
export type Puff = { p: V3; r: number; rot: number; cell: number; a: number; dark?: number; glow?: number };

const VS = /* glsl */ `
attribute vec3 iPos; attribute float iSize; attribute float iRot; attribute float iCell; attribute float iA; attribute float iDark; attribute float iGlow;
varying vec2 vUv; varying vec3 vR; varying vec3 vU; varying vec3 vF; varying float vA; varying float vDark; varying float vGlow; varying float vDist; varying vec2 vLocal;
void main(){
  vec3 right = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
  vec3 up = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
  float c = cos(iRot), s = sin(iRot);
  vec3 ax = right * c + up * s;
  vec3 ay = -right * s + up * c;
  vec3 wp = iPos + (ax * position.x + ay * position.y) * iSize * 1.75;
  vR = ax; vU = ay; vF = normalize(cameraPosition - iPos);
  float col = mod(iCell, 4.0), row = floor(iCell / 4.0);
  vec2 q = position.xy + 0.5;
  vUv = vec2((col + q.x) / 4.0, 1.0 - (row + 1.0 - q.y) / 2.0);
  vLocal = q;
  vA = iA; vDark = iDark; vGlow = iGlow;
  vec4 mv = viewMatrix * vec4(wp, 1.0);
  vDist = -mv.z;
  gl_Position = projectionMatrix * mv;
}`;

const FS = /* glsl */ `
uniform sampler2D tF; uniform sampler2D tT; uniform sampler2D tL; uniform sampler2D tR; uniform sampler2D tB;
uniform vec3 sun; uniform vec3 sunColor; uniform vec3 ambient; uniform vec3 albedo; uniform vec3 albedoDark;
uniform float lightK; uniform float erode; uniform vec3 glowColor; uniform vec3 hazeColor; uniform float hazeDist; uniform float hazeMax;
varying vec2 vUv; varying vec3 vR; varying vec3 vU; varying vec3 vF; varying float vA; varying float vDark; varying float vGlow; varying float vDist; varying vec2 vLocal;
void main(){
  vec4 F = texture2D(tF, vUv);
  // crisp edge: thin translucent fringes over the HDR sky turn saturated blue after tone mapping
  // fading puffs erode from the rim inwards instead of turning see-through (see-through smoke over blue sky reads as blue blobs)
  float thr = mix(mix(0.98, 0.02, vA), 0.02, 1.0 - erode);
  float a = smoothstep(thr, thr + 0.38, F.a) * mix(vA, 1.0, erode);
  // keep cell borders clean
  vec2 e = min(vLocal, 1.0 - vLocal);
  a *= smoothstep(0.0, 0.04, min(e.x, e.y));
  if (a < 0.003) discard;
  float r = dot(sun, vR), u = dot(sun, vU), f = dot(sun, vF);
  // baked passes used as luminance only (the bake can carry a blue world tint at thin edges)
  const vec3 LW = vec3(0.299, 0.587, 0.114);
  vec3 L = vec3(dot(texture2D(tL, vUv).rgb, LW)), R = vec3(dot(texture2D(tR, vUv).rgb, LW)), T = vec3(dot(texture2D(tT, vUv).rgb, LW)), B = vec3(dot(texture2D(tB, vUv).rgb, LW));
  F.rgb = vec3(dot(F.rgb, LW));
  vec3 light = (r > 0.0 ? R : L) * r * r + (u > 0.0 ? T : 0.35 * (L + R) * 0.5) * u * u + (f > 0.0 ? F.rgb : B) * f * f;
  vec3 alb = mix(albedo, albedoDark, vDark);
  float sky = mix(0.45, 1.0, clamp(T.g / 0.8, 0.0, 1.0));
  vec3 col = alb * (sunColor * light * lightK + ambient * sky);
  col += glowColor * vGlow * (1.0 - clamp((T.g + F.g), 0.0, 1.0));
  float hz = (1.0 - exp(-vDist / hazeDist)) * hazeMax;
  col = mix(col, hazeColor, hz);
  gl_FragColor = vec4(col, a);
}`;

export type SmokeLook = {
  sun: THREE.Vector3;
  sunColor?: string;
  ambient?: string;
  /** 1 = fading puffs erode from the rim (default), 0 = plain alpha fade */
  erode?: number;
  albedo?: string;
  albedoDark?: string;
  lightK?: number;
  glowColor?: string;
  hazeColor?: string;
  hazeDist?: number;
  hazeMax?: number;
};

/** instanced, depth-sorted billboard puffs. camPos is needed for sorting (back to front). */
export const Smoke: React.FC<{ puffs: Puff[]; camPos: V3; look: SmokeLook; max?: number; renderOrder?: number }> = ({ puffs, camPos, look, max = 600, renderOrder = 10 }) => {
  const { geo, mat, attrs } = useMemo(() => {
    const base = new THREE.PlaneGeometry(1, 1);
    const g = new THREE.InstancedBufferGeometry();
    g.index = base.index;
    g.setAttribute("position", base.attributes.position);
    g.setAttribute("uv", base.attributes.uv);
    const mk = (n: number) => new THREE.InstancedBufferAttribute(new Float32Array(max * n), n);
    const at = { iPos: mk(3), iSize: mk(1), iRot: mk(1), iCell: mk(1), iA: mk(1), iDark: mk(1), iGlow: mk(1) };
    for (const [k, v] of Object.entries(at)) {
      v.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute(k, v);
    }
    const m = new THREE.ShaderMaterial({
      vertexShader: VS,
      fragmentShader: process.env.REMOTION_SMOKETEST ? FS.replace("gl_FragColor = vec4(col, a);", "gl_FragColor = vec4(0.0, 0.0, 0.0, a);") : FS,
      transparent: true,
      depthWrite: false,
      uniforms: {
        tF: { value: tex("k3d/smoke_F.png") },
        tT: { value: tex("k3d/smoke_T.png") },
        tL: { value: tex("k3d/smoke_L.png") },
        tR: { value: tex("k3d/smoke_R.png") },
        tB: { value: tex("k3d/smoke_B.png") },
        sun: { value: new THREE.Vector3() },
        sunColor: { value: new THREE.Color() },
        ambient: { value: new THREE.Color() },
        albedo: { value: new THREE.Color() },
        albedoDark: { value: new THREE.Color() },
        lightK: { value: 1 },
        erode: { value: 1 },
        glowColor: { value: new THREE.Color() },
        hazeColor: { value: new THREE.Color() },
        hazeDist: { value: 1e9 },
        hazeMax: { value: 0 },
      },
    });
    return { geo: g, mat: m, attrs: at };
  }, [max]);
  useLayoutEffect(() => {
    const u = mat.uniforms;
    u.sun.value.copy(look.sun).normalize();
    u.sunColor.value.set(look.sunColor ?? "#fff2e0");
    u.ambient.value.set(look.ambient ?? "#5c6166");
    u.albedo.value.set(look.albedo ?? "#a39b90");
    u.albedoDark.value.set(look.albedoDark ?? "#3c3833");
    u.lightK.value = look.lightK ?? 2.2;
    u.erode.value = look.erode ?? 1;
    u.glowColor.value.set(look.glowColor ?? "#ff5a14");
    u.hazeColor.value.set(look.hazeColor ?? "#9fb3c4");
    u.hazeDist.value = look.hazeDist ?? 1e9;
    u.hazeMax.value = look.hazeMax ?? 0;
    const cp = new THREE.Vector3(...camPos);
    const vis = puffs.filter((p) => p.a > 0.003 && p.r > 0.01).slice(0, max);
    vis.sort((a, b) => cp.distanceToSquared(new THREE.Vector3(...b.p)) - cp.distanceToSquared(new THREE.Vector3(...a.p)));
    vis.forEach((p, i) => {
      attrs.iPos.setXYZ(i, ...p.p);
      attrs.iSize.setX(i, p.r);
      attrs.iRot.setX(i, p.rot);
      attrs.iCell.setX(i, p.cell);
      attrs.iA.setX(i, p.a);
      attrs.iDark.setX(i, p.dark ?? 0);
      attrs.iGlow.setX(i, p.glow ?? 0);
    });
    for (const v of Object.values(attrs)) v.needsUpdate = true;
    geo.instanceCount = vis.length;
  });
  return <mesh geometry={geo} material={mat} frustumCulled={false} renderOrder={renderOrder} />;
};

/* ------------------------------------------------------------------ puff generators */
/**
 * Eruption column: every puff is born at the vent and travels up to its place while expanding (no puffs popping up in
 * the sky). Returns the puffs at time t (seconds).
 */
export const column = (o: {
  t: number;
  vent: V3;
  height: number;
  radius: number;
  t0: number;
  rise: number;
  n: number;
  seed: number;
  spread?: number;
  drift?: V3;
  dark?: number;
  umbrella?: number;
  glow?: number;
}): Puff[] => {
  const { t, vent, height, radius, t0, rise, n, seed, spread = 0.7, drift = [0, 0, 0], dark = 0, umbrella = 0, glow = 0 } = o;
  const out: Puff[] = [];
  for (let i = 0; i < n; i++) {
    const s = seed * 1000 + i * 7;
    const u = Math.min(1, i / (n - 1) + (rnd(s) - 0.5) * 0.06);
    const tb = t0 + u * rise * 0.35;
    const ta = t0 + u * rise;
    if (t < tb) continue;
    const k = smooth((t - tb) / Math.max(0.05, ta - tb));
    const ang = rnd(s + 1) * Math.PI * 2;
    const rad = radius * spread * (0.25 + 0.75 * u) * Math.sqrt(rnd(s + 2));
    const top = umbrella > 0 ? smooth((u - 0.82) / 0.18) : 0;
    const spreadTop = top * umbrella * radius * 2.2 * rnd(s + 3);
    const target: V3 = [
      vent[0] + Math.cos(ang) * (rad + spreadTop),
      vent[1] + u * height - top * radius * 0.3,
      vent[2] + Math.sin(ang) * (rad + spreadTop),
    ];
    const kk = Math.pow(k, 0.75);
    const age = Math.max(0, t - ta);
    const r = radius * (0.42 + 0.7 * u + 0.5 * top) * (0.3 + 0.7 * k) * (1 + 0.035 * age) * (0.85 + 0.3 * rnd(s + 4));
    out.push({
      p: [vent[0] + (target[0] - vent[0]) * kk + drift[0] * age, vent[1] + (target[1] - vent[1]) * kk + drift[1] * age, vent[2] + (target[2] - vent[2]) * kk + drift[2] * age],
      r,
      rot: rnd(s + 5) * 6.28 + age * 0.04 * (rnd(s + 6) - 0.5),
      cell: Math.floor(rnd(s + 7) * 8),
      a: clamp01((t - tb) * 6),
      dark: Math.min(1, dark * (0.7 + 0.6 * rnd(s + 8)) * (1 - 0.5 * u)),
      glow: glow * (1 - u) * (1 - clamp01(age / 2.5)),
    });
  }
  return out;
};

/** static or slowly drifting cluster (e.g. a distant column or steam), all present from the start */
export const cluster = (o: { t: number; pts: { p: V3; r: number }[]; seed: number; drift?: V3; grow?: number; dark?: number; a?: number }): Puff[] =>
  o.pts.map((q, i) => {
    const s = o.seed * 1000 + i * 11;
    const d = o.drift ?? [0, 0, 0];
    return {
      p: [q.p[0] + d[0] * o.t, q.p[1] + d[1] * o.t, q.p[2] + d[2] * o.t],
      r: q.r * (1 + (o.grow ?? 0.02) * o.t),
      rot: rnd(s) * 6.28 + o.t * 0.03 * (rnd(s + 1) - 0.5),
      cell: Math.floor(rnd(s + 2) * 8),
      a: o.a ?? 1,
      dark: (o.dark ?? 0) * (0.7 + 0.6 * rnd(s + 3)),
    };
  });

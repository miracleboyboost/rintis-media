import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { puffTex } from "./Tex";
import { rand } from "../theme";

/*
  Deterministic billboard particles (smoke, steam, dust, flame).
  Every particle's state is a pure function of time => identical frames on every render, no popping:
  particles fade in from 0 and fade out to 0 across their cycle.
*/

export type Emitter = { p: [number, number, number]; r?: number; n?: number; size?: number; rise?: number; life?: number; seed?: number; start?: number; dur?: number; amount?: number };

const vs = `
  attribute float aAlpha; attribute float aRot; attribute float aHeat;
  varying vec2 vUv; varying float vA; varying float vH; varying float vFog;
  uniform float fogNear; uniform float fogFar;
  void main(){
    vUv = uv; vA = aAlpha; vH = aHeat;
    vec4 c = modelViewMatrix * instanceMatrix * vec4(0.0,0.0,0.0,1.0);
    float s = length(vec3(instanceMatrix[0].xyz));
    float cr = cos(aRot), sr = sin(aRot);
    vec2 q = vec2(position.x*cr - position.y*sr, position.x*sr + position.y*cr) * s;
    c.xy += q;
    vFog = smoothstep(fogNear, fogFar, -c.z);
    gl_Position = projectionMatrix * c;
  }`;
const fs = `
  uniform sampler2D map; uniform vec3 col; uniform vec3 hot; uniform vec3 fogCol; uniform float additive;
  varying vec2 vUv; varying float vA; varying float vH; varying float vFog;
  void main(){
    float a = texture2D(map, vUv).r * vA;
    vec3 c = mix(col, hot, vH);
    c = mix(c, fogCol, vFog * (1.0 - additive));
    a *= (1.0 - vFog * 0.85);
    if (a < 0.002) discard;
    gl_FragColor = additive > 0.5 ? vec4(c * a, 1.0) : vec4(c, a);
  }`;

export const Particles: React.FC<{
  t: number;
  emitters: Emitter[];
  color?: string;
  hot?: string;
  heat?: number;
  opacity?: number;
  wind?: [number, number, number];
  additive?: boolean;
  fogColor?: string;
  fogNear?: number;
  fogFar?: number;
  grow?: number;
  clip?: THREE.Plane[] | null;
}> = ({ t, emitters, color = "#d9dadb", hot = "#ff8a3a", heat = 0, opacity = 0.5, wind = [1.2, 0, 0.4], additive = false, fogColor = "#c9cfd3", fogNear = 250, fogFar = 2600, grow = 1.6, clip = null }) => {
  const total = emitters.reduce((s, e) => s + (e.n ?? 14), 0);
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(1, 1);
    g.setAttribute("aAlpha", new THREE.InstancedBufferAttribute(new Float32Array(total), 1));
    g.setAttribute("aRot", new THREE.InstancedBufferAttribute(new Float32Array(total), 1));
    g.setAttribute("aHeat", new THREE.InstancedBufferAttribute(new Float32Array(total), 1));
    return g;
  }, [total]);
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: vs,
        fragmentShader: fs,
        transparent: true,
        depthWrite: false,
        blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
        toneMapped: false,
        clippingPlanes: clip,
        uniforms: {
          map: { value: puffTex() },
          col: { value: new THREE.Color(color) },
          hot: { value: new THREE.Color(hot) },
          fogCol: { value: new THREE.Color(fogColor) },
          fogNear: { value: fogNear },
          fogFar: { value: fogFar },
          additive: { value: additive ? 1 : 0 },
        },
      }),
    [additive, color, hot, fogColor, fogNear, fogFar, clip],
  );
  const ref = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    const im = ref.current;
    if (!im) return;
    const A = geo.getAttribute("aAlpha") as THREE.InstancedBufferAttribute;
    const R = geo.getAttribute("aRot") as THREE.InstancedBufferAttribute;
    const H = geo.getAttribute("aHeat") as THREE.InstancedBufferAttribute;
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    let k = 0;
    emitters.forEach((e, ei) => {
      const n = e.n ?? 14;
      const life = e.life ?? 7;
      const sz = e.size ?? 3;
      const rise = e.rise ?? 1.6;
      const r = e.r ?? 0.6;
      const sd = (e.seed ?? ei) * 101.3;
      const amt = e.amount ?? 1;
      for (let i = 0; i < n; i++) {
        const off = rand(sd + i * 7.7);
        let age: number;
        let on = 1;
        if (e.start !== undefined) {
          // one-shot burst: all puffs born within the first 0.4 s
          const tt = t - e.start - off * 0.4;
          age = tt / life;
          if (tt < 0 || age >= 1) on = 0;
          if (e.dur !== undefined) on *= 1;
        } else {
          age = (((t / life + i / n + off * 0.37) % 1) + 1) % 1;
        }
        age = Math.max(0, Math.min(0.999, age));
        const jx = (rand(sd + i * 3.1) - 0.5) * 2 * r;
        const jz = (rand(sd + i * 5.3) - 0.5) * 2 * r;
        const swirl = Math.sin(age * 5 + i) * r * 0.4;
        const ae = age * life;
        const pos = new THREE.Vector3(
          e.p[0] + jx + wind[0] * ae + swirl,
          e.p[1] + rise * ae * (1 - age * 0.35) + wind[1] * ae,
          e.p[2] + jz + wind[2] * ae,
        );
        const s = sz * (0.45 + age * grow) * (0.8 + rand(sd + i) * 0.4);
        m.compose(pos, q, new THREE.Vector3(s, s, s));
        im.setMatrixAt(k, m);
        const fin = Math.min(1, age / 0.12);
        const fout = Math.pow(1 - age, 1.4);
        A.setX(k, on * amt * opacity * fin * fout * (0.7 + rand(sd + i * 2) * 0.3));
        R.setX(k, rand(sd + i * 9) * 6.28 + age * (rand(sd + i) - 0.5) * 1.5);
        H.setX(k, heat * Math.max(0, 1 - age * 2.2));
        k++;
      }
    });
    im.instanceMatrix.needsUpdate = true;
    A.needsUpdate = true;
    R.needsUpdate = true;
    H.needsUpdate = true;
  });
  return <instancedMesh ref={ref} args={[geo, mat, total]} frustumCulled={false} renderOrder={5} />;
};

/** soft emissive ground glow (fire under cracks / pit) */
export const Glow: React.FC<{ p: [number, number, number]; r: number; color?: string; a?: number; clip?: THREE.Plane[] | null }> = ({ p, r, color = "#ff7a2a", a = 1, clip = null }) => {
  const mat = useMemo(() => {
    const m = new THREE.MeshBasicMaterial({ color, alphaMap: puffTex(), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, clippingPlanes: clip, polygonOffset: true, polygonOffsetFactor: -4 });
    return m;
  }, [color, clip]);
  mat.opacity = a;
  return (
    <mesh position={p} rotation={[-Math.PI / 2, 0, 0]} material={mat} renderOrder={4}>
      <planeGeometry args={[r * 2, r * 2]} />
    </mesh>
  );
};

import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { bin, json, rnd, tex } from "./core";

export type KrkMeta = {
  crop_px: number[];
  center_u: [number, number];
  size_u: [number, number];
  grid: [number, number];
  places: Record<string, [number, number]>;
  before_coast: [number, number][][];
};
export const KRK_FILES = (states: string[]) => ["k3d/krk_meta.json", ...states.flatMap((s) => [`k3d/krk_h_${s}.bin`, `k3d/krk_c_${s}.jpg`, `k3d/krk_s_${s}.png`])];
export const VEX = 1.15; // vertical exaggeration (same as the Blender build)
export const krk = () => json<KrkMeta>("k3d/krk_meta.json");
/** shallow-water mask rect (x0, z0, w, h) in world units for SkySea */
export const krkRect = (): [number, number, number, number] => {
  const m = krk();
  return [m.center_u[0] - m.size_u[0] / 2, m.center_u[1] - m.size_u[1] / 2, m.size_u[0], m.size_u[1]];
};
/** terrain height (u) at world x,z for a state (bilinear) */
export const krkHeight = (state: string, x: number, z: number) => {
  const m = krk();
  const h = bin(`k3d/krk_h_${state}.bin`);
  const [gx, gz] = m.grid;
  const fx = ((x - (m.center_u[0] - m.size_u[0] / 2)) / m.size_u[0]) * gx - 0.5;
  const fz = ((z - (m.center_u[1] - m.size_u[1] / 2)) / m.size_u[1]) * gz - 0.5;
  const ix = Math.max(0, Math.min(gx - 2, Math.floor(fx))), iz = Math.max(0, Math.min(gz - 2, Math.floor(fz)));
  const ax = Math.min(1, Math.max(0, fx - ix)), az = Math.min(1, Math.max(0, fz - iz));
  const g = (i: number, j: number) => h[j * gx + i];
  const v = (g(ix, iz) * (1 - ax) + g(ix + 1, iz) * ax) * (1 - az) + (g(ix, iz + 1) * (1 - ax) + g(ix + 1, iz + 1) * ax) * az;
  return (v / 10) * VEX;
};

let _bump: THREE.DataTexture | null = null;
const bumpTex = () => {
  if (_bump) return _bump;
  const N = 256;
  const d = new Uint8Array(N * N * 4);
  // tileable value noise, 3 octaves
  const grid = (f: number, s: number) => {
    const g = Array.from({ length: f * f }, (_, i) => rnd(i * 7.3 + s));
    return (x: number, y: number) => {
      const X = (x / N) * f, Y = (y / N) * f;
      const xi = Math.floor(X), yi = Math.floor(Y);
      const xf = X - xi, yf = Y - yi;
      const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
      const a = g[(yi % f) * f + (xi % f)], b = g[(yi % f) * f + ((xi + 1) % f)];
      const c = g[((yi + 1) % f) * f + (xi % f)], e = g[((yi + 1) % f) * f + ((xi + 1) % f)];
      return a + (b - a) * u + (c - a) * v + (a - b - c + e) * u * v;
    };
  };
  const o = [grid(8, 1), grid(16, 2), grid(32, 3), grid(64, 4)];
  for (let y = 0; y < N; y++)
    for (let x = 0; x < N; x++) {
      const v = o[0](x, y) * 0.4 + o[1](x, y) * 0.3 + o[2](x, y) * 0.2 + o[3](x, y) * 0.1;
      const i = (y * N + x) * 4;
      d[i] = d[i + 1] = d[i + 2] = v * 255;
      d[i + 3] = 255;
    }
  _bump = new THREE.DataTexture(d, N, N);
  _bump.wrapS = _bump.wrapT = THREE.RepeatWrapping;
  _bump.repeat.set(220, 220);
  _bump.needsUpdate = true;
  return _bump;
};

/**
 * Krakatau terrain from the real DEM. `a` = base state, optional `b` = morph target state, `k` = morph amount 0..1.
 * Colour maps blend with the morph.
 */
export const Terrain: React.FC<{ a: string; b?: string; k?: number; step?: number; tint?: string }> = ({ a, b, k = 0, step = 1, tint }) => {
  const m = krk();
  const geo = useMemo(() => {
    const [gx, gz] = m.grid;
    const nx = Math.floor((gx - 1) / step) + 1, nz = Math.floor((gz - 1) / step) + 1;
    const g = new THREE.PlaneGeometry(m.size_u[0] * ((nx - 1) * step) / (gx - 1), m.size_u[1] * ((nz - 1) * step) / (gz - 1), nx - 1, nz - 1);
    g.rotateX(-Math.PI / 2);
    g.translate(m.center_u[0], 0, m.center_u[1]);
    const fill = (state: string) => {
      const h = bin(`k3d/krk_h_${state}.bin`);
      const pos = new Float32Array(g.attributes.position.array as Float32Array);
      for (let j = 0; j < nz; j++)
        for (let i = 0; i < nx; i++) pos[(j * nx + i) * 3 + 1] = (h[j * step * gx + i * step] / 10) * VEX;
      return pos;
    };
    g.setAttribute("position", new THREE.BufferAttribute(fill(a), 3));
    g.computeVertexNormals();
    if (b) {
      const tmp = new THREE.BufferGeometry();
      tmp.setAttribute("position", new THREE.BufferAttribute(fill(b), 3));
      tmp.setIndex(g.index);
      tmp.computeVertexNormals();
      g.morphAttributes.position = [tmp.attributes.position];
      g.morphAttributes.normal = [tmp.attributes.normal];
      g.morphTargetsRelative = false;
    }
    return g;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [a, b, step]);
  const mat = useMemo(() => {
    const mt = new THREE.MeshStandardMaterial({ map: tex(`k3d/krk_c_${a}.jpg`), roughness: 0.92, metalness: 0, bumpMap: bumpTex(), bumpScale: 0.35, color: tint ?? "#ffffff" });
    mt.envMapIntensity = 0.4;
    if (b) {
      const mapB = tex(`k3d/krk_c_${b}.jpg`);
      mt.onBeforeCompile = (sh) => {
        sh.uniforms.mapB = { value: mapB };
        sh.uniforms.mixK = { value: 0 };
        mt.userData.sh = sh;
        sh.fragmentShader = sh.fragmentShader
          .replace("#include <map_pars_fragment>", "#include <map_pars_fragment>\nuniform sampler2D mapB; uniform float mixK;")
          .replace(
            "#include <map_fragment>",
            `#ifdef USE_MAP
              vec4 sampledDiffuseColor = mix(texture2D( map, vMapUv ), texture2D( mapB, vMapUv ), mixK);
              diffuseColor *= sampledDiffuseColor;
            #endif`,
          );
      };
    }
    return mt;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [a, b]);
  const ref = React.useRef<THREE.Mesh>(null);
  useLayoutEffect(() => {
    if (ref.current && b) {
      ref.current.morphTargetInfluences = [k];
      const sh = mat.userData.sh;
      if (sh) sh.uniforms.mixK.value = Math.min(1, Math.max(0, (k - 0.15) / 0.7));
    }
  });
  return <mesh ref={ref} geometry={geo} material={mat} castShadow receiveShadow />;
};

import { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { staticFile, useDelayRender } from "remotion";

/* async image textures, loaded once and blocked on via delayRender */
const loaded: Record<string, Promise<THREE.Texture>> = {};
const loadTex = (file: string) => {
  if (!loaded[file]) loaded[file] = new Promise((res, rej) => new THREE.TextureLoader().load(staticFile(file), res, undefined, rej));
  return loaded[file];
};
const TEXC: Record<string, THREE.Texture> = {};
const ALL_TEX = ["tex/earth_atmos_2048.jpg", "tex/earth_normal_2048.jpg", "tex/earth_specular_2048.jpg", "tex/earth_clouds_1024.png"];

/** call in the DOM part of a scene (outside the canvas) so delayRender really blocks */
export const usePreloadTex = () => {
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => (ALL_TEX.every((f) => TEXC[f]) ? null : delayRender("textures")));
  const [, force] = useState(0);
  useEffect(() => {
    if (handle === null) return;
    Promise.all(ALL_TEX.map((f) => loadTex(f).then((t) => (TEXC[f] = t))))
      .then(() => {
        force(1);
        requestAnimationFrame(() => requestAnimationFrame(() => continueRender(handle)));
      })
      .catch((e) => cancelRender(e));
  }, [handle, continueRender, cancelRender]);
};

export const useImgTex = (file: string, setup?: (t: THREE.Texture) => void) => {
  const base = TEXC[file];
  return useMemo(() => {
    if (!base) return null;
    const c = base.clone();
    c.needsUpdate = true;
    setup?.(c);
    return c;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [base]);
};

/* deterministic value noise / fbm for canvas textures */
const hash = (x: number, y: number) => {
  const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
  return s - Math.floor(s);
};
export const vnoise = (x: number, y: number) => {
  const xi = Math.floor(x), yi = Math.floor(y);
  const xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hash(xi, yi), b = hash(xi + 1, yi), c = hash(xi, yi + 1), d = hash(xi + 1, yi + 1);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
};
export const fbm = (x: number, y: number, o = 4) => {
  let s = 0, a = 0.5, f = 1;
  for (let i = 0; i < o; i++) {
    s += a * vnoise(x * f, y * f);
    f *= 2;
    a *= 0.5;
  }
  return s;
};
const texCache: Record<string, THREE.CanvasTexture> = {};
export const canvasTex = (key: string, w: number, h: number, draw: (ctx: CanvasRenderingContext2D, w: number, h: number) => void, srgb = true) => {
  if (texCache[key]) return texCache[key];
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!, w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  texCache[key] = t;
  return t;
};

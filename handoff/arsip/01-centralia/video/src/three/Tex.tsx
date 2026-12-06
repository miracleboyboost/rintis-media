import * as THREE from "three";
import { canvasTex, fbm } from "./DamWorld";
import { rand } from "../theme";

/* All procedural textures: deterministic, mip-mapped, low high-frequency contrast (no shimmer). */

const px = (ctx: CanvasRenderingContext2D, n: number, f: (x: number, y: number) => [number, number, number]) => {
  const img = ctx.createImageData(n, n);
  for (let y = 0; y < n; y++)
    for (let x = 0; x < n; x++) {
      const [r, g, b] = f(x, y);
      const i = (y * n + x) * 4;
      img.data[i] = r;
      img.data[i + 1] = g;
      img.data[i + 2] = b;
      img.data[i + 3] = 255;
    }
  ctx.putImageData(img, 0, 0);
};
const mix3 = (a: number[], b: number[], t: number): [number, number, number] => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
/** tileable fbm via 4-corner blend */
const tfbm = (x: number, y: number, n: number, sc: number, o = 4) => {
  const u = x / n;
  const v = y / n;
  const a = fbm(x / sc, y / sc, o);
  const b = fbm((x - n) / sc, y / sc, o);
  const c = fbm(x / sc, (y - n) / sc, o);
  const d = fbm((x - n) / sc, (y - n) / sc, o);
  return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
};

export const grassTex = (winter = false) =>
  canvasTex(winter ? "grassW" : "grass", 1024, (ctx, n) => {
    const A = winter ? [118, 108, 78] : [86, 112, 58];
    const B = winter ? [92, 86, 62] : [62, 88, 44];
    const Cc = winter ? [132, 122, 92] : [108, 128, 70];
    px(ctx, n, (x, y) => {
      const l = tfbm(x, y, n, 160);
      const m = tfbm(x + 400, y, n, 40, 3);
      const g = tfbm(x, y + 300, n, 5, 2);
      const c = mix3(mix3(B, A, l), Cc, Math.max(0, m - 0.55) * 1.6);
      const k = (g - 0.5) * 22;
      return [c[0] + k, c[1] + k, c[2] + k * 0.7];
    });
  });

export const dirtTex = () =>
  canvasTex("dirt", 1024, (ctx, n) => {
    px(ctx, n, (x, y) => {
      const l = tfbm(x, y, n, 120);
      const g = tfbm(x, y, n, 6, 2);
      const c = mix3([92, 78, 62], [128, 110, 88], l);
      const k = (g - 0.5) * 30;
      return [c[0] + k, c[1] + k, c[2] + k];
    });
    for (let i = 0; i < 900; i++) {
      const r = 1 + rand(i) * 4;
      ctx.fillStyle = `rgba(${150 + rand(i + 3) * 60},${140 + rand(i + 4) * 50},${125 + rand(i + 5) * 40},0.5)`;
      ctx.beginPath();
      ctx.arc(rand(i + 1) * n, rand(i + 2) * n, r, 0, 7);
      ctx.fill();
    }
  });

/** worn asphalt with crack-seal "tar snakes" like the reference photos; tile = 16 m */
export const asphaltTex = (old = false) =>
  canvasTex(old ? "asphaltOld" : "asphalt", 1024, (ctx, n) => {
    px(ctx, n, (x, y) => {
      const l = tfbm(x, y, n, 200);
      const g = tfbm(x, y, n, 3, 2);
      const base = old ? 104 : 72;
      const v = base + (l - 0.5) * 26 + (g - 0.5) * 18;
      return [v, v + 1, v + 3];
    });
    ctx.strokeStyle = old ? "rgba(40,42,44,0.55)" : "rgba(28,30,32,0.5)";
    ctx.lineWidth = 6;
    ctx.lineCap = "round";
    for (let i = 0; i < (old ? 14 : 7); i++) {
      ctx.beginPath();
      let x = rand(i * 7) * n;
      let y = rand(i * 7 + 1) * n;
      ctx.moveTo(x, y);
      for (let k = 0; k < 18; k++) {
        x += (rand(i * 31 + k) - 0.5) * 120;
        y += 30 + rand(i * 17 + k) * 40;
        ctx.lineTo(((x % n) + n) % n, y % n);
        if (y > n) break;
      }
      ctx.stroke();
    }
  });

/** clapboard siding: white boards, soft horizontal shadow lines. tile = 2 m */
export const clapTex = () =>
  canvasTex("clap", 512, (ctx, n) => {
    px(ctx, n, (x, y) => {
      const b = (y % (n / 10)) / (n / 10);
      const sh = b > 0.86 ? 0.8 : 1 - (0.86 - b) * 0.06;
      const g = tfbm(x, y, n, 30, 2);
      const v = 236 * sh + (g - 0.5) * 8;
      return [v, v, v - 2];
    });
  });

export const shingleTex = () =>
  canvasTex("shingle", 512, (ctx, n) => {
    px(ctx, n, (x, y) => {
      const row = Math.floor(y / (n / 8));
      const b = (y % (n / 8)) / (n / 8);
      const col = Math.floor((x + (row % 2) * (n / 16)) / (n / 8));
      const tone = rand(row * 13 + col) * 18;
      const g = tfbm(x, y, n, 4, 2);
      const v = 70 + tone + (b < 0.12 ? -22 : 0) + (g - 0.5) * 20;
      return [v, v - 2, v - 4];
    });
  });

export const brickTex = () =>
  canvasTex("brick", 512, (ctx, n) => {
    const bh = n / 16;
    px(ctx, n, (x, y) => {
      const row = Math.floor(y / bh);
      const bw = n / 6;
      const xx = x + (row % 2) * bw * 0.5;
      const mortar = y % bh < 3 || xx % bw < 3;
      const t = rand(row * 7 + Math.floor(xx / bw)) * 30;
      const g = tfbm(x, y, n, 6, 2);
      if (mortar) return [168, 160, 150];
      return [140 + t + (g - 0.5) * 20, 70 + t * 0.5, 56 + t * 0.4];
    });
  });

export const stoneTex = () =>
  canvasTex("stone", 512, (ctx, n) => {
    px(ctx, n, (x, y) => {
      const l = tfbm(x, y, n, 40);
      const g = tfbm(x, y, n, 4, 2);
      const v = 120 + (l - 0.5) * 50 + (g - 0.5) * 24;
      return [v, v - 3, v - 8];
    });
  });

export const barkTex = () =>
  canvasTex("bark", 256, (ctx, n) => {
    px(ctx, n, (x, y) => {
      const s = tfbm(x * 4, y * 0.5, n * 4, 18, 3);
      const v = 70 + (s - 0.5) * 60;
      return [v, v - 6, v - 12];
    });
  });

/** leafy crown speckle (used as map + gives depth) */
export const leafTex = () =>
  canvasTex("leaf", 512, (ctx, n) => {
    px(ctx, n, (x, y) => {
      const a = tfbm(x, y, n, 14, 3);
      const b = tfbm(x + 99, y, n, 4, 2);
      const v = 0.55 + (a - 0.5) * 0.9 + (b - 0.5) * 0.35;
      return [255 * v, 255 * v, 255 * v];
    });
  });

/** soft smoke puff with wispy edge (alpha in colour, used as alphaMap) */
export const puffTex = () =>
  canvasTex(
    "puff",
    256,
    (ctx, n) => {
      px(ctx, n, (x, y) => {
        const dx = (x - n / 2) / (n / 2);
        const dy = (y - n / 2) / (n / 2);
        const r = Math.hypot(dx, dy);
        const w = fbm(x / 26, y / 26, 4);
        const a = Math.max(0, 1 - r * (1.05 + (0.5 - w) * 0.6));
        const v = 255 * Math.pow(a, 1.6);
        return [v, v, v];
      });
    },
    false,
  );

/** colourful spray-paint tags for the Graffiti Highway (tile = 24 m of road) */
export const graffitiTex = () =>
  canvasTex("graffiti", 1024, (ctx, n) => {
    px(ctx, n, (x, y) => {
      const l = tfbm(x, y, n, 300);
      const g = tfbm(x, y, n, 4, 2);
      const v = 96 + (l - 0.5) * 24 + (g - 0.5) * 18;
      return [v, v + 1, v + 3];
    });
    // real-looking spray tags: words, outlines, faded layers painted over each other (the road was covered for decades)
    const cols = ["#e63946", "#ffb703", "#2a9df4", "#8ac926", "#ff5fa2", "#f4f4f0", "#7b2cbf", "#f77f00", "#06d6a0", "#151515"];
    const words = ["PEACE", "LOVE", "2012", "CENTRALIA", "HI", "MOM", "JESS", "RIP", "PA", "KYLE", "FIRE", "HELL", "SMILE", "ART", "1962", "XO", "BRO", "NOPE", "666", "WOW"];
    const fonts = ["900 {s}px Impact, Arial Black, sans-serif", "bold italic {s}px Arial, sans-serif", "900 {s}px Arial Black, sans-serif"];
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    for (let layer = 0; layer < 3; layer++) {
      for (let i = 0; i < 70; i++) {
        const k = layer * 100 + i;
        const sz = 26 + rand(k * 3 + 2) * 70;
        const x = rand(k * 3) * n;
        const y = rand(k * 3 + 1) * n;
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate((rand(k + 5) - 0.5) * 1.2);
        ctx.globalAlpha = (layer === 2 ? 0.85 : 0.35 + layer * 0.2) * (0.7 + rand(k + 8) * 0.3);
        ctx.font = fonts[k % fonts.length].replace("{s}", String(Math.round(sz)));
        const w = words[Math.floor(rand(k + 77) * words.length)];
        const fill = cols[Math.floor(rand(k + 13) * cols.length)];
        const line = cols[Math.floor(rand(k + 17) * cols.length)];
        if (rand(k + 21) < 0.55) {
          ctx.lineWidth = sz * 0.14;
          ctx.strokeStyle = line;
          ctx.strokeText(w, 0, 0);
        }
        ctx.fillStyle = fill;
        ctx.fillText(w, 0, 0);
        ctx.restore();
      }
      // drippy loose scribbles between tags
      for (let i = 0; i < 25; i++) {
        const k = layer * 50 + i + 900;
        ctx.globalAlpha = 0.4 + layer * 0.15;
        ctx.strokeStyle = cols[Math.floor(rand(k) * cols.length)];
        ctx.lineWidth = 2 + rand(k + 1) * 4;
        ctx.beginPath();
        let x = rand(k + 2) * n;
        let y = rand(k + 3) * n;
        ctx.moveTo(x, y);
        for (let j = 0; j < 6; j++) {
          x += (rand(k * 7 + j) - 0.5) * 60;
          y += (rand(k * 11 + j) - 0.5) * 40;
          ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
    }
    // weathering: fade everything back toward asphalt in patches
    ctx.globalAlpha = 1;
    const img = ctx.getImageData(0, 0, n, n);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const i = (y * n + x) * 4;
        const f = 0.15 + tfbm(x, y, n, 90, 3) * 0.45;
        const g = (tfbm(x, y, n, 3, 2) - 0.5) * 20;
        const base = 98 + g;
        img.data[i] = img.data[i] * (1 - f) + base * f;
        img.data[i + 1] = img.data[i + 1] * (1 - f) + (base + 1) * f;
        img.data[i + 2] = img.data[i + 2] * (1 - f) + (base + 3) * f;
      }
    ctx.putImageData(img, 0, 0);
    ctx.globalAlpha = 1;
  });

/** world-space box UVs so textures keep real scale on any box size */
export const worldUV = (g: THREE.BufferGeometry, tile = 2) => {
  const p = g.attributes.position;
  const nr = g.attributes.normal;
  const uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    const ax = Math.abs(nr.getX(i));
    const ay = Math.abs(nr.getY(i));
    const az = Math.abs(nr.getZ(i));
    let u;
    let v;
    if (ay >= ax && ay >= az) {
      u = p.getX(i);
      v = p.getZ(i);
    } else if (ax >= az) {
      u = p.getZ(i);
      v = p.getY(i);
    } else {
      u = p.getX(i);
      v = p.getY(i);
    }
    uv[i * 2] = u / tile;
    uv[i * 2 + 1] = v / tile;
  }
  g.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  return g;
};

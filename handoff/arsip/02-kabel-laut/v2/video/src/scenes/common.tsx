import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { easeInOut } from "../theme";
import { project } from "../three/project";

export type V3 = [number, number, number];
export type CamT = { pos: V3; look: V3; fov: number };
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const lerp3 = (a: V3, b: V3, k: number): V3 => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];
export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const useT = () => useCurrentFrame() / useVideoConfig().fps;

/** smooth path through keyframes of numeric tuples */
export const path = (t: number, keys: { t: number; v: number[] }[]) => {
  if (t <= keys[0].t) return keys[0].v;
  for (let i = 0; i + 1 < keys.length; i++)
    if (t <= keys[i + 1].t) {
      const k = easeInOut((t - keys[i].t) / (keys[i + 1].t - keys[i].t));
      return keys[i].v.map((a, j) => lerp(a, keys[i + 1].v[j], k));
    }
  return keys[keys.length - 1].v;
};

/** camera keyframes -> CamT */
export const camPath = (t: number, keys: { t: number; pos: V3; look: V3; fov?: number }[]): CamT => {
  const v = path(
    t,
    keys.map((k) => ({ t: k.t, v: [...k.pos, ...k.look, k.fov ?? 40] })),
  );
  return { pos: [v[0], v[1], v[2]], look: [v[3], v[4], v[5]], fov: v[6] };
};

export const proj = (p: V3, cam: CamT) => project(p, cam);

export const Layer: React.FC<{ o: number; children: React.ReactNode }> = ({ o, children }) =>
  o <= 0 ? null : <AbsoluteFill style={{ opacity: Math.min(1, o) }}>{children}</AbsoluteFill>;

/** cross-fade window: 1 inside [a,b], fading f seconds at both ends */
export const win = (t: number, a: number, b: number, f = 0.2) => clamp01((t - (a - f)) / f) * clamp01((b + f - t) / f);

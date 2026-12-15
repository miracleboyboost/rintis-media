import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 111.6;

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 13;

export const K = {
  ink: "#151a1d",
  white: "#ffffff",
  yellow: "#ffd43b",
  cyan: "#38d6ff",
  red: "#ff4d42",
  green: "#3ccf7a",
  orange: "#ff9f1c",
  blue: "#3b82f6",
};

/** 33 Blender shots (colab/baiturrahman, tl13.py), cut at sentence pauses. Stills are held with a slight push.
 *  AA re-rendered locally as a still (camera was inside a town block on Colab). Total 2775 f = 115.6 s. */
export type Shot = { id: string; f0: number; n: number; kind: "still" | "anim" | "pair"; still: number[] };
export const SCENES: Shot[] = [{"id": "A", "f0": 0, "n": 75, "kind": "still", "still": [0]}, {"id": "B", "f0": 75, "n": 73, "kind": "still", "still": [75]}, {"id": "C", "f0": 148, "n": 75, "kind": "still", "still": [148]}, {"id": "D", "f0": 223, "n": 73, "kind": "still", "still": [223]}, {"id": "D2", "f0": 296, "n": 67, "kind": "still", "still": [296]}, {"id": "E", "f0": 363, "n": 83, "kind": "still", "still": [363]}, {"id": "F", "f0": 446, "n": 56, "kind": "still", "still": [446]}, {"id": "F2", "f0": 502, "n": 105, "kind": "still", "still": [502]}, {"id": "G", "f0": 607, "n": 77, "kind": "anim", "still": []}, {"id": "H", "f0": 684, "n": 72, "kind": "still", "still": [684]}, {"id": "I", "f0": 756, "n": 80, "kind": "still", "still": [756]}, {"id": "J", "f0": 836, "n": 110, "kind": "anim", "still": []}, {"id": "K", "f0": 946, "n": 111, "kind": "anim", "still": []}, {"id": "L", "f0": 1057, "n": 79, "kind": "still", "still": [1057]}, {"id": "M", "f0": 1136, "n": 84, "kind": "anim", "still": []}, {"id": "N", "f0": 1220, "n": 81, "kind": "still", "still": [1220]}, {"id": "O", "f0": 1301, "n": 99, "kind": "still", "still": [1301]}, {"id": "P", "f0": 1400, "n": 74, "kind": "still", "still": [1400]}, {"id": "Q", "f0": 1474, "n": 62, "kind": "anim", "still": []}, {"id": "R", "f0": 1536, "n": 49, "kind": "anim", "still": []}, {"id": "S", "f0": 1585, "n": 73, "kind": "anim", "still": []}, {"id": "T", "f0": 1658, "n": 54, "kind": "still", "still": [1658]}, {"id": "U", "f0": 1712, "n": 54, "kind": "still", "still": [1712]}, {"id": "V", "f0": 1766, "n": 148, "kind": "anim", "still": []}, {"id": "W", "f0": 1914, "n": 70, "kind": "still", "still": [1914]}, {"id": "X", "f0": 1984, "n": 79, "kind": "still", "still": [1984]}, {"id": "Y", "f0": 2063, "n": 55, "kind": "still", "still": [2063]}, {"id": "Z", "f0": 2118, "n": 50, "kind": "still", "still": [2118]}, {"id": "AA", "f0": 2168, "n": 135, "kind": "still", "still": [2262]}, {"id": "AB", "f0": 2303, "n": 132, "kind": "still", "still": [2303]}, {"id": "AC", "f0": 2435, "n": 77, "kind": "still", "still": [2435]}, {"id": "AD", "f0": 2512, "n": 64, "kind": "still", "still": [2512]}, {"id": "AE", "f0": 2576, "n": 199, "kind": "anim", "still": []}];
export const TOTAL_FRAMES = 2775;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

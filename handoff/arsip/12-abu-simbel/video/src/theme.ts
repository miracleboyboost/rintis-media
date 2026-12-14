import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 125.6;

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 12;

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

/** 31 Blender shots (colab/abusimbel, tl12.py), cut at sentence pauses. Stills are held with a slight push,
 *  "pair" = two stills of the same angle (P: before / after the saw-cut grid). Total 3125 f = 130.2 s. */
export type Shot = { id: string; f0: number; n: number; kind: "still" | "anim" | "pair"; still: number[] };
export const SCENES: Shot[] = [{"id": "A", "f0": 0, "n": 82, "kind": "still", "still": [0]}, {"id": "B", "f0": 82, "n": 79, "kind": "still", "still": [82]}, {"id": "C", "f0": 161, "n": 62, "kind": "still", "still": [161]}, {"id": "D", "f0": 223, "n": 62, "kind": "still", "still": [223]}, {"id": "E", "f0": 285, "n": 95, "kind": "still", "still": [285]}, {"id": "F", "f0": 380, "n": 114, "kind": "still", "still": [380]}, {"id": "G", "f0": 494, "n": 97, "kind": "still", "still": [494]}, {"id": "H", "f0": 591, "n": 73, "kind": "anim", "still": []}, {"id": "I", "f0": 664, "n": 73, "kind": "still", "still": [664]}, {"id": "J", "f0": 737, "n": 114, "kind": "still", "still": [737]}, {"id": "K", "f0": 851, "n": 113, "kind": "still", "still": [851]}, {"id": "L", "f0": 964, "n": 136, "kind": "still", "still": [964]}, {"id": "M", "f0": 1100, "n": 148, "kind": "anim", "still": []}, {"id": "N", "f0": 1248, "n": 144, "kind": "anim", "still": []}, {"id": "O", "f0": 1392, "n": 133, "kind": "still", "still": [1392]}, {"id": "P", "f0": 1525, "n": 144, "kind": "pair", "still": [1525, 1668]}, {"id": "Q", "f0": 1669, "n": 64, "kind": "still", "still": [1669]}, {"id": "R", "f0": 1733, "n": 78, "kind": "anim", "still": []}, {"id": "S", "f0": 1811, "n": 106, "kind": "still", "still": [1811]}, {"id": "T", "f0": 1917, "n": 45, "kind": "anim", "still": []}, {"id": "U", "f0": 1962, "n": 49, "kind": "still", "still": [1962]}, {"id": "V", "f0": 2011, "n": 75, "kind": "still", "still": [2011]}, {"id": "W", "f0": 2086, "n": 113, "kind": "still", "still": [2086]}, {"id": "X", "f0": 2199, "n": 133, "kind": "still", "still": [2199]}, {"id": "Y", "f0": 2332, "n": 75, "kind": "anim", "still": []}, {"id": "Z", "f0": 2407, "n": 127, "kind": "still", "still": [2407]}, {"id": "AA", "f0": 2534, "n": 175, "kind": "anim", "still": []}, {"id": "AB", "f0": 2709, "n": 113, "kind": "still", "still": [2709]}, {"id": "AC", "f0": 2822, "n": 60, "kind": "still", "still": [2822]}, {"id": "AD", "f0": 2882, "n": 70, "kind": "still", "still": [2882]}, {"id": "AE", "f0": 2952, "n": 173, "kind": "anim", "still": []}];
export const TOTAL_FRAMES = 3125;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

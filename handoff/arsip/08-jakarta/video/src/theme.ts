import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 74.63;

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 8;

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

/** shots in narration order; n = rendered frames (24 fps). Total 1896 f = 79.0 s (voice 74.6 s + ±4.4 s closing beat) */
const RAW: { id: string; n: number }[] = [
  { id: "A1", n: 142 }, // hook: drone over the bay to the drowned mosque
  { id: "A2", n: 98 }, // orbit + name label
  { id: "B1", n: 108 }, // 1996, dry land, port workers
  { id: "C1", n: 170 }, // time-lapse 2000s -> 2012
  { id: "D1", n: 127 }, // sea staff: + a few mm
  { id: "D2", n: 190 }, // land sinks: -20 cm
  { id: "E1", n: 182 }, // wells pump groundwater
  { id: "E2", n: 101 }, // clay squeezed like a sponge
  { id: "F1", n: 170 }, // aerial: lower than the sea, seawall
  { id: "G1", n: 86 }, // tap at home
  { id: "G2", n: 70 }, // pipes spread: 82%
  { id: "G3", n: 156 }, // sinking slows: 3.9 cm
  { id: "H1", n: 296 }, // golden hour pull-back, closing beat
];

export const SCENES = (() => {
  let f = 0;
  return RAW.map((r) => {
    const s = { ...r, f0: f, from: f / FPS, to: (f + r.n) / FPS };
    f += r.n;
    return s;
  });
})();
export const TOTAL_FRAMES = SCENES[SCENES.length - 1].f0 + SCENES[SCENES.length - 1].n;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

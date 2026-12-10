import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 90.75;

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 9;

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

/** Blender shots in narration order (global frame ranges from colab/n250). Cameras are continuous inside A-B, E-G, H-I;
 * B->D and D->E change place with an in-camera whip. Total 2293 f = 95.5 s (voice 90.75 s + ±4.8 s closing beat) */
const RAW: { id: string; n: number }[] = [
  { id: "A", n: 560 }, // Habibie + N250 at IPTN -> crane -> first flight 1995
  { id: "B", n: 366 }, // air-to-air, fly-by-wire pulses -> sky darkens (krismon) -> whip
  { id: "D", n: 288 }, // 15 Jan 1998 signing, clause lights up -> whip
  { id: "E", n: 423 }, // hangar lights go off, engineers leave with bags
  { id: "G", n: 243 }, // 2017 N219 takes off from the same runway
  { id: "H", n: 170 }, // 2020 convoy by road
  { id: "I", n: 243 }, // museum Yogyakarta, low on the nose, pull back (closing)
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

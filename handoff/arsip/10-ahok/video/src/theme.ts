import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 90.85;

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 10;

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

/** ONE continuous Blender camera (colab/ahok), split into 6 files only for rendering. Total 2280 f = 95 s
 *  (voice 90.85 s + ±4 s closing pull-back). */
const RAW: { id: string; n: number }[] = [
  { id: "A", n: 450 }, // Monas, 2.200 red points -> dive to Kampung Pulo, Ahok on the bank
  { id: "B", n: 486 }, // section: narrow river, mud -> normalisation, turap, rusun, protest
  { id: "C", n: 469 }, // Waduk Pluit -> pump house, power cut, phone (Istana flood), lights back
  { id: "D", n: 262 }, // -> Balai Kota, pasukan oranye, culvert full of cable skins
  { id: "E", n: 373 }, // Monas aerial, points drop 2.200 -> 480 -> 80; Cipinang Melayu still flooded
  { id: "F", n: 240 }, // back to the opening view, golden light, slow pull back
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

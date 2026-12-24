import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 143.91;

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 11;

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

/** ONE continuous Blender camera (colab/woyla), split into 7 files only for rendering. Total 3570 f = 148.75 s
 *  (voice 143.91 s + ±4.8 s closing pull-back). */
const RAW: { id: string; n: number }[] = [
  { id: "A", n: 459 }, // over South Sumatra, cut-away: five men stand up, hands up
  { id: "B", n: 500 }, // up to the map: Penang, Bangkok; sunset; down to Don Mueang at night
  { id: "C", n: 592 }, // south to Jakarta; Benny, Sintong on crutches; Garuda hangar, DC-9 rehearsal
  { id: "D", n: 491 }, // firing range: M16 out, MP5 in, jam, old ammo, new ammo, works
  { id: "E", n: 547 }, // back to Bangkok: escape over the wing, handshake (green light), night, teams creep
  { id: "F", n: 465 }, // 02.40: doors, Untung in, slides, 2:49, all safe
  { id: "G", n: 516 }, // the price (ambulance), three days / three minutes, quiet dawn pull-back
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

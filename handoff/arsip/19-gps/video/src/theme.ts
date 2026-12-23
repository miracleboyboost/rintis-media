import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 139.88;

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 19;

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

/** #19: city shot + map-app portal + space shot + portal + city shot, built into one base video
 *  (build_base.py from the Colab parts, rule 47: no cuts), 3456 f = 144 s. */
export type Shot = { id: string; f0: number; n: number; kind: "anim" };
export const SCENES: Shot[] = [{ id: "full", f0: 0, n: 3456, kind: "anim" }];
export const TOTAL_FRAMES = 3456;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

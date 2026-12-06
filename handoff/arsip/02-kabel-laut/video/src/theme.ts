import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 65.04;
export const TOTAL_FRAMES = Math.ceil((AUDIO_SECONDS + 1.5) * FPS);

export const C = {
  ink: "#111418",
  paper: "#f5f2ea",
  white: "#ffffff",
  grey: "#8a919e",
  red: "#e5484d",
};

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

/** Kisah dari Bumi brand: charcoal + amber */
export const T = { primary: "#111418", primary2: "#1d232b", accent: "#ffb703", ink: "#111418" };

export const EPISODE = 1;

/** scene timing follows the narration (audio/words.json) */
export const SCENES = [
  { id: "Hook", from: 0, to: 4.22, kicker: "FAKTA INTERNET", title: ["Lewat ", "dasar laut"] },
  { id: "Sat", from: 4.22, to: 5.9, kicker: "BUKAN LEWAT", title: ["Bukan ", "satelit"] },
  { id: "Globe", from: 5.9, to: 19.15, kicker: "JALUR DATA DUNIA", title: ["Kabel ", "bawah laut"] },
  { id: "Size", from: 19.15, to: 25.63, kicker: "KABEL LAUT DALAM", title: ["Setebal ", "selang air"] },
  { id: "Fiber", from: 25.63, to: 31.47, kicker: "DI DALAM KABEL", title: ["Data jadi ", "cahaya"] },
  { id: "Ship", from: 31.47, to: 38.67, kicker: "PEMASANGAN", title: ["Kapal ", "kabel"] },
  { id: "Bury", from: 38.67, to: 43.29, kicker: "DEKAT PANTAI", title: ["Dikubur ", "di dasar laut"] },
  { id: "Damage", from: 43.29, to: 49.5, kicker: "SETIAP TAHUN", title: ["Kabel ", "rusak"] },
  { id: "Shark", from: 49.5, to: 52.0, kicker: "PELAKUNYA?", title: ["Hiu? ", "Bukan"] },
  { id: "Anchor", from: 52.0, to: 55.91, kicker: "PENYEBAB UTAMA", title: ["Jangkar & ", "jaring"] },
  { id: "Outro", from: 55.91, to: TOTAL_FRAMES / FPS, kicker: "SETIAP KAMU SCROLL", title: ["Lewat ", "dasar laut"] },
] as const;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);

export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

export const rand = (seed: number) => {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};

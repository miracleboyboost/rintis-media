import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 93.83;
export const TOTAL_FRAMES = Math.ceil((AUDIO_SECONDS + 0.5) * FPS);

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
export const javanese = "Noto Sans Javanese";
loadFont({ family: javanese, url: staticFile("fonts/NotoSansJavanese.woff2"), weight: "700" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 3;

export const K = {
  cream: "#f2f0e9",
  ink: "#1c2320",
  grey: "#6b706b",
  green: "#2f8a57",
  greenLite: "#9be3b4",
  box: "rgba(22,30,27,0.66)",
  red: "#d93a33",
  blue: "#2a64c9",
  orange: "#e07b1f",
  yellow: "#ffd43b",
};

/** shot timing follows the narration (public/words.json) */
export const SCENES = [
  { id: "Hook", from: 0, to: 6.8, kicker: "ORBIT GEOSTASIONER", title: ["Sumpah dari ", "luar angkasa"] },
  { id: "Islands", from: 6.8, to: 15.2, kicker: "INDONESIA", title: ["Lebih dari ", "17.000 pulau"] },
  { id: "Quiz", from: 15.2, to: 27.86, kicker: "TEBAK DULU", title: ["Setinggi ", "apa?"] },
  { id: "Pad", from: 27.86, to: 33.3, kicker: "CAPE CANAVERAL, FLORIDA", title: ["Roket ", "Delta 2914"] },
  { id: "Sep", from: 33.3, to: 37.8, kicker: "9 JULI 1976 · 06.31 WIB", title: ["Palapa ", "A1 lepas"] },
  { id: "Oath", from: 37.8, to: 46.06, kicker: "MAJAPAHIT · 1334", title: ["Sumpah ", "Palapa"] },
  { id: "Detail", from: 46.06, to: 53.98, kicker: "PALAPA A1 · HUGHES HS-333", title: ["Tabung yang ", "berputar"] },
  { id: "Orbit", from: 53.98, to: 68.2, kicker: "JAWABAN", title: ["C. ", "36.000 km"] },
  { id: "Ground", from: 68.2, to: 75.1, kicker: "16 AGUSTUS 1976", title: ["Palapa ", "resmi dipakai"] },
  { id: "Cover", from: 75.1, to: 80.3, kicker: "SKSD PALAPA", title: ["Negara berkembang ", "pertama"] },
  { id: "Satria", from: 80.3, to: 86.49, kicker: "SEKARANG · 2023", title: ["Penerusnya: ", "SATRIA-1"] },
  { id: "Final", from: 86.49, to: TOTAL_FRAMES / FPS, kicker: "NUSANTARA", title: ["Sumpah ", "ditepati"] },
] as const;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 98.25;
export const TOTAL_FRAMES = Math.ceil((AUDIO_SECONDS + 0.5) * FPS);

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
export const javanese = "Noto Sans Javanese";
loadFont({ family: javanese, url: staticFile("fonts/NotoSansJavanese.woff2"), weight: "700" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 4;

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
  { id: "Hook", from: 0, to: 7.75, kicker: "41.000 KAKI · 23 JULI 1983", title: ["Kehabisan ", "bahan bakar"] },
  { id: "Route", from: 7.75, to: 10.75, kicker: "MONTREAL → OTTAWA → EDMONTON", title: ["Kanada, ", "1983"] },
  { id: "Apron", from: 10.75, to: 16.2, kicker: "AIR CANADA 143 · C-GAUN", title: ["Boeing 767 ", "baru 4 bulan"] },
  { id: "Gauge", from: 16.2, to: 19.15, kicker: "INDIKATOR BAHAN BAKAR", title: ["Layarnya ", "kosong"] },
  { id: "Drip", from: 19.15, to: 24.05, kicker: "DRIPSTICK DI BAWAH SAYAP", title: ["Diukur ", "manual"] },
  { id: "Calc", from: 24.05, to: 30.1, kicker: "KONVERSI SATUAN", title: ["Pon atau ", "kilogram?"] },
  { id: "Quiz", from: 30.1, to: 38.55, kicker: "TEBAK DULU", title: ["Berapa yang ", "dibawa?"] },
  { id: "Out", from: 38.55, to: 42.4, kicker: "DI ATAS RED LAKE, ONTARIO", title: ["Mesin ", "mati"] },
  { id: "Dark", from: 42.4, to: 44.3, kicker: "KOKPIT", title: ["Layar ", "gelap"] },
  { id: "Rat", from: 44.3, to: 49.45, kicker: "RAM AIR TURBINE", title: ["Jadi ", "glider"] },
  { id: "Map", from: 49.45, to: 58.95, kicker: "MANITOBA", title: ["Tujuan: ", "Gimli"] },
  { id: "Strip", from: 58.95, to: 64.5, kicker: "BEKAS PANGKALAN RCAF GIMLI", title: ["Jadi ", "arena balap"] },
  { id: "Slip", from: 64.5, to: 71.8, kicker: "FORWARD SLIP", title: ["Miring ", "menyamping"] },
  { id: "Land", from: 71.8, to: 78.8, kicker: "LANDASAN 32 KIRI", title: ["Roda depan ", "patah"] },
  { id: "Answer", from: 78.8, to: 82.85, kicker: "JAWABAN", title: ["C. ", "Cuma 45%"] },
  { id: "Safe", from: 82.85, to: 86.0, kicker: "61 PENUMPANG · 8 KRU", title: ["Semua ", "selamat"] },
  { id: "Again", from: 86.0, to: 90.25, kicker: "C-GAUN · 1983–2008", title: ["Terbang ", "lagi"] },
  { id: "Final", from: 90.25, to: TOTAL_FRAMES / FPS, kicker: "AIR CANADA 143", title: ["Gimli ", "Glider"] },
] as const;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

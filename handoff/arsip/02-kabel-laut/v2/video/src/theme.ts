import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 74.18;
/* ends right after the last word so the video loops back into its first line */
export const TOTAL_FRAMES = Math.ceil((AUDIO_SECONDS + 0.37) * FPS);

export const C = {
  ink: "#111418",
  paper: "#f5f2ea",
  white: "#ffffff",
  grey: "#8a919e",
  red: "#e5484d",
};

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

/** Kisah dari Bumi brand: charcoal + amber */
export const T = { primary: "#111418", primary2: "#1d232b", accent: "#ffb703", ink: "#111418" };

export const EPISODE = 1;

/** template colours (header band, green keywords, labels) */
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

/** shot timing follows the narration (../audio/words.json) */
export const SCENES = [
  { id: "Phone", from: 0, to: 2.55, kicker: "INTERNET · LEWAT LAUT", title: ["Video ini ", "nyebrang samudra"] },
  { id: "Sat", from: 2.55, to: 4.15, kicker: "BUKAN LEWAT ORBIT", title: ["Bukan lewat ", "satelit"] },
  { id: "Dive", from: 4.15, to: 6.45, kicker: "JALUR DATA ANTARBENUA", title: ["Lewat ", "dasar laut"] },
  { id: "Size", from: 6.45, to: 12.55, kicker: "KABEL LAUT DALAM · ±2 CM", title: ["Cuma ", "2 senti"] },
  { id: "Fiber", from: 12.55, to: 18.6, kicker: "DI DALAM KABEL · SERAT KACA", title: ["Datanya jalan ", "jadi cahaya"] },
  { id: "Globe", from: 18.6, to: 25.05, kicker: "JARINGAN KABEL DUNIA", title: ["Lebih dari ", "500 kabel"] },
  { id: "Damage", from: 25.05, to: 30.9, kicker: "TIAP TAHUN · SELURUH DUNIA", title: ["150–200 ", "kabel rusak"] },
  { id: "Shark", from: 30.9, to: 32.6, kicker: "PELAKUNYA?", title: ["Bukan ", "hiu"] },
  { id: "Anchor", from: 32.6, to: 34.5, kicker: "PENYEBAB UTAMA #1", title: ["Jangkar ", "kapal"] },
  { id: "Net", from: 34.5, to: 37.55, kicker: "PENYEBAB UTAMA #2", title: ["Jaring ", "nelayan"] },
  { id: "Bury", from: 37.55, to: 43.35, kicker: "DEKAT PANTAI · PERAIRAN DANGKAL", title: ["Dikubur & ", "dibungkus baja"] },
  { id: "Deep", from: 43.35, to: 48.5, kicker: "LAUT DALAM · RIBUAN METER", title: ["Jangkar ", "nggak nyampe"] },
  { id: "Break", from: 48.5, to: 53.35, kicker: "PUTUS DI KEDALAMAN 5 KM", title: ["Benerinnya ", "gimana?"] },
  { id: "Diver", from: 53.35, to: 57.8, kicker: "TEKANAN DI 5 KM", title: ["Penyelam ", "nggak kuat"] },
  { id: "Grapnel", from: 57.8, to: 61.95, kicker: "CARA SEBENARNYA", title: ["Kapal ", "nurunin pengait"] },
  { id: "Splice", from: 61.95, to: 65.25, kicker: "DI ATAS KAPAL", title: ["Disambung ", "di dek"] },
  { id: "Weeks", from: 65.25, to: 69.2, kicker: "SATU PERBAIKAN", title: ["Bisa ", "berminggu-minggu"] },
  { id: "Outro", from: 69.2, to: TOTAL_FRAMES / FPS, kicker: "SEMENTARA ITU", title: ["Kamu tetap ", "scroll santai"] },
] as const;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);

export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

export const rand = (seed: number) => {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};

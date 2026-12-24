import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 75.976;
export const TOTAL_FRAMES = Math.ceil(76.25 * FPS);

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
export const javanese = "Noto Sans Javanese";
loadFont({ family: javanese, url: staticFile("fonts/NotoSansJavanese.woff2"), weight: "700" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 6;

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

/** shot timing follows the narration (public/words.json). kind: blender shot (video/still) or map */
export const SCENES = [
  { id: "F1", from: 0, to: 3.0, kicker: "INDONESIA · 1948", title: ["Butuh ", "pesawat"] },
  { id: "F2", from: 3.0, to: 6.3, kicker: "KAS NEGARA", title: ["Uangnya ", "nggak ada"] },
  { id: "G1", from: 6.3, to: 8.3, kicker: "YANG BAYAR", title: ["Rakyat ", "Aceh"] },
  { id: "G2", from: 8.3, to: 10.7, kicker: "BUKAN UANG", title: ["Pakai ", "emas"] },
  { id: "M1", from: 10.7, to: 13.7, kicker: "16 JUNI 1948", title: ["Kutaraja, ", "Aceh"] },
  { id: "K1", from: 13.7, to: 17.0, kicker: "HOTEL ATJEH, KUTARAJA", title: ["Soekarno ", "datang"] },
  { id: "K2", from: 17.0, to: 20.6, kicker: "PERMINTAANNYA", title: ["Cuma satu: ", "pesawat"] },
  { id: "G3", from: 20.6, to: 23.6, kicker: "PATUNGAN", title: ["Saudagar sampai ", "warga"] },
  { id: "G4", from: 23.6, to: 27.2, kicker: "TERKUMPUL", title: ["Sekitar ", "20 kilo"] },
  { id: "A1", from: 27.2, to: 30.2, kicker: "DOUGLAS DC-3 DAKOTA", title: ["Jadilah ", "pesawat"] },
  { id: "A2", from: 30.2, to: 34.1, kicker: "RI-001", title: ["Namanya ", "Seulawah"] },
  { id: "M2", from: 34.1, to: 40.9, kicker: "DESEMBER 1948", title: ["Terbang ke ", "Kalkuta"] },
  { id: "M3", from: 40.9, to: 46.3, kicker: "AGRESI MILITER II", title: ["Yogyakarta ", "jatuh"] },
  { id: "A3", from: 46.3, to: 48.8, kicker: "KALKUTA, INDIA", title: ["Nggak bisa ", "pulang"] },
  { id: "A4", from: 48.8, to: 52.7, kicker: "KRU SEULAWAH", title: ["Pesawatnya ", "disewakan"] },
  { id: "A5", from: 52.7, to: 56.5, kicker: "26 JANUARI 1949", title: ["Lepas ", "landas"] },
  { id: "M4", from: 56.5, to: 64.5, kicker: "KALKUTA → RANGOON", title: ["Indonesian ", "Airways"] },
  { id: "F3", from: 64.5, to: 69.2, kicker: "26 JANUARI", title: ["Hari lahir ", "Garuda"] },
  { id: "P1", from: 69.2, to: TOTAL_FRAMES / FPS, kicker: "MONUMEN RI-001 · BLANG PADANG", title: ["Dibayar pakai ", "emas"] },
] as const;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

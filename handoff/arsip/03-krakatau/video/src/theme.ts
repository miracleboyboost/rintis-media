import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 90.16;
export const TOTAL_FRAMES = Math.ceil((AUDIO_SECONDS + 0.5) * FPS);
/** which Blender render set to composite: "final" (1080x1920) or "preview" */
export const RENDER_Q = (process.env.REMOTION_RENDER_Q as string) || "final";

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 2;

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

/** shot timing follows the narration (../audio/words.json); shot = Blender render folder, n = frames rendered */
export const SCENES = [
  { id: "Hook", shot: "s01_hook", n: 122, from: 0, to: 5.054, kicker: "SELAT SUNDA · 1883", title: ["Suara paling ", "keras"] },
  { id: "Map", shot: "s02_map", n: 92, from: 5.054, to: 8.7, kicker: "27 AGUSTUS 1883", title: ["Krakatau, ", "Selat Sunda"] },
  { id: "Plume", shot: "s03_plume", n: 77, from: 8.7, to: 11.885, kicker: "PUKUL 10.02 PAGI", title: ["Krakatau ", "meledak"] },
  { id: "Ship", shot: "s04_ship", n: 161, from: 11.885, to: 18.533, kicker: "KAPAL · ±64 KM DARI KRAKATAU", title: ["Gendang telinga ", "pecah"] },
  { id: "Gauge", shot: "s05_gauge", n: 214, from: 18.533, to: 27.349, kicker: "BATAVIA · ±160 KM", title: ["Jarum tekanan ", "loncat"] },
  { id: "Rodrigues", shot: "s06_rodrigues", n: 238, from: 27.349, to: 37.209, kicker: "SEBERANG SAMUDRA HINDIA", title: ["Kedengeran sampai ", "4.800 km"] },
  { id: "Wave", shot: "s07_wave", n: 113, from: 37.209, to: 41.85, kicker: "GELOMBANG TEKANAN UDARA", title: ["Muter ", "keliling bumi"] },
  { id: "Baro", shot: "s07b_barograph", n: 62, from: 41.85, to: 44.353, kicker: "TEREKAM DI SELURUH DUNIA", title: ["Barometer ", "ngerekam"] },
  { id: "Tsunami", shot: "s08_tsunami", n: 224, from: 44.353, to: 53.64, kicker: "PESISIR ANYER · BANTEN", title: ["Tsunami ", "puluhan meter"] },
  { id: "Collapse", shot: "s09_collapse", n: 88, from: 53.64, to: 57.257, kicker: "SETELAH LETUSAN", title: ["70% pulau ", "hilang"] },
  { id: "Ash", shot: "s10a_ash", n: 93, from: 57.257, to: 61.1, kicker: "DEBU DI LAPISAN ATAS", title: ["Kebawa angin ", "keliling dunia"] },
  { id: "RedSky", shot: "s10b_redsky", n: 184, from: 61.1, to: 68.711, kicker: "NOV 1883 · AMERIKA SERIKAT", title: ["Langit sore ", "merah menyala"] },
  { id: "Anak", shot: "s11_anak", n: 167, from: 68.711, to: 75.62, kicker: "TAHUN 1927", title: ["Lahir ", "Anak Krakatau"] },
  { id: "Post", shot: "s12_post", n: 180, from: 75.62, to: 83.078, kicker: "POS PENGAMATAN PASAURAN", title: ["Dipantau ", "24 jam"] },
  { id: "Final", shot: "s13_final", n: 184, from: 83.078, to: TOTAL_FRAMES / FPS, kicker: "SEKARANG", title: ["Kita yang ", "dengerin dia"] },
] as const;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

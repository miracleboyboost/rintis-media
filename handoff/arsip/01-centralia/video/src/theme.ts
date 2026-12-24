import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 140.54;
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

/** scene timing follows the narration paragraphs (audio/paras.json) */
export const SCENES = [
  { id: "Yard", from: 0, to: 10.0, kicker: "14 FEBRUARI 1981", title: ["Tanah ", "runtuh"] },
  { id: "Shaft", from: 10.0, to: 17.43, kicker: "LUBANG MAUT", title: ["Sedalam ", "46 meter"] },
  { id: "Where", from: 17.43, to: 24.3, kicker: "PENNSYLVANIA, AS", title: ["Kota ", "Centralia"] },
  { id: "Fire", from: 24.3, to: 31.44, kicker: "DI BAWAH KOTA", title: ["Api sejak ", "1962"] },
  { id: "Then", from: 31.44, to: 46.41, kicker: "MASA JAYA", title: ["Kota ", "tambang"] },
  { id: "Maze", from: 46.41, to: 52.6, kicker: "BAWAH TANAH", title: ["Lorong ", "tambang"] },
  { id: "Spark", from: 52.6, to: 59.3, kicker: "MEI 1962", title: ["Sampah ", "dibakar"] },
  { id: "Spread", from: 59.3, to: 67.76, kicker: "AWAL BENCANA", title: ["Api ", "merambat"] },
  { id: "Why", from: 67.76, to: 80.5, kicker: "KENAPA TAK PADAM?", title: ["Tiga ", "penyebab"] },
  { id: "Fail", from: 80.5, to: 84.64, kicker: "PEMADAMAN", title: ["Semua ", "gagal"] },
  { id: "Rescue", from: 84.64, to: 97.81, kicker: "ANAK ITU", title: ["Selamat ", "tipis"] },
  { id: "Exodus", from: 97.81, to: 116.91, kicker: "1983 – 2002", title: ["Kota ", "dikosongkan"] },
  { id: "Empty", from: 116.91, to: 122.0, kicker: "HARI INI", title: ["Jalan ", "kosong"] },
  { id: "Graffiti", from: 122.0, to: 128.1, kicker: "RUTE 61 LAMA", title: ["Jalan ", "grafiti"] },
  { id: "Five", from: 128.1, to: 133.0, kicker: "SENSUS 2020", title: ["Tinggal ", "5 orang"] },
  { id: "Outro", from: 133.0, to: TOTAL_FRAMES / FPS, kicker: "MENURUTMU", title: ["Berani ", "ke sini?"] },
] as const;

export const ease = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);

export const ip = (f: number, input: number[], output: number[], easing: (t: number) => number = ease) =>
  interpolate(f, input, output, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

export const rand = (seed: number) => {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};

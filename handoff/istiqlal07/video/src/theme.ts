import { loadFont } from "@remotion/fonts";
import { Easing, interpolate, staticFile } from "remotion";

export const FPS = 24;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const AUDIO_SECONDS = 86.178;

export const grotesk = "Space Grotesk";
export const mono = "JetBrains Mono";
export const sans = "Plus Jakarta Sans";
loadFont({ family: grotesk, url: staticFile("fonts/SpaceGrotesk.woff2"), weight: "300 700" });
loadFont({ family: sans, url: staticFile("fonts/PlusJakartaSans.woff2"), weight: "200 800" });
loadFont({ family: mono, url: staticFile("fonts/JetBrainsMono.woff2"), weight: "100 800" });

export const EPISODE = 7;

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

/** shots in narration order; `n` = frames used (= rendered frames, ext_K1 trimmed to its slot) */
const RAW: { id: string; n: number; kicker: string; title: [string, string] }[] = [
  { id: "ext_H1", n: 58, kicker: "JAKARTA PUSAT", title: ["Masjid ", "terbesar"] },
  { id: "ext_H2", n: 65, kicker: "SE-ASIA TENGGARA", title: ["Dirancang ", "anak pendeta"] },
  { id: "people_S1", n: 60, kicker: "ARSITEK", title: ["Friedrich ", "Silaban"] },
  { id: "people_S2", n: 65, kicker: "KRISTEN PROTESTAN", title: ["Dari tanah ", "Batak"] },
  { id: "people_J1", n: 64, kicker: "1955", title: ["Sayembara ", "desain"] },
  { id: "people_J2", n: 77, kicker: "KETUA JURI: SOEKARNO", title: ["Masjid ", "nasional"] },
  { id: "people_J3", n: 81, kicker: "TANPA NAMA", title: ["Cuma ", "sandi"] },
  { id: "people_J4", n: 89, kicker: "SANDI SILABAN", title: ["Sandi: ", "Ketuhanan"] },
  { id: "people_J5", n: 71, kicker: "5 JULI 1955", title: ["Sandinya ", "dibuka"] },
  { id: "people_J6", n: 75, kicker: "PEMENANG", title: ["Silaban ", "menang"] },
  { id: "hist_C1", n: 71, kicker: "CITADEL PRINS FREDERIK", title: ["Bekas benteng ", "Belanda"] },
  { id: "hist_C2", n: 60, kicker: "BENTENG 1837", title: ["Benteng ", "dibongkar"] },
  { id: "hist_K1", n: 100, kicker: "SENGAJA", title: ["Di seberang ", "Katedral"] },
  { id: "hist_G1", n: 129, kicker: "24 AGUSTUS 1961", title: ["Tiang pertama ", "dipancang"] },
  { id: "ext_D1", n: 121, kicker: "KUBAH", title: ["45 meter, ", "untuk 1945"] },
  { id: "int_I1", n: 137, kicker: "12 TIANG", title: ["12 Rabiul ", "Awal"] },
  { id: "hist_CO1", n: 77, kicker: "1961 – 1978", title: ["Makan ", "17 tahun"] },
  { id: "hist_SW", n: 66, kicker: "SOEKARNO WAFAT 1970", title: ["Belum ", "sempat lihat"] },
  { id: "hist_R2", n: 72, kicker: "22 FEBRUARI 1978", title: ["Akhirnya ", "diresmikan"] },
  { id: "hist_R1", n: 53, kicker: "PRESIDEN SOEHARTO", title: ["Soeharto ", "meresmikan"] },
  { id: "hist_E1", n: 104, kicker: "SEKARANG", title: ["200 ribu ", "jamaah"] },
  { id: "hist_T1A", n: 72, kicker: "SEJAK 2024", title: ["Terowongan ", "Silaturahim"] },
  { id: "ext_K1", n: 72, kicker: "DI BAWAH JALAN", title: ["Masjid ↔ ", "Katedral"] },
  { id: "ext_F1", n: 146, kicker: "BERHADAPAN", title: ["Di seberang ", "gereja"] },
  { id: "ext_F2", n: 184, kicker: "ISTIQLAL", title: ["Artinya: ", "merdeka"] },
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

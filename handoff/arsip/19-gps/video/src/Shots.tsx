import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { K, ip, mono, sans } from "./theme";
import { BigNum, Pill } from "./ui/Kit";
import { PROJ } from "./proj";

/* ------------------------------------------------------------------
   #19 (rule 47): one continuous camera: city -> phone map -> Earth -> satellite -> Earth -> map -> city.
   The base video is built by build_base.py. Labels follow projected 3D anchors frame by frame.
------------------------------------------------------------------- */
export const View: React.FC<{ id: string }> = ({ id }) => (
  <AbsoluteFill style={{ background: "#2e4268" }}>
    <Video src={staticFile(`shots/${id}.mp4`)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
  </AbsoluteFill>
);

const useT = () => useCurrentFrame() / useVideoConfig().fps;
const rgb = (c: number[]) => `rgb(${c[0]},${c[1]},${c[2]})`;
const CIRC = [rgb([244, 200, 60]), rgb([70, 200, 236]), rgb([244, 128, 60]), rgb([112, 222, 112])];
const G = "#d8d8d2";

/** label pinned to a projected 3D anchor (moves with the camera) */
const At: React.FC<{ name: string } & Omit<React.ComponentProps<typeof Pill>, "x" | "y">> = ({ name, ...p }) => {
  const f = useCurrentFrame();
  const row = PROJ[name];
  if (!row) return null;
  const a = row[Math.max(0, Math.min(row.length - 1, f))];
  if (!a || !a[2] || a[0] < -200 || a[0] > 1280 || a[1] < -200 || a[1] > 2120) return null;
  return <Pill x={a[0]} y={a[1]} {...p} />;
};

const fade = (t: number, at: number, out: number, d = 0.25) => ip(t, [at, at + d], [0, 1]) * ip(t, [out - d, out], [1, 0]);

/** small mono tag, top right (ILUSTRASI) */
const Tag: React.FC<{ text: string; at: number; out: number }> = ({ text, at, out }) => {
  const t = useT();
  const p = fade(t, at, out, 0.2);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", right: 54, top: 122, opacity: p, background: "rgba(10,12,14,0.72)", color: "white", fontFamily: mono, fontWeight: 700, fontSize: 24, letterSpacing: 2, padding: "6px 14px", borderRadius: 8 }}>
      {text}
    </div>
  );
};

/** dark glass card used by the clocks / timer / formula */
const Card: React.FC<{ p: number; top: number; children: React.ReactNode; w?: number }> = ({ p, top, children, w = 900 }) => (
  <div style={{ position: "absolute", left: (1080 - w) / 2, width: w, top, opacity: p, transform: `translateY(${(1 - p) * 20}px)` }}>
    <div style={{ background: "rgba(30,44,72,0.74)", borderRadius: 28, padding: "22px 34px", boxShadow: "0 10px 30px rgba(0,0,0,0.35)", border: "2px solid rgba(255,255,255,0.10)" }}>{children}</div>
  </div>
);
const Lbl: React.FC<{ children: React.ReactNode; c?: string }> = ({ children, c = "#9fb3c8" }) => (
  <div style={{ fontFamily: mono, fontWeight: 700, fontSize: 26, letterSpacing: 2, color: c }}>{children}</div>
);
const Big: React.FC<{ children: React.ReactNode; c?: string; s?: number }> = ({ children, c = G, s = 64 }) => (
  <div style={{ fontFamily: mono, fontWeight: 800, fontSize: s, color: c, letterSpacing: -1, lineHeight: 1.1, fontVariantNumeric: "tabular-nums" }}>{children}</div>
);

/* ---------- hook: the phone does NOT send (arrow up crossed out) ---------- */
const NoUplink: React.FC = () => {
  const t = useT();
  const f = useCurrentFrame();
  const p = fade(t, 0.5, 3.4);
  if (p <= 0) return null;
  const a = PROJ.phone[f];
  if (!a) return null;
  const x = a[0], y = a[1] - 40;
  const grow = ip(t, [0.5, 1.3], [0, 1]);
  const cross = ip(t, [1.5, 1.9], [0, 1]);
  const top = y - 520 * grow;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: p }}>
      <line x1={x} y1={y} x2={x} y2={top} stroke="white" strokeWidth={10} strokeDasharray="26 18" strokeLinecap="round" />
      <polygon points={`${x - 34},${top + 40} ${x + 34},${top + 40} ${x},${top - 14}`} fill="white" />
      <g transform={`translate(${x},${y - 270}) scale(${cross})`}>
        <circle r={74} fill="rgba(255,77,66,0.92)" />
        <line x1={-34} y1={-34} x2={34} y2={34} stroke="white" strokeWidth={14} strokeLinecap="round" />
        <line x1={34} y1={-34} x2={-34} y2={34} stroke="white" strokeWidth={14} strokeLinecap="round" />
      </g>
    </svg>
  );
};

/* ---------- the satellite's message, ticking (39.7 - 46.8) ---------- */
const Message: React.FC = () => {
  const t = useT();
  const p = fade(t, 40.0, 44.85, 0.3);
  if (p <= 0) return null;
  const s = Math.max(0, t - 40.0);
  const us = Math.floor((s % 1) * 1e6).toString().padStart(6, "0");
  const sec = Math.floor(s).toString().padStart(2, "0");
  return (
    <Card p={p} top={250} w={860}>
      <Lbl c="#7fc4ff">SATELIT GPS 07 · TERUS MEMANCARKAN</Lbl>
      <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 46, color: "white", marginTop: 8 }}>“Ini aku, satelit 07.</div>
      <div style={{ display: "flex", alignItems: "baseline", gap: 18, marginTop: 4 }}>
        <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 46, color: "white" }}>Sekarang jam</div>
        <Big c={K.yellow} s={50}>
          10:00:{sec},{us}”
        </Big>
      </div>
    </Card>
  );
};

/* ---------- signal timer: radius of the wave / c (matches space19.signal) ---------- */
const A_TR = 44.6, B_TR = 53.6, R0 = 12.0, DIST = 21099.7, C_KM = 299792.458;
const radius = (t: number) => {
  const u = Math.min(Math.max((t - A_TR) / (B_TR - A_TR), 0), 1);
  return u > 0 ? R0 * Math.pow(DIST / R0, u) : 0;
};
const Timer: React.FC = () => {
  const t = useT();
  const p = fade(t, 46.9, 53.3, 0.3);
  if (p <= 0) return null;
  const r = radius(t);
  const sec = (r / C_KM).toFixed(4).replace(".", ",");
  const km = Math.round(r).toLocaleString("de-DE");
  return (
    <Card p={p} top={1080} w={820}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
        <div>
          <Lbl>WAKTU TEMPUH SINYAL</Lbl>
          <Big c={K.yellow} s={78}>
            {sec} <span style={{ fontSize: 40 }}>detik</span>
          </Big>
        </div>
        <div style={{ textAlign: "right" }}>
          <Lbl>JARAK</Lbl>
          <Big s={48}>{km} km</Big>
        </div>
      </div>
      <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 24, color: "#9fb3c8", marginTop: 6 }}>kecepatan cahaya ≈ 300.000 km / detik</div>
    </Card>
  );
};
const Formula: React.FC = () => {
  const t = useT();
  const p = fade(t, 53.3, 56.6, 0.3);
  if (p <= 0) return null;
  return (
    <Card p={p} top={1080} w={900}>
      <Lbl>HP MENGHITUNG JARAK</Lbl>
      <Big s={50}>
        0,0704 dtk × 300.000 km/dtk
      </Big>
      <Big c={K.yellow} s={70}>
        ≈ 21.100 km
      </Big>
    </Card>
  );
};

/* ---------- two clocks: Earth vs satellite, one day in time-lapse (92 - 106.6) ---------- */
const Clocks: React.FC = () => {
  const t = useT();
  const p = fade(t, 92.4, 106.6, 0.35);
  if (p <= 0) return null;
  const day = ip(t, [96.0, 106.0], [0, 1], (x) => x);
  const secs = day * 86400;
  const hh = Math.floor(secs / 3600), mm = Math.floor((secs % 3600) / 60), ss = Math.floor(secs % 60);
  const pad = (n: number) => n.toString().padStart(2, "0");
  const base = `${pad(hh)}:${pad(mm)}:${pad(ss)}`;
  const lead = 38 * day; // microseconds gained by the satellite clock
  const row = (name: string, c: string, us: number) => (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginTop: 6 }}>
      <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 38, color: c }}>{name}</div>
      <Big s={52} c={c}>
        {base},{Math.floor(us).toString().padStart(6, "0").slice(0, 6)}
      </Big>
    </div>
  );
  return (
    <Card p={p} top={240} w={940}>
      <div style={{ display: "flex", justifyContent: "space-between" }}>
        <Lbl>JAM DI BUMI vs JAM DI SATELIT</Lbl>
        <Lbl c={K.yellow}>{t >= 96 ? "1 HARI DIPERCEPAT" : ""}</Lbl>
      </div>
      {row("Bumi", G, 0)}
      {row("Satelit", "#7fe0a0", lead)}
      <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 8 }}>
        <div style={{ background: "rgba(127,224,160,0.16)", borderRadius: 999, padding: "4px 18px", fontFamily: mono, fontWeight: 800, fontSize: 32, color: "#7fe0a0" }}>
          satelit lebih cepat +{lead.toFixed(1).replace(".", ",")} µs
        </div>
      </div>
    </Card>
  );
};

/* ---------- the blue dot drifts 10 km in a day without the correction (106.9 - 112.6) ---------- */
const Drift: React.FC = () => {
  const t = useT();
  const p = fade(t, 107.0, 112.6, 0.35);
  if (p <= 0) return null;
  const s = 0.9, CW = 760 * s, CH = 860 * s, L = (1080 - CW) / 2, TOP = 330;
  const sx = 380 * s, sy = 515 * s, km = 42.2 * s;
  const u = ip(t, [108.2, 111.8], [0, 1], (x) => x);
  const dx = (10 * km * u) / Math.SQRT2, dy = (-10 * km * u) / Math.SQRT2;
  return (
    <div style={{ position: "absolute", left: L, top: TOP, width: CW, height: CH + 70, opacity: p }}>
      <div style={{ position: "relative", width: CW, height: CH, borderRadius: 40, overflow: "hidden", border: "10px solid #1b2230", boxShadow: "0 16px 40px rgba(0,0,0,0.45)" }}>
        <Img src={staticFile("drift_map.png")} style={{ width: CW, height: CH }} />
        <svg width={CW} height={CH} style={{ position: "absolute", inset: 0 }}>
          <line x1={sx} y1={sy} x2={sx + dx} y2={sy + dy} stroke="#ff4d42" strokeWidth={6} strokeDasharray="14 10" />
          <circle cx={sx} cy={sy} r={20} fill="#ff4d42" stroke="white" strokeWidth={5} />
          <circle cx={sx + dx} cy={sy + dy} r={70} fill="rgba(66,133,244,0.2)" />
          <circle cx={sx + dx} cy={sy + dy} r={26} fill="#2876ec" stroke="#d4d6d8" strokeWidth={9} />
        </svg>
        <div style={{ position: "absolute", left: sx - 70, top: sy + 30, fontFamily: sans, fontWeight: 800, fontSize: 30, color: "white", background: "#ff4d42", borderRadius: 999, padding: "2px 16px" }}>kamu</div>
        <div style={{ position: "absolute", right: 24, bottom: 22, fontFamily: mono, fontWeight: 800, fontSize: 30, color: K.ink, background: "rgba(216,216,210,0.95)", borderRadius: 12, padding: "4px 14px" }}>
          +{(10 * u).toFixed(1).replace(".", ",")} km
        </div>
      </div>
      <div style={{ marginTop: 14, textAlign: "center", fontFamily: sans, fontWeight: 800, fontSize: 36, color: "white", textShadow: "0 3px 8px rgba(0,0,0,0.7)" }}>tanpa koreksi: ±10 km per hari</div>
    </div>
  );
};

/** closing credit line */
const Credit: React.FC<{ at: number; out: number }> = ({ at, out }) => {
  const t = useT();
  const p = fade(t, at, out, 0.5);
  if (p <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 300, display: "flex", justifyContent: "center", opacity: p * 0.92 }}>
      <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 22, letterSpacing: 0.4, color: "white", textShadow: "0 2px 4px rgba(0,0,0,0.85)", textAlign: "center", lineHeight: 1.5 }}>
        Visualisasi 3D, bukan rekaman asli · satelit diperbesar
        <br />
        Sumber: gps.gov, ESA Navipedia, Penn State
      </div>
    </div>
  );
};

const C = { x: 540, y: 760 };
const N = (p: Omit<React.ComponentProps<typeof Pill>, "x" | "y">) => <Pill {...C} dy={-440} noLine {...p} />;
/** under the clock card, above the satellite (hero close-up) */
const N2 = (p: Omit<React.ComponentProps<typeof Pill>, "x" | "y">) => <Pill x={540} y={640} dy={0} noLine {...p} />;

/** all overlays on the GLOBAL timeline (seconds = voice time) */
export const Overlays: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <Tag text="ILUSTRASI" at={0.4} out={143.8} />
    {/* HOOK */}
    <NoUplink />
    <N text="HP tidak mengirim apa-apa" at={1.9} out={3.5} dot={K.red} size={40} />
    <At name="phone" text="tapi HP tahu kamu di sini" at={3.7} out={6.5} dy={-330} dot={K.blue} size={38} />
    <N text="selisih beberapa meter" at={6.6} out={8.4} dot={K.yellow} size={42} />
    <N text="Kok bisa?" at={8.5} out={10.0} dot={K.red} size={56} />
    {/* 1983 */}
    <BigNum at={10.3} out={13.0} num="1983" top={300} size={180} color={G} />
    <At name="anc" text="Anchorage" sub="BERANGKAT" at={13.2} out={17.3} dy={-200} dot={K.cyan} size={34} />
    <At name="sel" text="Seoul" sub="TUJUAN" at={14.6} out={17.3} dy={-180} dot={K.cyan} size={34} />
    <At name="kamch" text="wilayah udara Uni Soviet" at={15.6} out={19.6} dy={-260} dot={K.red} size={34} />
    <At name="sakh" text="ditembak jatuh" sub="SAKHALIN · 1 SEP 1983" at={17.6} out={19.95} dy={-260} dot={K.red} size={38} />
    <BigNum at={20.0} out={23.0} num="269" unit="ORANG" sub="TEWAS" top={300} size={170} color={G} />
    <N text="2 minggu kemudian" at={23.3} out={24.6} dot={K.cyan} size={42} />
    <BigNum at={24.7} out={31.0} num="GPS" sub="DIBUKA UNTUK PESAWAT SIPIL" top={300} size={170} color={G} />
    {/* how */}
    <BigNum at={32.6} out={35.0} num="31" unit="SATELIT" sub="MENGITARI BUMI" top={300} size={170} color={G} />
    <BigNum at={35.1} out={37.5} num="±20.200" unit="KM" sub="DI ATAS KITA" top={300} size={130} color={G} />
    <At name="clock" text="jam atom" sub="DI DALAM SATELIT" at={37.6} out={39.8} dy={-420} dot={K.green} size={40} />
    <Message />
    <N text="HP cuma mendengarkan" at={44.9} out={46.8} dot={K.green} size={40} />
    <Timer />
    <Formula />
    {/* circles */}
    <N text="satelit 1 → 1 lingkaran" sub="KAMU DI MANA SAJA DI GARIS INI" at={57.3} out={62.6} dot={CIRC[0]} size={38} />
    <N text="satelit 2 → bertemu di 2 titik" at={63.4} out={68.6} dot={CIRC[1]} size={36} />
    <N text="satelit 3 → tinggal 1 titik" at={69.4} out={74.6} dot={CIRC[2]} size={38} />
    <N text="satelit 4 → mengoreksi jam HP" sub="JAM HP JAUH KALAH TELITI" at={75.4} out={80.9} dot={CIRC[3]} size={36} />
    <At name="pin" text="KAMU" at={81.1} out={83.8} dy={-300} dot={K.blue} size={52} />
    {/* relativity */}
    <N text="masalah yang lebih aneh" at={83.9} out={86.5} dot={K.orange} size={40} />
    <BigNum at={86.7} out={88.9} num="1/1.000.000" unit="DETIK" sub="JAM MELESET SEDIKIT SAJA" top={300} size={96} color={G} />
    <BigNum at={89.0} out={91.8} num="300" unit="METER" sub="POSISI IKUT MELESET" top={300} size={170} color={G} />
    <Clocks />
    <N2 text="bukan rusak" at={96.0} out={97.2} dot={K.green} size={40} />
    <N2 text="gravitasi lebih lemah" sub="20.000 KM DARI BUMI" at={97.2} out={99.6} dot={K.cyan} size={40} />
    <N2 text="teori relativitas" sub="WAKTU BERJALAN LEBIH CEPAT" at={99.6} out={103.8} dot={K.yellow} size={40} />
    <BigNum at={103.9} out={106.6} num="+38" unit="µs" sub="SETIAP HARI" top={545} size={110} color={G} />
    <Drift />
    {/* the fix */}
    <N text="jam satelit disetel lebih lambat" sub="SEJAK MASIH DI BUMI" at={113.2} out={117.5} dot={K.green} size={36} />
    <At name="diego" text="stasiun darat" sub="MENGIRIM KOREKSI KE SATELIT" at={115.6} out={120.4} dy={-330} dot={K.yellow} size={38} />
    <BigNum at={121.2} out={125.9} num="±5" unit="METER" sub="DI TEMPAT TERBUKA" top={300} size={170} color={G} />
    {/* closing */}
    <N text="jam atom dari luar angkasa" at={129.0} out={132.7} dot={K.green} size={38} />
    <N text="+ teori relativitas" at={132.8} out={134.7} dot={K.yellow} size={40} />
    <At name="head" text="kamu di sini" at={134.8} out={137.0} dy={-200} dot={K.blue} size={38} />
    <N text="dalam sekejap" at={137.5} out={140.0} dot={K.yellow} size={44} />
    <Credit at={140.4} out={143.9} />
  </AbsoluteFill>
);

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  AbsoluteFill,
  Sequence,
  staticFile,
  useCurrentFrame,
  useDelayRender,
  useVideoConfig,
} from "remotion";
import { createTikTokStyleCaptions } from "@remotion/captions";
import type { Caption, TikTokPage } from "@remotion/captions";
import { C, T, grotesk, ip } from "../theme";

const SWITCH_MS = 1300;
type Word = { text: string; fromMs: number; toMs: number };

const KEYWORDS = new Set(
  "centralia 1981 1962 1992 2002 2020 api tanah runtuh lubang meter uap gas beracun pennsylvania tambang batu bara lorong labirin sampah oksigen udara gagal selamat akar kongres dolar dirobohkan kode pos kosong asap grafiti lima ratusan berani"
    .split(" "),
);

const CaptionPage: React.FC<{ page: TikTokPage }> = ({ page }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const abs = page.startMs + (frame / fps) * 1000;
  return (
    <AbsoluteFill style={{ justifyContent: "flex-start", alignItems: "center", top: 1390 }}>
      <div
        style={{
          maxWidth: 860,
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "4px 16px",
          padding: "6px 10px",
          opacity: ip(frame, [0, 3], [0, 1]),
          translate: `0px ${ip(frame, [0, 5], [14, 0])}px`,
        }}
      >
        {page.tokens.map((t, i) => {
          const word = t.text.trim();
          const active = t.fromMs <= abs && t.toMs > abs;
          const key = KEYWORDS.has(word.toLowerCase().replace(/[^a-z]/g, ""));
          return (
            <span
              key={`${t.fromMs}-${i}`}
              style={{
                fontFamily: grotesk,
                fontWeight: 700,
                fontSize: 56,
                lineHeight: 1.12,
                padding: 0,
                color: active || key ? T.accent : C.white,
                display: "inline-block",

                textShadow: "0 3px 0 rgba(0,0,0,0.55), 0 0 18px rgba(0,0,0,0.55), 0 0 4px rgba(0,0,0,0.8)",
              }}
            >
              {word}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const Captions: React.FC = () => {
  const [words, setWords] = useState<Word[] | null>(null);
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => delayRender("captions"));
  const { fps } = useVideoConfig();

  const load = useCallback(async () => {
    try {
      const res = await fetch(staticFile("words.json"));
      setWords(await res.json());
      continueRender(handle);
    } catch (e) {
      cancelRender(e);
    }
  }, [continueRender, cancelRender, handle]);

  useEffect(() => {
    load();
  }, [load]);

  const pages = useMemo(() => {
    if (!words) return [];
    const caps: Caption[] = words.map((w, i) => ({
      text: (i === 0 ? "" : " ") + w.text,
      startMs: w.fromMs,
      endMs: w.toMs,
      timestampMs: (w.fromMs + w.toMs) / 2,
      confidence: null,
    }));
    return createTikTokStyleCaptions({ captions: caps, combineTokensWithinMilliseconds: SWITCH_MS }).pages;
  }, [words]);

  return (
    <AbsoluteFill>
      {pages.map((page, i) => {
        const next = pages[i + 1] ?? null;
        const start = Math.round((page.startMs / 1000) * fps);
        const end = Math.round(
          Math.min(next ? (next.startMs / 1000) * fps : Infinity, start + ((SWITCH_MS + 700) / 1000) * fps),
        );
        if (end - start <= 0) return null;
        return (
          <Sequence key={i} from={start} durationInFrames={end - start} name={`cap-${i}`}>
            <CaptionPage page={page} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

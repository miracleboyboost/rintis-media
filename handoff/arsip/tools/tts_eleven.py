"""ElevenLabs TTS per paragraph with character timestamps -> voice.mp3 + words.json + paras.json.

Usage: [GAPS="i:sec,..."] python3 tts_eleven.py <naskah_marked.txt> <outdir> [gap_seconds]
Markers {display|spoken} show `display` in captions but speak `spoken`.
API key is injected by the network proxy (header value is a placeholder).
"""
import base64, json, os, re, subprocess, sys, urllib.request

VOICE = "eESTQeTcGUli0jYysKtx"  # Senandika
MODEL = os.environ.get("TTS_MODEL", "eleven_v4")  # setelan user: v4, stability 0.5, similarity 0.75, clone strength rendah, Indonesian
src, out = sys.argv[1], sys.argv[2]
gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.45
# per-paragraph pause after paragraph i, e.g. GAPS="5:2.0,6:2.3" (aturan 48: beri waktu peragaan)
GAPS = {int(k): float(v) for k, v in (x.split(":") for x in os.environ.get("GAPS", "").split(",") if x)}
os.makedirs(out, exist_ok=True)
paras = [p.strip() for p in open(src).read().split("\n") if p.strip()]
MARK = re.compile(r"\{([^|}]+)\|([^}]+)\}")


def spoken(p):
    return MARK.sub(lambda m: m.group(2), p)


def tts(i, text, prev, nxt):
    cache = f"{out}/p{i:02d}.align.json"
    if os.path.exists(cache) and os.path.exists(f"{out}/p{i:02d}.mp3"):
        return json.load(open(cache))
    body = {
        "text": text,
        "model_id": MODEL,
        "language_code": "id",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0, "use_speaker_boost": True, "speed": 1.0},
    }
    if os.environ.get("TTS_CONTEXT") == "1":
        body["previous_text"], body["next_text"] = prev, nxt
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps(body).encode(),
        headers={"xi-api-key": "proxy-injected", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.load(r)
    open(f"{out}/p{i:02d}.mp3", "wb").write(base64.b64decode(d["audio_base64"]))
    json.dump(d["alignment"], open(cache, "w"))
    return d["alignment"]


def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).decode())


words, meta, t0 = [], [], 0.0
sp = [spoken(p) for p in paras]
for i, p in enumerate(paras):
    al = tts(i, sp[i], sp[i - 1] if i else "", sp[i + 1] if i + 1 < len(sp) else "")
    chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    # map spoken words -> display tokens
    disp_tokens = []
    pos = 0
    for m in re.finditer(r"\{([^|}]+)\|([^}]+)\}(\S*)|\S+", p):
        if m.group(1):
            disp_tokens.append((m.group(1) + m.group(3), len(m.group(2).split())))
        else:
            disp_tokens.append((m.group(0), 1))
    # spoken word spans from alignment
    spans, cur, cs = [], "", None
    for c, a, b in zip(chars, st, en):
        if c.isspace():
            if cur:
                spans.append((cur, cs, last))
            cur, cs = "", None
        else:
            if cs is None:
                cs = a
            cur += c
            last = b
    if cur:
        spans.append((cur, cs, last))
    k = 0
    for tok, n in disp_tokens:
        grp = spans[k : k + n]
        k += n
        if not grp:
            continue
        words.append({"w": tok, "s": round(t0 + grp[0][1], 3), "e": round(t0 + grp[-1][2], 3), "p": i})
    d = dur(f"{out}/p{i:02d}.mp3")
    meta.append({"i": i, "start": round(t0, 3), "end": round(t0 + d, 3), "text": MARK.sub(lambda m: m.group(1), p)})
    t0 += d + GAPS.get(i, gap)
    print(f"p{i:02d} {d:.2f}s words={len(spans)} disp={sum(n for _, n in disp_tokens)}", flush=True)

# concat with silence gaps
lst = []
for i in range(len(paras)):
    lst.append(f"{out}/p{i:02d}.mp3")
fc = "".join(f"[{i}:a]apad=pad_dur={GAPS.get(i, gap)}[a{i}];" for i in range(len(lst))) + "".join(f"[a{i}]" for i in range(len(lst))) + f"concat=n={len(lst)}:v=0:a=1[o]"
cmd = ["ffmpeg", "-y", "-v", "error"]
for f in lst:
    cmd += ["-i", f]
cmd += ["-filter_complex", fc, "-map", "[o]", "-ar", "44100", "-b:a", "160k", f"{out}/voice.mp3"]
subprocess.check_call(cmd)
json.dump(words, open(f"{out}/words.json", "w"), ensure_ascii=False, indent=0)
json.dump(meta, open(f"{out}/paras.json", "w"), ensure_ascii=False, indent=1)
print("total", round(dur(f"{out}/voice.mp3"), 2))

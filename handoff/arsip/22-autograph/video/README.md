# #22 Autograph Tower: Remotion

Copied from `handoff/arsip/21-piramida/video/`.

Setup (files not committed):
- `public/shots/full.mp4`: concat of the 15 parts on branch `autograph-render` (`ffmpeg -f concat -c copy`).
- `public/voice.mp3`, `public/words.json`: from `kisahdaribumi/22-autograph/audio/`.
- `public/sfx/`: `colab/gimli-video/public/sfx/*` + `handoff/arsip/09-n250/video/public/sfx/m2658.mp3`; `music_long.mp3` = `music.mp3` looped to 160 s.
- `public/fonts/`: from `colab/gimli-video/public/fonts/`.
- `src/proj.ts`: `python3 gen_proj.py proj.json` (proj.json from the render branch).

Render: `bash final.sh`. Thumbnail: `npx remotion still src/index.ts T-autograph out/thumb_22_autograph.png` (bg = frame at 131 s).

Notes:
- Anchors in proj.json ignore the exaggerated sway; labels near the spire during the sway use the centred `N` pill (no leader line).
- Hero pile anchor leaves the frame bottom at 37–41 s, so the rebar cage label is a centred pill.

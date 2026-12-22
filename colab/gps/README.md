# #19 GPS: Blender scenes

Two shots, rendered by `colab/render_gps.ipynb` (branch `gps-render`):

| shot | frames | what |
|---|---|---|
| `city` | 0–260, 3042–3455 (675) | `city19.py`: Jl. MH Thamrin from real data (`data/thamrin.npz`, cut from #10 Overture/OSM data by `data/prep_thamrin.py`), person holding a phone with a map (`data/screen_map.png` from `data/make_screen.py`). Camera A pushes over the shoulder into the screen (0–10.6 s); camera B comes back out and rises (127–144 s). |
| `space` | 301–3011 (2711) | `space19.py` + `geo19.py` (km, S1 at the origin, Earth centre at `geo19.C`): bright Earth, navy sky (rule 49), KAL 007 routes, 31 satellites on 6 orbits, hero satellite with a hinged panel and 3 atomic clocks, signal rings growing exponentially S1 → Jakarta (timer in Remotion = radius / c), 4 range circles with clock error shrinking to the true radius, the "kamu" pin, Diego Garcia uplink. |

- Timeline: `tl19.py` (voice 139.8 s, video 144 s). Cameras: `cam19.py` (space keys) and `city19.K_CITY`. Run `python3 cam19.py` for camcheck.
- Space zooms interpolate distance and frame height geometrically, so the destination stays in the frame.
- Joins: 10.6–12.8 s and 125.2–127 s are Remotion map-app zooms (phone map ⇄ Earth render).
- `shots19.py -- shot=space|city views=...json` renders preview stills; `proj=1` writes the label anchors per frame.

# #20 Taipei 101: Blender scene

One shot, 2,976 frames (124 s at 24 fps), rendered by `colab/render_taipei.ipynb` (results on branch `taipei-render`).

| file | what |
|---|---|
| `blender/tl20.py` | timeline from the TTS paragraphs (voice 119.4 s, video 124 s), event windows `T_*` |
| `blender/tower20.py` | Taipei 101 (8 segments, notched plan, ruyi medallions, crown, spire), core and braces, 8 mega columns with concrete fill, outriggers every 8 floors, slabs, floor-89 gallery, piles and mat; tuned mass damper (41 plates, 8 cables, 8 dampers); growth via GN "cap" modifiers; 2-DOF sway simulation (`sway_series`) driving the tower lean and the ball swing |
| `blender/city20.py` | Taipei from Overture Maps (OSM-derived, ODbL) in `data/tpe_cut.npz` plus AWS Terrain Tiles DEM `data/dem.npz`; tower at the origin (`TW_NPZ`); terrain, roads, parks, river, 23k buildings, Taipei 101 Mall podium (`data/tpe_mall.npy`), trees |
| `blender/site20.py` | ground section in front of the site: soft soil layers, bedrock, 21 m pit (visible only during `T_CUT`) |
| `blender/people20.py` | visitors on the floor-89 gallery (MakeHuman CC0 data files) |
| `blender/cam20.py` | one continuous camera (rule 47), rides with the tower lean 84–116 s; `python3 cam20.py` runs camcheck (0 violations) |
| `blender/shots20.py` | renderer: `views=json`, `still=F,..`, `proj=1` (label anchors), frame range |
| `tools/` | data prep: `ov2npz.py` (Overture → npz), `dem_get.py` (terrain tiles), `clip_cut.py` (split map triangles on the cutaway edges) |

Preview (`res=0.25 samples=10`, 1 frame per second): white max 0.3%; interior mean ≥ 74 after the void fill lights. Movement is exaggerated for the building sway (tag "gerakan diperbesar" in Remotion); the ball swing is the real size (≈1 m).

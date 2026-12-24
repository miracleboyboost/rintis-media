# #22 Autograph Tower: Blender scene

"Kok bisa Autograph Tower (±383 m, tertinggi di Indonesia) berdiri di tanah lunak Jakarta?"

## Files

- `data/prep_agt.py`: cuts the real Jakarta map data (`colab/ahok/data/jkt_*.npz`, Overture Maps, ODbL) around Thamrin Nine. An extra step rotates everything +6° so the tower footprint is axis-aligned. Output: `data/agt.npz`.
  - The Autograph and Luminary footprints are removed from the city and stored separately (`agt_fp`, `lum_fp`).
  - Monas position is stored, 2.7 km to the north.
- `tools/clip_cut.py`: splits road, green and water triangles exactly along the cutaway and pit edges, so the cut leaves straight borders. Runs in place on `agt.npz`.
- `blender/tl22.py`: timeline (seconds) taken from `kisahdaribumi/22-autograph/audio/paras.json`.
- `blender/tower22.py`: the tower and the underground. Every growing part uses GN `cap` (from #20).
  - **Tower:** tall glass shaft plus a lower west block up to floor 49, a dark slot at the joint, 75 floors at 4.6 m, a spire up to 382.9 m, and an offset core.
  - **Construction:** perimeter columns, the belt truss on floors 34–36, a climbing formwork rig and a tower crane.
  - **Underground:** bored piles to −85 m (front row = section strips on the plane), hero pile animation (rig, auger, bentonite, cage, tremie, concrete), friction arrows, diaphragm walls, excavators, raft rebar, raft, and B1–B5.
- `blender/site22.py`: soil section of Jakarta alluvium (soft grey clay, sand lenses, stiff clay; no bedrock), plus the spoil block dug out in `T_DIG`.
- `blender/city22.py`: flat Jakarta made from real footprints, roads, green, water and trees, plus Luminary Tower and Monas.
- `blender/people22.py`: plaza people (ending) and 2 site workers (MakeHuman CC0 data).
- `blender/cam22.py`: ONE continuous camera (rule 47). `python3 cam22.py` runs camcheck (FLOW 0.35 / YAW 12) and checks that the camera never goes underground outside the open cut.
- `blender/shots22.py`: render entry point. Arguments:
  - `views=`, `still=` and `proj=1` work as in #20.
  - `nocity=1` and `nopeople=1` give fast tests.

## Exaggerations (marked ILUSTRASI in Remotion)

- Sink and tilt in the "problem" part: 9 m and 3.2°.
- Sway: top about 7 m without the belt and 0.4× with it. The real numbers are not published; this is shown only for comparison.
- The friction arrows and the belt-truss glow.

## Local preview

```bash
MH_DATA=../../istiqlal/data/mh ~/bpyenv/bin/python shots22.py -- res=0.5 samples=10 f0=0 f1=3599 step=24 out=/tmp/q22
```

Render in Colab with `colab/render_autograph.ipynb`. Output goes to branch `autograph-render`.

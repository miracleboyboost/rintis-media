"""#12 Abu Simbel timeline: shots cut at sentence pauses (word times from audio/words.json), 24 fps.
Each shot: f=(first, last frame), still=[frame] for held stills (Remotion adds a slight push), otherwise animated."""
FPS = 24
NF = 3125          # 130.2 s: voice ends 125.66 s + quiet ending


def fr(t):
    return int(round(t * FPS))


_CUTS = [  # name, start time (s), kind
    ("A", 0.00, "still"), ("B", 3.40, "still"), ("C", 6.72, "still"), ("D", 9.30, "still"), ("E", 11.88, "still"),
    ("F", 15.84, "still"), ("G", 20.60, "still"), ("H", 24.64, "anim"), ("I", 27.68, "still"), ("J", 30.72, "still"),
    ("K", 35.45, "still"), ("L", 40.17, "still"), ("M", 45.85, "anim"), ("N", 52.02, "anim"), ("O", 58.02, "still"),
    ("P", 63.55, "pair"), ("Q", 69.55, "still"), ("R", 72.19, "anim"), ("S", 75.46, "still"), ("T", 79.86, "anim"),
    ("U", 81.74, "still"), ("V", 83.80, "still"), ("W", 86.92, "still"), ("X", 91.64, "still"), ("Y", 97.16, "anim"),
    ("Z", 100.30, "still"), ("AA", 105.58, "anim"), ("AB", 112.86, "still"), ("AC", 117.58, "still"),
    ("AD", 120.10, "still"), ("AE", 123.02, "anim"),
]

SHOTS = {}
for i, (n, t, kind) in enumerate(_CUTS):
    a = fr(t)
    b = fr(_CUTS[i + 1][1]) - 1 if i + 1 < len(_CUTS) else NF - 1
    s = {"f": (a, b), "kind": kind}
    if kind == "still":
        s["still"] = [a]
    elif kind == "pair":
        s["still"] = [a, b]
    SHOTS[n] = s

for _n in ("Z", "AA", "AB"):
    SHOTS[_n].update(interior=True, exposure=1.2)

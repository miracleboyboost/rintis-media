"""#13 Baiturrahman timeline: cuts at sentence pauses (word onsets from audio/words.json minus 0.15 s), 24 fps.
still = one frame held in Remotion (slight push); anim = every frame rendered."""
FPS = 24
NF = 2775          # 115.6 s: voice ends 111.6 s + quiet ending

_CUTS = [  # name, start (s), kind
    ("A", 0.00, "still"), ("B", 3.13, "still"), ("C", 6.18, "still"), ("D", 9.30, "still"), ("D2", 12.34, "still"),
    ("E", 15.14, "still"), ("F", 18.58, "still"), ("F2", 20.90, "still"), ("G", 25.31, "anim"), ("H", 28.51, "still"),
    ("I", 31.48, "still"), ("J", 34.84, "anim"), ("K", 39.40, "anim"), ("L", 44.04, "still"), ("M", 47.32, "anim"),
    ("N", 50.84, "still"), ("O", 54.20, "still"), ("P", 58.32, "still"), ("Q", 61.42, "anim"), ("R", 63.98, "anim"),
    ("S", 66.06, "anim"), ("T", 69.10, "still"), ("U", 71.34, "still"), ("V", 73.60, "anim"), ("W", 79.77, "still"),
    ("X", 82.65, "still"), ("Y", 85.94, "still"), ("Z", 88.26, "still"), ("AA", 90.34, "anim"), ("AB", 95.95, "still"),
    ("AC", 101.47, "still"), ("AD", 104.67, "still"), ("AE", 107.33, "anim"),
]


def fr(t):
    return int(round(t * FPS))


SHOTS = {}
for i, (n, t, kind) in enumerate(_CUTS):
    a = fr(t)
    b = fr(_CUTS[i + 1][1]) - 1 if i + 1 < len(_CUTS) else NF - 1
    s = {"f": (a, b), "kind": kind}
    if kind == "still":
        s["still"] = [a]
    SHOTS[n] = s

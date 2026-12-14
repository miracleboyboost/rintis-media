"""Aturan 46: cek kamera "muter-muter" SEBELUM preview dan Colab.

Pakai:
    import numpy as np, camcheck
    pos, tgt = world.camera_arrays()[:2]      # (N,3) posisi kamera dan titik tatap per frame
    camcheck.report(pos, tgt, fps=24)         # cetak detik yang melanggar; return jumlah pelanggaran

Batas (feedback user 14 Des, #11 Woyla: "muter muter ga jelas, bikin pusing"):
  - putaran arah pandang (yaw) rata-rata per 1 detik  <= 20 derajat/detik
  - total putaran dalam jendela 5 detik               <= 60 derajat
  - tidak boleh bolak-balik kiri-kanan (>10 derajat tiap arah) dalam 3 detik
  - kemiringan pandang (pitch) berubah                <= 15 derajat/detik
  - frame top-down (pitch < -75) dilewati: yaw di sana tidak bermakna
  - "aliran" = kecepatan kamera / jarak ke titik tatap <= 0.35 per detik
    (santai: 3 m dari objek -> maks 1 m/dtk; 100 m -> 35 m/dtk). Di #11 latihan
    nembak 1.2-2.0/dtk dan lompatan ke Bangkok 7.5/dtk = bikin pusing.
"""
import numpy as np

YAW_1S, YAW_5S, PITCH_1S, REV_DEG, FLOW = 20.0, 60.0, 15.0, 10.0, 0.35


def angles(pos, tgt):
    d = np.asarray(tgt, float) - np.asarray(pos, float)
    yaw = np.degrees(np.unwrap(np.arctan2(d[:, 1], d[:, 0])))
    pitch = np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])))
    return yaw, pitch


def report(pos, tgt, fps=24, quiet=False):
    yaw, pitch = angles(pos, tgt)
    n = len(yaw)
    ok = pitch > -75
    dy = np.diff(yaw) * (ok[1:] & ok[:-1])
    dp = np.diff(pitch)
    pos, tgt = np.asarray(pos, float), np.asarray(tgt, float)
    flow = np.linalg.norm(np.diff(pos, axis=0), axis=1) * fps / np.maximum(np.linalg.norm(tgt - pos, axis=1)[1:], 1.0)
    bad = []
    for s in range(0, n - fps, fps):
        y1 = abs(dy[s:s + fps].sum())
        p1 = abs(dp[s:s + fps].sum())
        y5 = abs(dy[s:s + 5 * fps].sum())
        w = dy[s:s + 3 * fps]
        rev = w[w > 0].sum() > REV_DEG and -w[w < 0].sum() > REV_DEG
        why = []
        if y1 > YAW_1S: why.append(f"yaw {y1:.0f}°/dtk")
        if y5 > YAW_5S: why.append(f"yaw {y5:.0f}° dlm 5 dtk")
        if rev: why.append("bolak-balik kiri-kanan")
        if p1 > PITCH_1S: why.append(f"pitch {p1:.0f}°/dtk")
        f1 = flow[s:s + fps].mean()
        if f1 > FLOW: why.append(f"terlalu cepat (aliran {f1:.2f}/dtk)")
        if why:
            bad.append((s // fps, ", ".join(why)))
    if not quiet:
        for sec, why in bad:
            print(f"  detik {sec:4d}: {why}")
        print(f"camcheck: {len(bad)} detik melanggar dari {n // fps} detik")
    return len(bad)

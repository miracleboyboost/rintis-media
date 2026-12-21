import re, json, sys
src = open("src/Shots.tsx").read()
pj = open("src/proj.ts").read(); P = json.loads(pj[pj.index("= ") + 2: pj.rstrip().rindex(";")])
for m in re.finditer(r'<At name="(\w+)" text="([^"]+)"[^>]*?at=\{([\d.]+)\} out=\{([\d.]+)\}', src):
    n, txt, a, b = m.group(1), m.group(2), float(m.group(3)), float(m.group(4))
    rows = P[n][int(a * 24): int(b * 24)]
    ok = [r for r in rows if r[2] and 80 < r[0] < 1000 and 300 < r[1] < 1600]
    print(f"{'OK ' if len(ok) == len(rows) else 'BAD'} {n:9s} {a:6.1f}-{b:6.1f} in {len(ok)}/{len(rows)}  first {rows[0][:2]} last {rows[-1][:2]}  {txt}")

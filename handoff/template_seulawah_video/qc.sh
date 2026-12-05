#!/bin/bash
# usage: ./qc.sh "S-Hook:80" "S-Plume:60" ...   -> out/qc/<id>_<frame>.jpg + out/qc/sheet.jpg
cd "$(dirname "$0")"
npx remotion bundle src/index.ts --out-dir build --log=error >/dev/null 2>&1 || { echo "bundle failed"; npx remotion bundle src/index.ts --out-dir build 2>&1 | tail -20; exit 1; }
files=()
for job in "$@"; do
  id=${job%%:*}; fr=${job##*:}
  f=out/qc/${id}_${fr}.jpg
  npx remotion still build "$id" "$f" --frame="$fr" --log=error --timeout=120000 2>&1 | grep -iE "error|fail" | head -5
  files+=("$f")
done
/home/user/bpyenv/bin/python - "${files[@]}" <<'PY'
import sys
from PIL import Image
fs=[f for f in sys.argv[1:]]
ims=[Image.open(f).convert('RGB').resize((360,640)) for f in fs]
s=Image.new('RGB',(360*len(ims),640))
for i,im in enumerate(ims): s.paste(im,(i*360,0))
s.save('out/qc/sheet.jpg',quality=88)
print('sheet', fs)
PY

#!/bin/bash
# render first/mid/last stills of every shot for a contact-sheet review
export MH_DATA=/home/user/rintis-media/colab/istiqlal/data/mh
declare -A FR=([A1]=142 [A2]=98 [B1]=108 [C1]=170 [D1]=127 [D2]=190 [E1]=182 [E2]=101 [F1]=170 [G1]=86 [G2]=70 [G3]=156 [H1]=296)
for s in A1 A2 B1 C1 D1 D2 E1 E2 F1 G1 G2 G3 H1; do
  n=${FR[$s]}; m=$((n/2))
  /home/user/bpyenv/bin/python shots.py -- shot=$s engine=CYCLES res=0.3 samples=10 still=1,$m,$n out=../out/qc 2>&1 | grep -E "Saved|Error|Traceback"
done
echo DONE

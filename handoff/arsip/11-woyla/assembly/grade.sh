# highlight compression (rule 42): whites top out at ~#d6d6d6, mids untouched
cd /home/user/kisahdaribumi/11-woyla
for s in "$@"; do
  nice -n 10 ffmpeg -y -v error -i shots/$s.mp4 -vf "curves=all='0/0 0.7/0.68 1/0.84'" -c:v libx264 -crf 15 -preset medium -pix_fmt yuv420p shots_g/$s.mp4 && echo "graded $s"
done

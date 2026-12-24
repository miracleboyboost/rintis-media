# replace D local frames 320..353 (global 1871..1904) with full-res detour stills, then grade
set -e
S=/tmp/claude-0/-home-user-rintis-media/e631a8b6-0536-51cd-92f7-2b5aaf4049e0/scratchpad
cd /home/user/kisahdaribumi/11-woyla
rm -rf $S/dfr && mkdir -p $S/dfr
ffmpeg -v error -i shots/D.mp4 -q:v 1 -start_number 0 $S/dfr/f_%04d.png
for g in $(seq 1871 1904); do l=$((g-1551)); cp $S/full/shot_D/still_$g.png $(printf "$S/dfr/f_%04d.png" $l); done
cp shots/D.mp4 shots_v1/D_v2_pre_detour.mp4
ffmpeg -y -v error -framerate 24 -start_number 0 -i $S/dfr/f_%04d.png -c:v libx264 -crf 12 -preset medium -pix_fmt yuv420p shots/D.mp4
echo "frames: $(ffprobe -v error -count_frames -show_entries stream=nb_read_frames -of csv=p=0 shots/D.mp4)"
bash grade.sh D

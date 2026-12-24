set -e
cd /home/user/kisahdaribumi/11-woyla/video
npx remotion render src/index.ts Main out/main_raw.mp4 --concurrency=4 --crf=16 --timeout=120000 --log=error > out/render.log 2>&1
cd out
AF="loudnorm=I=-15:TP=-2:LRA=11:measured_I=-18.15:measured_TP=-2.82:measured_LRA=2.70:measured_thresh=-28.95:offset=0.25:linear=true,aresample=48000"
ffmpeg -y -v error -i main_raw.mp4 -an -c:v libx264 -b:v 4700k -preset slow -pass 1 -passlogfile p2 -f null -
ffmpeg -y -v error -i main_raw.mp4 -c:v libx264 -b:v 4700k -maxrate 9000k -bufsize 12000k -preset slow -pass 2 -passlogfile p2 -pix_fmt yuv420p -af "$AF" -c:a aac -b:a 192k -movflags +faststart kisahdaribumi_11_woyla.mp4
ls -la kisahdaribumi_11_woyla.mp4
ffmpeg -hide_banner -i kisahdaribumi_11_woyla.mp4 -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak|LRA):"
echo FINAL_DONE

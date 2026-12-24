set -e
cd /home/user/rintis-media/handoff/arsip/22-autograph/video
npx remotion render src/index.ts Main out/main_raw.mp4 --concurrency=4 --crf=16 --timeout=120000 --log=error > out/render.log 2>&1
cd out
M=$(ffmpeg -hide_banner -i main_raw.mp4 -af loudnorm=I=-15:TP=-2:LRA=11:print_format=json -f null - 2>&1 | python3 -c "import sys,json;t=sys.stdin.read();j=json.loads(t[t.rindex('{'):t.rindex('}')+1]);print(f\"measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}\")")
AF="loudnorm=I=-15:TP=-2:LRA=11:$M:linear=true,aresample=48000"
echo "$AF"
ffmpeg -y -v error -i main_raw.mp4 -an -c:v libx264 -b:v 4700k -preset slow -pass 1 -passlogfile p2 -f null -
ffmpeg -y -v error -i main_raw.mp4 -c:v libx264 -b:v 4700k -maxrate 9000k -bufsize 12000k -preset slow -pass 2 -passlogfile p2 -pix_fmt yuv420p -af "$AF" -c:a aac -b:a 192k -movflags +faststart kisahdaribumi_22_autograph.mp4
ls -la kisahdaribumi_22_autograph.mp4
ffmpeg -hide_banner -i kisahdaribumi_22_autograph.mp4 -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak|LRA):"
echo FINAL_DONE

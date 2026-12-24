cd /home/user/rintis-media/colab/woyla/blender
run(){ /home/user/bpyenv/bin/python shots11.py -- shot=$1 proj=1 lite=1 out=/home/user/kisahdaribumi/11-woyla/proj > /home/user/kisahdaribumi/11-woyla/proj/log_$1.txt 2>&1; echo "proj $1 rc=$?"; }
(run E; run A; run D) &
(run F; run C; run B; run G) &
wait; echo ALLDONE

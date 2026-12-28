. /g/strehl-work/tb-review-masters/env.sh
python -B -u "$D/$1" "${@:3}" > $D/$2.log 2>&1 &
echo $! > $D/$2.pid; cat /proc/$!/winpid >> $D/$2.pid; wait

#!/usr/bin/env bash
# run-arm.sh <label> <encoder command...>
# Runs one encode arm, then decodes it with dav1d and measures PSNR against
# the reference frame. Appends to $BENCH/results.tsv. Host CPU load is sampled
# before the arm starts.
set -u
BENCH=${BENCH:-D:/avif-bench}
W=${W:-9504}
H=${H:-6336}
label=$1
shift
load=$(powershell.exe -NoProfile -Command "(Get-CimInstance Win32_Processor).LoadPercentage" | tr -d '\r')
start=$(date +%s.%N)
"$@" > "$BENCH/$label.log" 2>&1
status=$?
end=$(date +%s.%N)
wall=$(python -c "print(f'{$end-$start:.1f}')")
out="$BENCH/$label.obu"
bytes=$(stat -c %s "$out" 2>/dev/null || echo 0)
ffmpeg -v error -y -c:v libdav1d -f obu -i "$out" -f rawvideo "$BENCH/dec.yuv"
psnr=$(python "$(dirname "$0")/psnr.py" "$BENCH/${SRCNAME:-src}.yuv" "$BENCH/dec.yuv")
rm -f "$BENCH/dec.yuv"
printf "%s\tstatus=%s\tload_before=%s\twall=%s\tbytes=%s\t%s\n" "$label" "$status" "$load" "$wall" "$bytes" "$psnr" | tee -a "$BENCH/results.tsv"

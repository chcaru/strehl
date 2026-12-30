# Starts one probe under the rules of the PC: bash run.sh SCRIPT [words].
# REVIEW_OUT: a scratch folder. LOCKS: the folder of the flags. GUARD: the folder of memguard.py and mem.ps1.
# stretch.flag lets a review of tb-retouch run light Python while its words name it. Any other flag stops everything.
O=${REVIEW_OUT:?a scratch folder}; HERE=$(cd "$(dirname "$0")" && pwd)
for f in "$LOCKS"/*.flag; do
  [ -e "$f" ] || continue
  [ "$(basename "$f")" = stretch.flag ] && grep -q "the reviewer of tb-retouch (its probes" "$f" && continue
  echo "NOT STARTED, $(basename "$f") stands: $(head -c 300 "$f")"; exit 1
done
room=$(pwsh -NoProfile -File "$GUARD/mem.ps1" | sed 's/room_gb=\([0-9]*\).*/\1/' | tail -1)
[ "${room:-0}" -ge 14 ] || { echo "NOT STARTED, room is ${room:-unknown} GB"; exit 1; }
W=$(cygpath -w "$O"); mkdir -p "$O"/{store,home,local,temp,out}
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 BENCH_STORE="$W\\store" BENCH_HOME="$W\\home" LOCALAPPDATA="$W\\local" APPDATA="$W\\local" TEMP="$W\\temp" TMP="$W\\temp" REVIEW_OUT="$W" GUARD
unset BENCH_PROGRAM
exec python -B "$HERE/under.py" "$@"

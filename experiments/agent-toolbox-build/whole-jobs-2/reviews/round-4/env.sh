export G=/g/strehl-work/tb-review-wholejobs4 W=/c/strehl-scratch/impl/wt/tb-review-wholejobs4
for v in $(env | grep -oE '^(BENCH|STREHL|RAYON)_[A-Z_0-9]*'); do unset $v; done
export LOCALAPPDATA='G:\strehl-work\tb-review-wholejobs4\local' APPDATA='G:\strehl-work\tb-review-wholejobs4\local' TEMP='G:\strehl-work\tb-review-wholejobs4\tmp' TMP='G:\strehl-work\tb-review-wholejobs4\tmp'
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1
room() { powershell -NoProfile -ExecutionPolicy Bypass -File C:/strehl-scratch/impl/root/mem.ps1 | sed -n 's/^room_gb=\([0-9]*\).*/\1/p'; }
# gate N command...: starts the command only where no quiet flag stands and N GB can be promised; else it looks again
gate() { local need=$1 r; shift
  while :; do
    r=$(room)
    if [ -n "$r" ] && [ "$r" -ge "$need" ] && ! ls /c/strehl-scratch/impl/locks | grep -qi quiet; then break; fi
    sleep 20
  done
  "$@"; }

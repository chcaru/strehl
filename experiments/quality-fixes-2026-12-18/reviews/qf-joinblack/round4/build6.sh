# One build slot by the builders' queue, for the arm "the rule with room and without the bound": cf3167b90 with OneExposure::rules() true for every form.
L=/c/strehl-scratch/impl/locks; T=$L/buildqueue/$(date +%Y%m%d-%H%M%S)-qf-review-joinblack.txt; echo "qf-review-joinblack arm" > $T; S=
trap 'rm -f "$T"; [ -n "$S" ] && rm -r "$S"' EXIT
while :; do
  if ls $L/buildqueue | sort | head -n 3 | grep -q "$(basename $T)"; then
    r=$(powershell -NoProfile -ExecutionPolicy Bypass -File C:/strehl-scratch/impl/root/mem.ps1 | sed 's/room_gb=\([0-9]*\).*/\1/')
    if [ "$r" -ge 20 ]; then for k in build.lock build2.lock build3.lock; do if mkdir $L/$k 2>/dev/null; then S=$L/$k; echo "qf-review-joinblack $(date)" > $S/owner.txt; break; fi; done; fi
  fi
  [ -n "$S" ] && break; sleep 10
done
echo slot $S; export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH" CARGO_INCREMENTAL=0 CARGO_TARGET_DIR=G:/strehl-work/qf-review-joinblack/target5 TEMP=G:/strehl-work/qf-review-joinblack/local TMP=G:/strehl-work/qf-review-joinblack/local LOCALAPPDATA=G:/strehl-work/qf-review-joinblack/local
cd /g/strehl-work/qf-review-joinblack/r5/src; cargo build --locked --release --jobs 4 -p strehl-cli --bin strehl; echo exit $?

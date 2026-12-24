# Tonight's slot. Started only after the root's "timings, go". Looks once a minute; starts when the flag is up, the lock is free and no build runs.
cd /c/strehl-scratch/impl/qf-c26; L=/c/strehl-scratch/impl/locks
for i in $(seq 90); do
  if [ -f $L/quiet.flag ] && [ ! -d $L/gpu.lock ] && ! tasklist | grep -qiE "^(cargo|rustc)"; then
    python -B night26.py --word > night.out 2>&1; echo "exit $?" >> night.out; tail -3 night.out; exit
  fi; sleep 60; done; echo "not started in 90 minutes"

export G=/g/strehl-work/tb-review-wholejobs2 W=/c/strehl-scratch/impl/wt/tb-review-wholejobs2
for v in $(env | grep -oE '^(BENCH|STREHL)_[A-Z_]+'); do unset $v; done
export LOCALAPPDATA='G:\strehl-work\tb-review-wholejobs2\local' TEMP='G:\strehl-work\tb-review-wholejobs2\tmp' TMP='G:\strehl-work\tb-review-wholejobs2\tmp' OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1

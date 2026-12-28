export G=/g/strehl-work/tb-review-wholejobs3 W=/c/strehl-scratch/impl/wt/tb-review-wholejobs3
for v in $(env | grep -oE '^(BENCH|STREHL)_[A-Z_0-9]*'); do unset $v; done
export LOCALAPPDATA='G:\strehl-work\tb-review-wholejobs3\local' APPDATA='G:\strehl-work\tb-review-wholejobs3\local' TEMP='G:\strehl-work\tb-review-wholejobs3\tmp' TMP='G:\strehl-work\tb-review-wholejobs3\tmp'
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1

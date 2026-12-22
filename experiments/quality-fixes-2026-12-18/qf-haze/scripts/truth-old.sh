# bash truth-old.sh <log> <arm> [...]     every cell of the old table, two truths
export PYTHONDONTWRITEBYTECODE=1
O=$1; shift; : > "$O"
for t in skin soft; do for sc in flat tilt step; do for n in 6 22 60; do for c in 1 0.3; do
python truth.py old $t $sc $n $c default=1 "$@" | sed "s/^scene \([a-z]*\)/c=$c scene \1-$t/" >> "$O" 2>&1
rm -rf "/c/strehl-scratch/impl/qf-haze/truth/w-$t-$sc-$n-$c"
done; done; done; done
echo finished >> "$O"

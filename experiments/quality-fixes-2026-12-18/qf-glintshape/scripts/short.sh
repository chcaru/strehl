# bash short.sh <window> "<name>@<power>=<form>" ... : read, make, and the few lines a choice is made by
. ./env.sh; W=$1; shift; O=G:/strehl-work/qf-glintshape; N=""; M=(); F=""; for a in "$@"; do n=${a%%[@=]*}; N="$N $n"; M+=("$n=form='$n'"); F="$F $n=$O/$W/v-$n.npy"; done
[ -n "$MADE" ] || python pair.py read $W "$@" | tail -1; [ -n "$MADE" ] || python pair.py make $W "${M[@]}" | tail -1
( export PYTHONPATH="$PYTHONPATH;G:\\strehl-work\\qf-glintshape\\rev"; cd /g/strehl-work/qf-glintshape/rev; python judge.py $W today=$O/$W/today.npy $F | grep -v "largest\|today  \|glints of" | cut -c1-120; python judge.py $W today=$O/$W/today.npy $F | grep largest | cut -c1-260; python tiles.py $W today=$O/$W/today.npy $F | grep -v "today  "| sed 's/new against.*foreign/foreign/'; python tornreal.py $W today=$O/$W/today.npy $F | sed 's/of the torn.*| //' )
python - $W $N <<'E2'
import sys, torch
for n in sys.argv[2:]:
    z = torch.load(f'G:/strehl-work/qf-glintshape/{sys.argv[1]}/pair/form-{n}.pt'); k = (z['m'] > .5) & (z['core'] < .05); c = z['count'][k][::7]; print('  ', n, 'planes that count at 2 px outside cores: middle %.2f, 10 %% %.2f' % (c.median(), c.quantile(.1)))
E2
[ $W = dragonfly ] || python thinkept.py $W $N | grep "of the sharp" | grep -v "today  \|round 4" | sed 's/of the sharp.*of today/of today/' | cut -c1-200

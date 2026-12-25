# bash ab.sh <window> "<name>@<power>=<form>" ... : read, make over the cure, and the quick lines
. ./env.sh; W=$1; shift; N=""; M=(); for a in "$@"; do n=${a%%[@=]*}; N="$N $n"; M+=("$n=form='$n'"); done
[ -n "$MADE" ] || python pair.py read $W "$@" | tail -1; python pair.py make $W "${M[@]}" | tail -1; python pairlines.py $W $N; bash tell.sh $W $N | grep -v "^(\|new:\|today  \|carried" | cut -c1-330; python thinkept.py $W $N | grep "of the sharp" | cut -c1-300

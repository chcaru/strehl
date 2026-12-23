cd /c/strehl-scratch/impl/qf-c25
python -B lane25.py batch/$1.txt > $1.out 2>&1; echo "$1 over $?" >> $1.out; tail -4 $1.out | cut -c1-200

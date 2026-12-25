. ./env.sh
while ! grep -q "by5 mask" ../log/planted.log; do sleep 5; done
for x in "beetle+0 66" "beetle+1 65" "scarab+0 91" "scarab+1 91"; do set -- $x; WIN=$1 NP=$2 python -u lane/run1.py && WIN=$1 NP=$2 python -u cures.py c2 && rm -f "../run/$1/out/"w?.npy "../run/$1/out/"e?.npy; done
echo halves done

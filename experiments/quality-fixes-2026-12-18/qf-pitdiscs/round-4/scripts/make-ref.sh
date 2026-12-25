# today's merge and the two-read form of one kept window, from its store folder on: bash make-ref.sh <window> <planes in it>
. ./env.sh; export WIN=$1 NP=$2; O=../run/$1/out
S='G:/strehl-work/tb3-window/store3'; [ -e ../store/$1/planes.bin ] || { mkdir -p ../store/$1; cp /g/strehl-work/tb3-window/store3/$1/* ../store/$1/; }
rm -f $O/blend7.npy $O/means*.pt; python lane/run1.py && python light.py prep && python forms.py Y3 && python fin.py Y3 'Q3:{"ev":[[2,2,8]],"worse":[0.5,1,0],"gate":[6,12]}' && python ref.py $1

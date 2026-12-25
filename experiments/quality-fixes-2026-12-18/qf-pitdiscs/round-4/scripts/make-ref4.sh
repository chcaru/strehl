# today's merge and the two-read form of round 4 of one kept window, from its store folder on: bash make-ref4.sh <window> <planes in it>
. ./env.sh; export WIN=$1 NP=$2
[ $1 = dragonfly ] || [ -e ../store/$1/planes.bin ] || { mkdir -p ../store/$1; cp /g/strehl-work/tb3-window/store3/$1/* ../store/$1/; }
python runr.py && python ownnoise.py && python q3.py Q && python end.py Q 'Q3r4:{}' && python ref.py $1:r4

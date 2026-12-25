# the final form Q1 and its neighbours on one window; Q3 is its two-read twin
. ./env.sh; X='"ev":[[2,2,8]]'; W='"worse":[0.5,1,0]'; G='"gate":[6,12]'
bash post.sh $1 Y0 "Q1:{$X,$W,$G}" "NG1:{$X,$W,\"gate\":[4,8]}" "NG2:{$X,$W,\"gate\":[8,16]}" "NE1:{\"ev\":[[2,1.4,2.8]],$W,$G}" "NE2:{\"ev\":[[2,4,16]],$W,$G}" "NW1:{$X,\"worse\":[0.35,0.7,0],$G}" "NW2:{$X,\"worse\":[0.7,1.4,0],$G}" "OE:{$W,$G}" "OW:{$X,$G}"
bash post.sh $1 Z1 "NK:{$X,$W,$G}"
bash post.sh $1 Y3 "Q3:{$X,$W,$G}"
for i in A B C D E F; do bash post.sh $1 Y$i "N$i:{$X,$W,$G}"; done

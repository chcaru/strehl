. ./env.sh; F='"floor":[1e-12,1e-3],"shrink":2,"passes":1'
export WIN=planted NP=131; python edit.py plant | tail -1; python runr.py; python q3.py Q; for k in 0 1 2 3 4 5 6 7; do rm -f ../run/planted/out/w$k.npy ../run/planted/out/e$k.npy; done
python end.py Q "W1:{$F,\"gate\":null}" "W4:{$F,\"gate\":[0,2]}" "W5:{$F,\"gate\":[2,6]}" "W6:{$F,\"gate\":null,\"worse\":[0.2,0.5]}"; python hairs9.py v-Q3r4 v-W1 v-W4 v-W5 v-W6; echo finished

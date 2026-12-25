. ./env.sh; S=/g/strehl-work/qf-pitdiscs/r2
until grep -q "== scarab placebo" ../log/chain2.txt; do sleep 4; done
cd $S/run/beetle/out && rm -f w?.npy e?.npy g?.npy pre-U* pre-Z* dead-Z* my-plain.npy raw-plain.npy levels-plain.pt v-c3.npy; cd $S/py
mkdir -p $S/store/dragonfly && cp /g/strehl-work/tb3-window/store3/dragonfly/* $S/store/dragonfly/ ; echo copied
until grep -q "^finished" ../log/chain2.txt; do sleep 4; done
cd $S/run/scarab/out && rm -f w?.npy e?.npy g?.npy pre-U* pre-Z* dead-Z* my-plain.npy raw-plain.npy levels-plain.pt v-c3.npy; cd $S/py
export WIN=dragonfly NP=151
python engine.py dragonfly:rule && python lane/run1.py && python light.py prep && python replay_vs_engine.py; python blocks.py prepare
O=$S/run/dragonfly/out; rm -f $O/my-plain.npy $O/raw-plain.npy $O/levels-plain.pt; cp $O/my-rule.npy $O/v-c2.npy; cp $O/my-rule.npy $O/v-c3.npy; python -c "import numpy as np; a=np.load('$O/my-rule.npy',mmap_mode='r'); np.save('$O/v-c2-mask.npy',np.ones(a.shape[:2],np.float32))"
python forms.py Y0 Y3; F='"ev":[[2,2,8]],"worse":[0.5,1,0],"gate":[6,12]'; bash post.sh dragonfly:151 Y0 "Q1:{$F}"; bash post.sh dragonfly:151 Y3 "Q3:{$F}"; python comb2.py v-Q1 v-Q3 my-rule; python rims.py v-Q1 v-Q3 where; rm $O/v-c2.npy $O/v-c3.npy $O/v-c2-mask.npy
python noise3r.py Y0 Q1; python noise3r.py Y3 Q3; echo finished

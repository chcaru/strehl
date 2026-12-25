. ./env.sh; G=G:/strehl-work/qf-glintshape; O=../out
python shape.py cross && python -c "
import numpy as np; from orient import upright; np.save('../out/cross-mine.npy', upright(0, np.load('../out/cross-shape/light.npy')))"
python plantlayer.py cross today=$G/cross/today.npy mine=$O/cross-mine.npy
python cross.py tell u2=$G/cross/v-u2.npy mine=$O/cross-mine.npy $(for n in today mine; do for r in lowpass4 layer4 layer8; do echo $n-$r=$O/cross-$n-$r.npy; done; done)
python plantlayer.py eighteen today=$G/eighteen/today.npy form=$G/eighteen/v-form.npy
python hairtell.py eighteen form=$G/eighteen/v-form.npy $(for n in today form; do for r in lowpass4 layer4 layer8; do echo $n-$r=$O/eighteen-$n-$r.npy; done; done)
for w in scarab beetle; do for l in G:/strehl-work/qf-glintshape/r4/out/$w-thin.json $O/$w-thinon.json; do python kept10.py $w $l today=$O/$w-up-today.npy r4+ring=$O/$w-lay-r4ring.npy r4+ring8=$O/$w-lay-r4ring8.npy joint+ring=$O/$w-lay-jointring.npy; done; done

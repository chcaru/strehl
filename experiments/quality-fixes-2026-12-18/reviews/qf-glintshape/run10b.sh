. ./env.sh; O=../out; L=G:/strehl-work/qf-glintshape/r4/out
for w in scarab beetle; do
 python up.py $w todayring=$O/$w-state/today.npy:layer:4 r4ring=$O/$w-r4.npy:layer:4 r4ring8=$O/$w-r4.npy:layer:8 jointring=$O/$w-joint.npy:layer:4
 rm -f $O/$w-up-*ring*.npy
 A="r4+layer=$O/$w-lay-r4.npy today+ring=$O/$w-lay-todayring.npy r4+ring=$O/$w-lay-r4ring.npy r4+ring8=$O/$w-lay-r4ring8.npy joint+ring=$O/$w-lay-jointring.npy"
 python tiles.py $w $A; python halo.py $w $A
 python kept10.py $w $L/$w-thin.json today=$O/$w-up-today.npy round4=$O/$w-up-r4.npy form=$O/$w-up-form.npy joint=$O/$w-up-joint.npy today+layer=$O/$w-lay-today.npy r4+layer=$O/$w-lay-r4.npy r4+ring=$O/$w-lay-r4ring.npy joint+ring=$O/$w-lay-jointring.npy
 WIN=$w python thinon.py
 python kept10.py $w $O/$w-thinon.json today=$O/$w-up-today.npy round4=$O/$w-up-r4.npy form=$O/$w-up-form.npy joint=$O/$w-up-joint.npy today+layer=$O/$w-lay-today.npy r4+layer=$O/$w-lay-r4.npy r4+ring=$O/$w-lay-r4ring.npy joint+ring=$O/$w-lay-jointring.npy
 rm -f $O/$w-ridge*.npy
 python tornreal.py $w today=$O/$w-up-today.npy round4=$O/$w-up-r4.npy form=$O/$w-up-form.npy today+layer=$O/$w-lay-today.npy r4+ring=$O/$w-lay-r4ring.npy joint+layer=$O/$w-lay-joint.npy joint+ring=$O/$w-lay-jointring.npy
done
python blind10.py

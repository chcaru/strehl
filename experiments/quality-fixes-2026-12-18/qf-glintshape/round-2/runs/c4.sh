. ./env.sh; O=/g/strehl-work/qf-glintshape; B="least=2,far=1,reach=16"
python cross.py tell p4=$O/cross/v-p4.npy q1=$O/cross/v-q1.npy q2=$O/cross/v-q2.npy 2>/dev/null
python pair.py read cross "i1@0=T4(G,$B,a=0,rival=(1,1.5))" "i2@0=T4(G,$B,a=.1,rival=(1.5,2.5))"
python pair.py make cross "i1=form='i1'" "i2=form='i2'"; python cross.py tell $(for n in i1 i2; do echo $n=$O/cross/v-$n.npy; done) 2>/dev/null
bash ab.sh scarab "i1@0=T4(G,$B,a=0,rival=(1,1.5))" "i2@0=T4(G,$B,a=.1,rival=(1.5,2.5))" "i3@0=T4(G,$B,a=0,s=1.)"
echo all told

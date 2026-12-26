. ./env.sh; O=/g/strehl-work/qf-glintshape; B="least=2,far=1,reach=16,a=.05,rival=(.7,1.1),apart=4"
F=("k1@0=T4(G,$B,fine=(.7,4))" "k2@0=T4(G,$B,fine=(1.,4))" "k3@0=T4(G,$B,fine=(.7,16))")
python pair.py read cross "${F[@]}"
python pair.py make cross "k1=form='k1'" "k2=form='k2'" "k3=form='k3'"; python cross.py tell $(for n in k1 k2 k3; do echo $n=$O/cross/v-$n.npy; done) 2>/dev/null
bash ab.sh scarab "${F[@]}"; python thinkept.py scarab k1 k2 | grep worst
echo all told

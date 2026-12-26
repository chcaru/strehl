. ./env.sh; O=/g/strehl-work/qf-glintshape; B="least=2,far=1,reach=16"
F=("j1@0=T4(G,$B,a=.05,rival=(.6,1.))" "j2@0=T4(G,$B,a=.05,rival=(1,1.5),apart=3)" "j3@0=T4(G,$B,a=.05,rival=(.7,1.1),apart=4)")
python pair.py read cross "${F[@]}"
python pair.py make cross "j1=form='j1'" "j2=form='j2'" "j3=form='j3'"; python cross.py tell $(for n in j1 j2 j3; do echo $n=$O/cross/v-$n.npy; done) 2>/dev/null
bash ab.sh scarab "${F[@]}"; python thinkept.py scarab j1 j2 | grep worst
echo all told

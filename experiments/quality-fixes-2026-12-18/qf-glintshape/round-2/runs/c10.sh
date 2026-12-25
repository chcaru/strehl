. ./env.sh; O=/g/strehl-work/qf-glintshape; B="least=2,far=1,reach=16,a=.1,rival=(1,1.5),broad=1.2"
F=("s1@0=T4(G,$B,inplane=(.1,.3))" "s2@0=T4(G,$B,inplane=(.1,.3),rival=(1.5,2.5))")
F[1]="s2@0=T4(G,least=2,far=1,reach=16,a=.1,broad=1.2,inplane=(.1,.3),rival=(1.5,2.5))"
python pair.py read cross "${F[@]}" "o1@0=T4(G,$B)"; python pair.py make cross "s1=form='s1'" "s2=form='s2'" "o1=form='o1'"; python cross.py tell o1=$O/cross/v-o1.npy s1=$O/cross/v-s1.npy s2=$O/cross/v-s2.npy 2>/dev/null
bash short.sh scarab "${F[@]}"
echo all told

. ./env.sh; O=/g/strehl-work/qf-glintshape; B="least=2,far=1,reach=16,a=0,rival=(1,1.5)"
F=("n1@0=T4(G,$B,broad=1.2)" "n2@0=T4(G,$B,broad=1.2,wherever=True)")
for w in cross scarab; do python pair.py read $w "${F[@]}"; python pair.py make $w "n1=form='n1'" "n2=form='n2'"
python after.py $w today:lowpass:4:T p4:layer:8:R n1:lowpass:4:n1L n2:lowpass:4:n2L; done
python cross.py tell $(for n in T R n1 n2 n1L n2L; do echo $n=$O/cross/v-$n.npy; done) 2>/dev/null
MADE=1 bash ab.sh scarab n1 n2 ; bash tell.sh scarab T R n1L | grep -v "^("|cut -c1-330
echo all told

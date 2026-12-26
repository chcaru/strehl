. ./env.sh; O=/g/strehl-work/qf-glintshape; FORM="T4(G,least=2,far=1,reach=16,a=0,rival=(1,1.5),broad=1.2)"
bash judged2.sh scarab T R n1 n1L p4 form
python noise2.py scarab "n1=$FORM"; python lined2.py scarab n1
python pair.py read cross "n1@0=$FORM"; python pair.py make cross "n1=form='n1'"; python after.py cross n1:lowpass:4:n1L; python cross.py tell n1=$O/cross/v-n1.npy n1L=$O/cross/v-n1L.npy 2>/dev/null
echo all told

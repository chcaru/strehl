. ./env.sh; O=/g/strehl-work/qf-glintshape; B="least=2,far=1,reach=16,a=.1"
python pair.py read cross "h1@0=T4(G,$B,line=dict(ramp=(.3,.6)))" "h2@0=T4(G,$B,line=dict(ramp=(.2,.4)))" "h0@0=T4(G,$B)"
python pair.py make cross "h1=form='h1'" "h2=form='h2'" "h0=form='h0'"; python cross.py tell $(for n in h0 h1 h2; do echo $n=$O/cross/v-$n.npy; done) 2>/dev/null
bash ab.sh scarab "h1@0=T4(G,$B,line=dict(ramp=(.3,.6)))" "h2@0=T4(G,$B,line=dict(ramp=(.2,.4)))" "h0@0=T4(G,$B)"
echo all told

# nb4.sh <window> <planes> <arms in one read>: the final form of round 4, its thirteen neighbours and four of its own, all lines
. ./env.sh; export WIN=$1 NP=$2; B=$3; O=../run/$1; python ownnoise.py; [ -e $O/out/w0.npy ] && [ -e $O/out/e2.npy ] || python runr.py | tail -1
cp ../../ref/$1-q3.npy $O/out/v-old3.npy 2>/dev/null; cp ../../ref/$1-q3-mask.npy $O/out/m-old3.npy 2>/dev/null
N=; [ $1 = glinthair -o $1 = planted ] || { N=noise; rm -f $O/n6-*.npy $O/out/noise-today.pt; }
python q3.py $N Q | tail -1; python end.py Q Q3r4: 'r4a:{"weighted":false,"own":null}' 'Ng1:{"gate":[4,8]}' 'Ng2:{"gate":[8,16]}' 'Ne1:{"ev":[1.4,2.8]}' 'Ne2:{"ev":[4,16]}' 'Nw1:{"worse":[0.35,0.7]}' 'Nw2:{"worse":[0.7,1.4]}' 'Ns1:{"shrink":1.5}' 'Ns2:{"shrink":3}' 'Nf1:{"floor":[1e-9,1e-3]}' 'Nf2:{"floor":[1e-16,1e-3]}'; rm -f $O/out/s-*.pt
X=(Q,h02=.6,h12=.6,h13=.2 Q,h02=.8,h12=.8,h13=.3 Q,tol=.15 Q,dead=.4 Q,dead=.6 Q,ped=10 Q,ped=40); M=(Nk1 Nk2 Nt1 Nd1 Nd2 Np1 Np2)
for ((i=0;i<7;i+=B)); do python q3.py $N ${X[@]:$i:$B} | tail -1; for ((u=i;u<i+B&&u<7;u++)); do python end.py ${X[$u]} ${M[$u]}:; rm -f "$O/out/s-${X[$u]}.pt"; done; done
for k in 0 1 2 3 4 5 6 7; do rm -f $O/out/w$k.npy $O/out/e$k.npy; done
L="Q3r4 r4a Nk1 Nk2 Nt1 Nd1 Nd2 Np1 Np2 Ng1 Ng2 Ne1 Ne2 Nw1 Nw2 Ns1 Ns2 Nf1 Nf2"; V=; for x in $L; do V="$V v-$x"; done
case $1 in glinthair) python glinthair.py $V 2>/dev/null;; planted) python hairs9.py $V;; *) python line6b.py $L; bash lines4.sh $1 $2 v-old3 $V;; esac
for x in $L; do case $x in N*) rm -f $O/out/v-$x.npy $O/out/m-$x.npy $O/n6-$x.npy;; esac; done; echo finished

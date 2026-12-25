. ./env.sh; export WIN=scarab NP=182 OMP_NUM_THREADS=5; python runr.py | tail -1; A="Q Q,power=64 Q,h02=.9,h12=.9,h13=.6,h23=.8,h34=.8 Q,dead=1000 Q,relief=1000"; python q3.py $A | tail -1
python - <<'P'
s=open('five4.py').read(); i=s.index("R['round 4']=arm()"); j=s.index("A=np.load(G/'out/my-rule.npy')")
s=s[:i]+"""fin=dict(weighted=True,own='ratio'); R['round 4']=arm(**fin); R['reviewed']=arm(floor=[1e-3,1e-3],shrink=0,passes=4)
for n,f_ in (('sharper keys',"Q,power=64"),('narrower keys',"Q,h02=.9,h12=.9,h13=.6,h23=.8,h34=.8"),('no light test',"Q,dead=1000"),('no excuse',"Q,relief=1000")): R[n]=arm(z=torch.load(G/f'out/s-{f_}.pt'),**fin); R[n+', everywhere']=arm(z=torch.load(G/f'out/s-{f_}.pt'),m=one,**fin)
"""+s[j:]; open('five5.py','w').write(s)
P
python five5.py Q x | grep -v "out of\|^$"; echo finished

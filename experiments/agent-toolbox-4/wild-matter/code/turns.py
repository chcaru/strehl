from spiral import reg,R; from known import *
f=Film()
for k in ('R_big','R_all','R_stig','L_low','L_stig','R_up','sheet','strip'):
    c=reg(*R[k]); n=c.max(-1); s=n>800; p=c[s]; d,b,r=f.orders(p,3); q=r>.05
    print(k,'pixels',q.sum(),'too pure (>.15) for turn 1,2,3',[round(float((b[q,j]<-.15).mean()),3) for j in range(3)],'| for all three',round(float((b[q].max(-1)<-.15).mean()),3),'| turn 1 nm 5..95 %',np.percentile(d[q,0],[5,50,95]).round(0),'turn 2',np.percentile(d[q,1],[5,50,95]).round(0))

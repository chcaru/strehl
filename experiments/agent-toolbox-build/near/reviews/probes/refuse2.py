from base import *
from bench import through, develop, stack
R=40
w=window(KEPT/SCARAB[2],at=(3885,1952),size=300)
with card('refuse'): a=fold(w,inside=(3885,1952,R),filled_by=w.build)
print('PRINT:',a,flush=True)
f=finish(w,light=a,filled_by=w.build); print('FINISH marks:',f.marks,flush=True)
t=through('green-scarab-a2',on=stack(os.environ['NEAR_MASTER']))
def tell(n,fn):
    try: v=fn(); print(n,'ANSWERED',flush=True); return v
    except Exception as e: print(n,type(e).__name__,str(e),flush=True)
tell('fold bare',lambda:t.lay((w,a,a.near)))
tell('whole bare',lambda:t.lay((w,w.whole,(3885,1952,R))))
tell('copy as plain array',lambda:t.lay((w,np.array(a.light),(3885,1952,R))))
b=tell('bare=True',lambda:t.lay((w,a,a.near),bare=True)); print(b)
m=tell('finish first',lambda:t.lay((w,f,a.near))); print(m)
p=S/'tmp'/'x-mend.png'; m.save(p,at=(3885,1952),size=150); print(sorted(q.name for q in p.parent.glob('x-mend*')), (p.parent/'x-mend.png.json').read_text())
d=np.abs(m.codes.astype(np.int32)-t.codes).max(-1); i,j=np.indices(d.shape,sparse=True); far=np.hypot(i+t.corner[1]-1952,j+t.corner[0]-3885)>R+2
print('differ inside',int((d>0).sum()),'outside r+2:',int(((d>0)&far).sum()))
v=t.lay((w,finish(w,light=w.whole,filled_by=w.build),(3885,1952,R))); print('own merge through finish differs at',int((v.codes!=t.codes).any(-1).sum()),'px')
p2=S/'tmp'/'x-dev.png'
print('develop:',tell('develop',lambda:develop(f,p2)))
print([ (q.name,q.read_text()[:600]) for q in p2.parent.glob('x-dev*json')])
for bad in (0,True,2.5): tell(f'most={bad}',lambda:lost(w,at='grid',most=bad))
tell('most with a place',lambda:lost(w,at=(3885,1952),most=5)); tell('shots=True?',lambda:lost(w,at='grid',shots=False))
print(through('green-scarab-a2'))

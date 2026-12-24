from look2 import *
N,K,F=rd('p4-none-r'),rd('p4-black-r'),rd('p4-off-r')
g=grad(code(K))-np.maximum(grad(code(N)),grad(code(F))); w=np.s_[2243:2643,7469:7869]; y,x=np.unravel_index(g[w].argmax(),(400,400)); y+=2243;x+=7469; print('worst',x,y,g[y,x])
for p in poly('p4-black-r'): d=depth(inside([p])); print('depth in area',d[y,x])
print('row',[(int(K[y,i].max()/257),int(N[y,i].max()/257)) for i in range(x-12,x+13)]); print('col',[(int(K[i,x].max()/257),int(N[i,x].max()/257)) for i in range(y-12,y+13)])
b=np.s_[y-50:y+50,x-50:x+50]; a=np.s_[y-200:y+200,x-200:x+200]
im=lambda v,st:shown(v[b],st).resize((400,400),Image.NEAREST)
sheet('black-worst.png',[[('key alone, x %d y %d'%(x-200,y-200),shown(N[a],0)),('Black over Keep, as exported',shown(K[a],0)),('the same +3',shown(K[a],3)),('x4, as exported',im(K,0)),('key alone x4',im(N,0))]])

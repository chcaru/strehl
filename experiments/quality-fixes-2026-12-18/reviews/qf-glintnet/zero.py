import sys; sys.argv[0]='x'
from held import *
for n in sys.argv[1:]:
    r=ranges(n); z=np.zeros_like(r['hi'][0]); w=opened(n); X,Y=w.where(0,0); E={}
    for k in ('off','whole'):
        E[k]=mesh(np.load(R/'folds'/f'{n}-{k}-card-mine.npy'),r,z,z); say(n+' '+k+': any mesh, held by a plane or not',E[k])
    e=np.where(E['whole']>1,E['whole'],0); l,c,st,mid=cv2.connectedComponentsWithStats((e>0).astype('u1')); o=st[1:,4].argsort()[::-1][:8]
    print('   largest left after:','; '.join('%d,%d %d quads (%.1f %%, before %.1f)'%(X+2*mid[q+1][0],Y+2*mid[q+1][1],st[q+1,4],e[c==q+1].max(),E['off'][c==q+1].max()) for q in o))
    for k in range(20,len(w.frames),40): say('   plane %d'%w.numbers[k],mesh(w.planes[k],r,z,z))

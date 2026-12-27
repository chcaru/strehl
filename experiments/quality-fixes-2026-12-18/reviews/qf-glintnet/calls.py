import sys; sys.argv[0]='x'
from arms import *
import held
from bench import foreign, replay
w=held.opened('b'); a,b=(np.load(R/'folds'/f'b-{k}-card-mine.npy') for k in ('off','whole'))
for n,v in (('today',a),('whole',b)): print('FOREIGN',n,str(foreign(w,v))[:500],flush=True)
X,Y=w.where(0,0); s=Window(S/K['b'],program=os.environ['MINE'],store=R/'store',turn=1,place=[4212,5236,160,160])
try:
    q=replay(s,filled_by=s.build); a0=np.load(R/'folds/b-off-card-mine.npy'); x,y=(int(v) for v in s.where(0,0)); l=np.asarray(q.light); print('REPLAY of a smaller place:',l.shape,'at',x,y,'window from',X,Y,a0.shape); d=np.abs(l-a0[int(y-Y):,int(x-X):][:l.shape[0],:l.shape[1]]); print('REPLAY off the program: middle',d[48:-48,48:-48].max(),'over all',d.max())
except BaseException as e: print('REPLAY',type(e).__name__,str(e)[-500:])
